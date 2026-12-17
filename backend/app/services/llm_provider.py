import asyncio
import hashlib
import json
import logging
import math
import re
from collections import OrderedDict
from typing import Any, TypeVar

import httpx
from pydantic import BaseModel, ValidationError

from app.core.config import Settings, get_settings

logger = logging.getLogger("careerpilot.llm")

T = TypeVar("T", bound=BaseModel)


class ProviderUnavailableError(RuntimeError):
    def __init__(self, message: str, quota_exhausted: bool = False) -> None:
        super().__init__(message)
        self.quota_exhausted = quota_exhausted


# Domain semantic concept groups for deterministic offline/mock embeddings.
# This gives real semantic proximity in tests/offline mode without local model weights.
_SEMANTIC_CONCEPTS: list[list[str]] = [
    ["ai", "artificial intelligence", "ml", "machine learning", "deep learning", "neural"],
    ["llm", "large language model", "genai", "generative", "chatbot", "conversational", "nlp", "rag", "langchain", "langgraph", "prompt", "transformer"],
    ["python", "fastapi", "django", "flask", "asyncio", "pydantic", "sqlalchemy", "celery"],
    ["backend", "api", "microservices", "distributed", "server", "rest", "grpc", "graphql"],
    ["frontend", "react", "next", "nextjs", "typescript", "javascript", "tailwind", "css", "ui", "ux"],
    ["fullstack", "full-stack", "full stack", "web", "saas"],
    ["data", "analytics", "sql", "postgresql", "postgres", "warehouse", "etl", "dbt", "spark", "pandas", "bi"],
    ["cloud", "aws", "gcp", "azure", "docker", "kubernetes", "devops", "ci/cd", "terraform", "linux"],
    ["mobile", "android", "ios", "flutter", "react native", "kotlin", "swift"],
    ["security", "cybersecurity", "appsec", "owasp", "iam", "penetration", "soc"],
    ["internship", "intern", "student", "trainee", "stipend", "fresher"],
    ["remote", "work from home", "wfh", "distributed team"],
    ["hybrid", "onsite", "in-office"],
    ["gurugram", "gurgaon", "delhi", "ncr", "noida"],
    ["bengaluru", "bangalore", "karnataka"],
    ["hyderabad", "pune", "mumbai", "chennai"],
    ["vector", "pgvector", "embeddings", "semantic", "search", "retrieval", "ir"],
    ["computer vision", "cv", "opencv", "yolo", "image", "multimodal"],
    ["testing", "qa", "playwright", "pytest", "automation", "sdet"],
    ["product", "roadmap", "stakeholder", "agile"],
]


def deterministic_embedding(text: str, dimensions: int = 768) -> list[float]:
    """Deterministic normalized semantic projection into `dimensions` floats."""
    vec = [0.0] * dimensions
    lowered = text.lower()
    tokens = re.findall(r"[a-z0-9+.#-]+", lowered)
    if not tokens:
        vec[0] = 1.0
        return vec

    # 1. Concept cluster projections (first 160 dims)
    for c_idx, synonyms in enumerate(_SEMANTIC_CONCEPTS):
        hits = sum(1 for s in synonyms if s in lowered)
        if hits > 0:
            base = (c_idx * 7) % min(dimensions, 160)
            weight = min(3.0, 1.0 + math.log1p(hits))
            vec[base] += weight * 2.5
            vec[(base + 1) % dimensions] += weight * 1.5

    # 2. Token + bigram feature hashing across remaining dimensions
    for idx, tok in enumerate(tokens):
        h = int(hashlib.blake2b(tok.encode("utf-8"), digest_size=8).hexdigest(), 16)
        pos = 160 + (h % max(1, dimensions - 160))
        sign = 1.0 if (h & 1) == 0 else -1.0
        vec[pos] += sign * 1.0
        if idx + 1 < len(tokens):
            bg = f"{tok}_{tokens[idx + 1]}"
            hb = int(hashlib.blake2b(bg.encode("utf-8"), digest_size=8).hexdigest(), 16)
            pos_b = 160 + (hb % max(1, dimensions - 160))
            vec[pos_b] += 0.65

    norm = math.sqrt(sum(v * v for v in vec))
    if norm <= 1e-12:
        vec[0] = 1.0
        return vec
    return [round(v / norm, 6) for v in vec]


