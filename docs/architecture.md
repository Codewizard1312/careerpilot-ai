# CareerPilot AI — System Architecture

## 1. Overview

CareerPilot AI is a cloud-first, modular-monolith AI career discovery platform designed for zero-cost free-tier operation (Vercel + Render + Supabase + Gemini/Groq) and low-memory local development (8GB RAM, no local LLM weights, no mandatory Docker).

```mermaid
flowchart TB
    User["Student / Professional Browser"] --> Next["Next.js App Router (Vercel)"]
    Next -->|Supabase Auth SSR| SupaAuth["Supabase Auth (Email + Google OAuth)"]
    Next -->|REST + SSE (/api/v1)| API["FastAPI Modular Monolith (Render)"]

    subgraph Backend["FastAPI Backend"]
        API --> AuthDep["JWT Verifier & User Context"]
        API --> SearchSvc["Hybrid Search Engine (RRF + Rerank)"]
        API --> RecSvc["Personalised Recommendation Engine"]
        API --> ResumeSvc["Resume Intelligence (PDF/DOCX + LLM)"]
        API --> Agent["LangGraph Career Agent (9-Node Graph)"]
        API --> Ingest["Modular Job Ingestion Pipeline"]
        API --> Eval["Evaluation Harness (Retrieval + Agent)"]
    end

    Agent --> Tools["Typed Authorised Tools (12 Tools)"]
    Tools --> SearchSvc
    Tools --> RecSvc
    Tools --> ResumeSvc
    Agent --> LLM["Configurable LLM Adapter (Gemini / Groq / Fallback)"]
    SearchSvc --> Embed["Embedding Adapter (Gemini text-embedding-004 / Deterministic Test)"]

    Backend --> DB[("Supabase PostgreSQL + pgvector + RLS")]
```

## 2. Architectural Principles

1. **Modular Monolith over Microservices**: All backend domains (`agents`, `tools`, `services`, `repositories`, `ingestion`, `evaluation`) live in one FastAPI codebase with strict layer boundaries: thin API routes -> business services -> SQLAlchemy repositories.
2. **Cloud-First, Zero-Cost Footprint**: Inference and embeddings use free-tier cloud APIs (Gemini / Groq) with retry, timeout, rate-limit handling, and graceful fallback so basic job browsing and keyword search continue working if an LLM quota is exhausted.
3. **Deterministic Guardrails Around Probabilistic AI**:
   - Hard metadata filters (location, work mode, employment type, experience, salary, active status) are enforced in parameterised SQL, never left to LLM prompting.
   - Compatibility scores use a transparent, configurable weighted heuristic (35% semantic, 30% skill overlap, 15% role preference, 10% experience, 5% location/work mode, 5% freshness) and are explicitly labelled as heuristic estimates.
   - Resumes and job descriptions are wrapped as untrusted data blocks in prompts; tools require authenticated `user_id` ownership and schema validation.
4. **Hybrid Retrieval**: Combines PostgreSQL `tsvector`/`ts_rank_cd` full-text search with `pgvector` HNSW cosine similarity via Reciprocal Rank Fusion (`k = 60`), followed by metadata-aware reranking and per-result explanations.
5. **Persistent Conversational Memory**: Conversation threads, messages, rolling summaries, and active search constraints (`active_constraints` JSONB) are persisted in PostgreSQL, strictly scoped by `user_id` and protected by Row Level Security.

## 3. Agent Workflow (LangGraph)

```mermaid
flowchart LR
    N1["1. Load Context & Constraints"] --> N2["2. Understand Intent"]
    N2 --> N3["3. Extract Structured Constraints"]
    N3 --> N4{"4. Tool Required?"}
    N4 -->|Yes| N5["5. Execute Authorised Tools (bounded loop)"]
    N5 --> N6["6. Retrieve & Ground Data"]
    N6 --> N7["7. Rank & Validate Results"]
    N7 --> N8["8. Generate Grounded Response (SSE)"]
    N4 -->|No| N8
    N8 --> N9["9. Persist Messages, Tool Logs & Constraints"]
```

## 4. Security Boundaries

- **Frontend**: Never receives `GEMINI_API_KEY`, `GROQ_API_KEY`, `SUPABASE_SERVICE_ROLE_KEY`, or database URLs. Communicates using user Supabase JWTs.
- **Backend**: Verifies JWTs via Supabase JWKS / JWT secret, derives `user_id` exclusively from verified claims, enforces parameterised queries via SQLAlchemy, validates upload MIME/magic bytes/size (<= 5 MB), redacts secrets from structured logs, and enforces per-user rate limits.
- **Database**: Row Level Security (`auth.uid() = user_id`) enabled on all user-owned tables.