class EmbeddingCache:
    def __init__(self, max_size: int = 1024) -> None:
        self._cache: OrderedDict[str, list[float]] = OrderedDict()
        self._max_size = max_size

    def get(self, key: str) -> list[float] | None:
        val = self._cache.get(key)
        if val is not None:
            self._cache.move_to_end(key)
        return val

    def set(self, key: str, value: list[float]) -> None:
        self._cache[key] = value
        self._cache.move_to_end(key)
        while len(self._cache) > self._max_size:
            self._cache.popitem(last=False)


class AIProviderClient:
    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or get_settings()
        self._semaphore = asyncio.Semaphore(self.settings.llm_max_concurrency)
        self._embed_cache = EmbeddingCache(max_size=1024)

    async def embed_text(self, text: str) -> tuple[list[float], str]:
        dims = self.settings.embedding_dimensions
        provider = self.settings.embedding_provider
        model = self.settings.embedding_model if provider != "mock" else "deterministic-semantic-v1"
        cache_key = hashlib.sha256(f"{provider}:{model}:{dims}:{text}".encode()).hexdigest()
        cached = self._embed_cache.get(cache_key)
        if cached is not None:
            return cached, model

        if provider == "gemini" and self.settings.gemini_api_key:
            try:
                vec = await self._gemini_embed(text, dims)
                self._embed_cache.set(cache_key, vec)
                return vec, self.settings.embedding_model
            except ProviderUnavailableError:
                raise
            except Exception as exc:
                logger.warning("Gemini embedding failed, raising ProviderUnavailableError: %s", type(exc).__name__)
                raise ProviderUnavailableError("Embedding provider unavailable") from exc

        vec = deterministic_embedding(text, dimensions=dims)
        self._embed_cache.set(cache_key, vec)
        return vec, "deterministic-semantic-v1"

    async def embed_batch(self, texts: list[str]) -> tuple[list[list[float]], str]:
        results: list[list[float]] = []
        used_model = "deterministic-semantic-v1"
        for text in texts:
            vec, model = await self.embed_text(text)
            results.append(vec)
            used_model = model
        return results, used_model

    async def _gemini_embed(self, text: str, dims: int) -> list[float]:
        model = self.settings.embedding_model
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:embedContent"
        payload = {
            "model": f"models/{model}",
            "content": {"parts": [{"text": text[:8000]}]},
            "outputDimensionality": dims,
        }
        headers = {"x-goog-api-key": self.settings.gemini_api_key, "Content-Type": "application/json"}
        async with self._semaphore:
            async with httpx.AsyncClient(timeout=self.settings.llm_timeout_seconds) as client:
                for attempt in range(3):
                    resp = await client.post(url, json=payload, headers=headers)
                    if resp.status_code == 429:
                        if attempt == 2:
                            raise ProviderUnavailableError("Gemini embedding quota exhausted", quota_exhausted=True)
                        await asyncio.sleep(0.5 * (2**attempt))
                        continue
                    if resp.status_code >= 500:
                        if attempt == 2:
                            raise ProviderUnavailableError("Gemini embedding upstream error")
                        await asyncio.sleep(0.5 * (2**attempt))
                        continue
                    resp.raise_for_status()
                    values = resp.json().get("embedding", {}).get("values", [])
                    if not values:
                        raise ProviderUnavailableError("Empty embedding returned by Gemini")
                    return [float(v) for v in values]
        raise ProviderUnavailableError("Gemini embedding failed")

    async def generate_text(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: float = 0.2,
        max_tokens: int = 1200,
    ) -> tuple[str, dict[str, int]]:
        provider = self.settings.llm_provider
        if provider == "gemini" and self.settings.gemini_api_key:
            return await self._call_gemini(system_prompt, user_prompt, temperature, max_tokens, json_mode=False)
        if provider == "groq" and self.settings.groq_api_key:
            return await self._call_groq(system_prompt, user_prompt, temperature, max_tokens, json_mode=False)
        raise ProviderUnavailableError("No live LLM provider configured")

    async def generate_structured(
        self,
        system_prompt: str,
        user_prompt: str,
        schema_cls: type[T],
        temperature: float = 0.1,
        max_tokens: int = 1400,
    ) -> tuple[T, dict[str, int]]:
        schema_hint = json.dumps(schema_cls.model_json_schema(), ensure_ascii=True)
        augmented_system = (
            f"{system_prompt}\n"
            f"Return ONLY valid JSON matching this JSON Schema (no markdown fences): {schema_hint}"
        )
        provider = self.settings.llm_provider
        raw = ""
        usage = {"prompt_tokens": 0, "completion_tokens": 0}

        if provider == "gemini" and self.settings.gemini_api_key:
            raw, usage = await self._call_gemini(
                augmented_system, user_prompt, temperature, max_tokens, json_mode=True
            )
        elif provider == "groq" and self.settings.groq_api_key:
            raw, usage = await self._call_groq(
                augmented_system, user_prompt, temperature, max_tokens, json_mode=True
            )
        else:
            raise ProviderUnavailableError("No live LLM provider configured")

        cleaned = _strip_json_fences(raw)
        try:
            return schema_cls.model_validate_json(cleaned), usage
        except ValidationError as exc:
            logger.warning("Structured JSON validation failed: %s", exc)
            raise ProviderUnavailableError("LLM returned invalid structured JSON") from exc

    async def _call_gemini(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: float,
        max_tokens: int,
        json_mode: bool,
    ) -> tuple[str, dict[str, int]]:
        model = self.settings.llm_model
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
        gen_cfg: dict[str, Any] = {"temperature": temperature, "maxOutputTokens": max_tokens}
        if json_mode:
            gen_cfg["responseMimeType"] = "application/json"
        payload = {
            "systemInstruction": {"parts": [{"text": system_prompt}]},
            "contents": [{"role": "user", "parts": [{"text": user_prompt}]}],
            "generationConfig": gen_cfg,
        }
        headers = {"x-goog-api-key": self.settings.gemini_api_key, "Content-Type": "application/json"}
        async with self._semaphore:
            async with httpx.AsyncClient(timeout=self.settings.llm_timeout_seconds) as client:
                for attempt in range(3):
                    resp = await client.post(url, json=payload, headers=headers)
                    if resp.status_code == 429:
                        if attempt == 2:
                            raise ProviderUnavailableError("Gemini API quota exhausted", quota_exhausted=True)
                        await asyncio.sleep(0.6 * (2**attempt))
                        continue
                    if resp.status_code >= 500:
                        if attempt == 2:
                            raise ProviderUnavailableError("Gemini API temporarily unavailable")
                        await asyncio.sleep(0.6 * (2**attempt))
                        continue
                    resp.raise_for_status()
                    data = resp.json()
                    text = (
                        data.get("candidates", [{}])[0]
                        .get("content", {})
                        .get("parts", [{}])[0]
                        .get("text", "")
                    )
                    meta = data.get("usageMetadata", {})
                    usage = {
                        "prompt_tokens": int(meta.get("promptTokenCount", 0)),
                        "completion_tokens": int(meta.get("candidatesTokenCount", 0)),
                    }
                    return text, usage
        raise ProviderUnavailableError("Gemini request failed")

    async def _call_groq(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: float,
        max_tokens: int,
        json_mode: bool,
    ) -> tuple[str, dict[str, int]]:
        url = "https://api.groq.com/openai/v1/chat/completions"
        payload: dict[str, Any] = {
            "model": self.settings.groq_model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            "temperature": temperature,
            "max_tokens": max_tokens,
        }
        if json_mode:
            payload["response_format"] = {"type": "json_object"}
        headers = {
            "Authorization": f"Bearer {self.settings.groq_api_key}",
            "Content-Type": "application/json",
        }
        async with self._semaphore:
            async with httpx.AsyncClient(timeout=self.settings.llm_timeout_seconds) as client:
                for attempt in range(3):
                    resp = await client.post(url, json=payload, headers=headers)
                    if resp.status_code == 429:
                        if attempt == 2:
                            raise ProviderUnavailableError("Groq API rate limit / quota exhausted", quota_exhausted=True)
                        await asyncio.sleep(0.6 * (2**attempt))
                        continue
                    if resp.status_code >= 500:
                        if attempt == 2:
                            raise ProviderUnavailableError("Groq API temporarily unavailable")
                        await asyncio.sleep(0.6 * (2**attempt))
                        continue
                    resp.raise_for_status()
                    data = resp.json()
                    text = data["choices"][0]["message"]["content"]
                    usage_raw = data.get("usage", {})
                    usage = {
                        "prompt_tokens": int(usage_raw.get("prompt_tokens", 0)),
                        "completion_tokens": int(usage_raw.get("completion_tokens", 0)),
                    }
                    return text, usage
        raise ProviderUnavailableError("Groq request failed")


def _strip_json_fences(raw: str) -> str:
    text = raw.strip()
    if text.startswith("```"):
        lines = text.splitlines()
        if lines and lines[0].startswith("```"):
            lines = lines[1:]
        if lines and lines[-1].strip() == "```":
            lines = lines[:-1]
        text = "\n".join(lines).strip()
    return text
