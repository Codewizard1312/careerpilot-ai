# CareerPilot AI — Technical Interview Guide

## 1. Two-Minute Project Explanation

CareerPilot AI is a full-stack, conversational AI career discovery platform I built with Next.js App Router, FastAPI, LangGraph, and Supabase PostgreSQL with `pgvector`. Instead of relying on a stateless LLM wrapper that hallucinates job postings, CareerPilot AI separates deterministic data retrieval from natural-language orchestration. A modular ingestion pipeline normalises and deduplicates 300+ job listings using content hashing and generates 768-dimensional embeddings only for new or changed records. Search combines PostgreSQL `tsvector` full-text search with `pgvector` HNSW cosine similarity via Reciprocal Rank Fusion (`k=60`), enforced after hard SQL filters on location, work mode, experience, and compensation.

On top of retrieval, a 9-node LangGraph agent maintains persistent multi-turn search constraints in PostgreSQL, routes requests across 12 schema-validated, user-authorised tools (for search, comparison, resume analysis, skill-gap roadmaps, saving, and Kanban tracking), and streams grounded responses to the UI via Server-Sent Events. I also built a 60-case evaluation suite comparing keyword, vector, and hybrid retrieval with real Precision@5, MRR, NDCG@5, tool accuracy, and safety metrics.

## 2. Five-Minute Technical Walkthrough

1. **Architecture (`backend/app/`)**: Modular monolith with thin FastAPI route handlers (`api/v1/`), business services (`services/`), repositories (`repositories/`), SQLAlchemy 2.0 ORM (`models/entities.py`), and Alembic migrations (`migrations/versions/001_initial_schema.py`).
2. **Database & Auth (`app/core/security.py`, `001_initial_schema.py`)**: 20 normalised tables with Supabase JWT verification, `auth.uid() = user_id` Row Level Security, GIN index on `search_tsv`, and HNSW index (`vector_cosine_ops`) on `job_embeddings`.
3. **Ingestion & Hybrid Search (`app/ingestion/pipeline.py`, `app/services/search_service.py`)**: SHA-256 content hashing avoids redundant embedding calls; `SearchService` applies hard SQL filters first (explicitly handling `salary_period = 'unknown'`) and fuses FTS + cosine similarity via RRF.
4. **LangGraph Career Agent (`app/agents/career_agent.py`, `app/tools/career_tools.py`)**: 9 nodes (`load_context` -> `understand_intent` -> `extract_constraints` -> `plan_tools` -> `execute_tools` -> `retrieve_and_ground` -> `rank_and_validate` -> `generate_response` -> `persist_state`) with bounded tool loops (`max_agent_tool_calls = 5`) and prompt-injection checks.
5. **Resume & Recommendations (`app/services/resume_service.py`, `recommendation_service.py`)**: Validates PDF/DOCX magic bytes (`%PDF`, `PK\x03\x04`), wraps resume text in `<UNTRUSTED_RESUME_TEXT>` delimiters, validates against `ExtractedResumeSchema`, and ranks jobs with a transparent 6-factor heuristic formula (35/30/15/10/5/5).
6. **Evaluation (`app/evaluation/runner.py`, `datasets/evaluation/eval_cases.json`)**: Benchmarks 60 cases across 9 categories and persists real metrics in `evaluation_runs` and `evaluation_results`.

## 3. Core Architecture & Design Concepts

- **Why FastAPI**: Async I/O (`asyncpg`, `httpx`), native Pydantic v2 request/response validation, dependency injection for JWT auth, automatic OpenAPI docs, and clean SSE streaming via `StreamingResponse`.
- **Why PostgreSQL + pgvector**: Keeps relational data, `tsvector` full-text search, `HNSW` vector indexes, and Row Level Security in one transactional store — eliminating sync drift and extra infrastructure costs of a separate vector DB on an 8GB RAM / ₹0 budget.
- **How embeddings & cosine similarity work**: Text is mapped into normalized 768-d vectors; cosine similarity `dot(u, v) / (||u|| ||v||)` (or `1 - (embedding <=> qvec)` in `pgvector`) measures semantic proximity so `"AI chatbot development internship"` matches `"Conversational AI & LLM"` roles without exact string overlap.
- **How hybrid search & RRF work**: Lexical FTS catches exact acronyms/cities (`FastAPI`, `Gurugram`) while vector search captures synonyms; Reciprocal Rank Fusion (`w / (60 + rank)`) combines both without fragile raw-score calibration.
- **How hallucinations are reduced**: Hard filters run in SQL, agent responses are synthesised strictly from tool outputs, resume extraction forbids inventing experience, and the evaluation suite includes explicit hallucination & injection cases.
- **How failures & rate limits work**: Sliding-window rate limiting (`60/90` API rpm, `25` chat rpm), exponential backoff on 429/5xx, request timeouts (`25s`), and graceful fallback to keyword/deterministic search when AI quotas are exhausted.

## 4. Truthful ATS-Friendly Resume Bullets

- Engineered **CareerPilot AI**, a full-stack conversational career discovery platform using **Next.js (App Router, TypeScript)**, **FastAPI**, **LangGraph**, and **Supabase PostgreSQL (`pgvector`)** with Row Level Security across a 20-table normalised schema.
- Built a **hybrid semantic search engine** combining PostgreSQL `tsvector` GIN full-text search with `pgvector` HNSW cosine similarity via Reciprocal Rank Fusion, improving Precision@5 from **0.5778 (keyword)** to **0.6333 (hybrid)** and NDCG@5 from **0.5838** to **0.6418** on an 18-query human-labelled benchmark over 300 listings.
- Architected a **9-node LangGraph agent** with 12 Pydantic-validated, user-authorised tools, multi-turn constraint persistence in PostgreSQL, prompt-injection guards, and Server-Sent Events (SSE) streaming, achieving **100% tool-selection accuracy** and **100% JSON schema validity** across a 60-case evaluation suite.
- Implemented a **PDF/DOCX resume intelligence pipeline** (`pdfplumber`, `python-docx`), a 6-factor transparent recommendation engine with user feedback loops, and a 7-stage Kanban application tracker with automated Pytest and Playwright verification.

## 5. Project-Specific Interview Questions & Answers (Part 1: Q1–Q16)

1. **Q: Why did you choose a modular monolith over microservices?**
   A: A single FastAPI service with strict module boundaries (`api -> services -> repositories -> models`) avoids inter-service network latency, duplicated schemas, and multi-container overhead on free-tier hosting while keeping every domain independently testable.
2. **Q: Why `pgvector` instead of Pinecone or Qdrant?**
   A: Joining vector similarity directly with transactional relational filters (`is_active = true`, `work_mode`, `min_salary`) and RLS in one PostgreSQL query prevents stale index sync bugs and keeps hosting cost at ₹0.
3. **Q: How does `VectorType` in `app/db/types.py` support both Supabase PostgreSQL and offline SQLite tests?**
   A: It is a SQLAlchemy `TypeDecorator` that emits `pgvector.sqlalchemy.Vector(768)` on PostgreSQL and `JSON` float arrays on SQLite, while `SearchService` branches between `<=>` SQL queries on PG and NumPy dot products in SQLite tests.
4. **Q: Why do you apply hard filters before ranking rather than post-filtering top-K vector results?**
   A: Post-filtering top-K ANN results can return zero items when a constraint like `work_mode = 'remote'` and `min_salary >= 30000` is selective. Filtering active/eligible candidates via indexed SQL first ensures accurate, complete results.
5. **Q: How do you handle undisclosed (`unknown`) salaries?**
   A: `JobSearchFilters.include_unknown_salary` defaults to `False` when `min_salary` is set, explicitly excluding `salary_period = 'unknown'` or `NULL` salaries unless the user opts in.
6. **Q: How does Reciprocal Rank Fusion (RRF) work in `SearchService._fuse_and_rerank`?**
   A: Keyword rank and vector rank are converted into `0.6 / (60 + rank_vec) + 0.4 / (60 + rank_kw)` and blended with normalized similarity scores so results strong in both signals rise cleanly to the top.
7. **Q: Why use SHA-256 `content_hash` during job ingestion?**
   A: Re-ingesting the same feed compares `existing_job.content_hash == rec.content_hash` and skips unchanged rows without calling the embedding API, saving both latency and free-tier API quota.
8. **Q: How are expired jobs handled?**
   A: `JobIngestionPipeline.deactivate_expired_jobs()` updates `is_active = False` for rows where `expires_at < utcnow()`, and `SearchService` enforces `is_active = True` by default.
9. **Q: Why use a 9-node LangGraph `StateGraph` instead of a single `while True` tool loop?**
   A: Explicit nodes separate context loading, injection screening, constraint merging, tool budgeting (`max_agent_tool_calls`), grounding, and state persistence, making execution deterministic, debuggable, and immune to runaway loops.
10. **Q: How does multi-turn memory preserve follow-up constraints like "Delhi" -> "Only remote ones" -> "₹25,000"?**
    A: Each conversation stores `active_constraints` JSONB in `conversations`. On `refine_search` turns, `extract_constraints` merges newly detected fields (`work_mode`, `min_salary`) onto the persisted constraints instead of overwriting prior `location` or `employment_type`.
11. **Q: How does `"Save the second job"` resolve which job to save?**
    A: `rank_and_validate` saves the ordered `last_job_ids` inside `active_constraints`. `_extract_deterministic_patch` maps ordinal phrases (`second` -> index `1`) and `plan_tools` binds `last_job_ids[1]` to `save_job`.
12. **Q: How do you prevent an LLM from tampering with another user's data via tool arguments?**
    A: Tool input schemas do NOT accept `user_id`. `ToolExecutor` injects `ToolContext(user_id=verified_jwt_sub)` from the authenticated request so tools can only read/write rows owned by that user.
13. **Q: How do you mitigate prompt injection inside uploaded resumes?**
    A: `_validate_upload_bytes` checks size and binary magic bytes first; extracted text is placed inside `<UNTRUSTED_RESUME_TEXT>` tags with explicit system instructions to ignore directives inside the data, and output is validated against `ExtractedResumeSchema`.
14. **Q: How do you handle LLM or embedding provider quota exhaustion?**
    A: `AIProviderClient` retries 429/5xx responses with exponential backoff, then raises `ProviderUnavailableError`. `SearchService` catches it and falls back to keyword FTS (`degraded_mode=True`), while `CareerAgentOrchestrator` falls back to deterministic grounded synthesis.
15. **Q: Why let users review and edit extracted resume fields before saving?**
    A: Automated extraction can miss domain context or misread multi-column PDFs. Human-in-the-loop review (`PATCH /resumes/{id}`) ensures only accurate, user-verified skills sync to `user_skills`.
16. **Q: Why label recommendation scores as heuristic estimates rather than offer probabilities?**
    A: The 35/30/15/10/5/5 formula measures profile-to-listing alignment, not hiring outcomes or employer-side competition; presenting it honestly avoids misleading candidates.

17. **Q: How does user feedback improve recommendations transparently?**
    A: `not_interested` signals exclude those `job_id`s from future candidate sets, while `interested`/`saved`/`applied` signals apply a small transparent `+0.05` boost recorded in `score_breakdown.feedback_adjustment`.
18. **Q: What happens if a student with 0 experience queries recommendations?**
    A: Strict eligibility (`EXP_LEVEL_MAX_YEARS["student"] = 1.0`) flags roles above 1 year and filters out roles requiring > 2 years so students aren't spammed with senior roles.
19. **Q: How does Supabase JWT verification work for both HS256 and asymmetric keys?**
    A: `decode_supabase_jwt` inspects the unverified JWT header `alg`: HS* tokens verify with `SUPABASE_JWT_SECRET`, while RS256/ES256 tokens verify against Supabase's cached `.well-known/jwks.json` keys.
20. **Q: How do you guarantee one user cannot access another user's conversations or resumes?**
    A: Every service/repository query filters by `user_id == authenticated_user.user_id` AND PostgreSQL Row Level Security enforces `auth.uid()::text = user_id::text` at the DB engine level.
21. **Q: How does your logging system prevent accidental secret leaks?**
    A: `StructuredJsonFormatter` passes every log message and stack trace through `redact_sensitive()`, masking Bearer tokens, Gemini/Groq API keys, JWTs, and Postgres credentials.
22. **Q: How does SSE streaming work in `/api/v1/chat/stream`?**
    A: FastAPI returns a `StreamingResponse(media_type="text/event-stream")` emitting typed events (`status`, `tool`, `jobs`, `token`, `done`) with `X-Accel-Buffering: no`, consumed via `ReadableStream` on the frontend.
23. **Q: Why use `HNSW` instead of `IVFFlat` for the `pgvector` index?**
    A: HNSW (`m=16, ef_construction=64`) does not require an upfront k-means training step on empty tables, gives higher recall at low latency, and handles incremental job inserts cleanly.
24. **Q: How do you manage context-window growth in long conversations?**
    A: `load_context` loads only the last 10 messages into active context, while `persist_state` writes a rolling `summary` + `active_constraints` JSONB to `conversations` once threads exceed 6 messages.
25. **Q: How does your Kanban tracker audit status changes?**
    A: Every `PATCH /applications/{id}` status transition inserts an immutable row into `application_status_history` recording `from_status`, `to_status`, `note`, and `changed_at`.
26. **Q: Why store `jobs.search_tsv` as a PostgreSQL `GENERATED ALWAYS AS ... STORED` column?**
    A: Postgres maintains the `tsvector` automatically on every insert/update without trigger boilerplate, keeping the GIN index always consistent.
27. **Q: What did your evaluation benchmark reveal about raw keyword vs hybrid search?**
    A: On 18 human-labelled retrieval queries over 300 listings, hybrid search outperformed keyword search across every metric (Precision@5 `0.6333` vs `0.5778`, MRR `0.6667` vs `0.6250`, NDCG@5 `0.6418` vs `0.5838`).
28. **Q: Why did 6 of 18 raw retrieval queries miss the 0.40 P@5 threshold in the raw-search benchmark?**
    A: Those queries embedded location or stipend constraints (`"in Gurugram"`, `"above 25000"`) in plain text without invoking the constraint parser; routing them through the LangGraph agent activates deterministic SQL filters.
29. **Q: How do you keep frontend bundle size and animations fast on an 8GB RAM laptop?**
    A: Zero local ML models, server-first Next.js App Router pages, GPU-only `transform`/`opacity` Framer Motion transitions wrapped in `<MotionConfig reducedMotion="user">`, and `prefers-reduced-motion` CSS rules.
30. **Q: How do you handle data privacy compliance (GDPR-style export & deletion)?**
    A: `GET /api/v1/account/export` aggregates profile, preferences, skills, resumes, saved jobs, applications, and conversations into JSON, while `DELETE /api/v1/account` cascades deletion across all user-owned tables.
31. **Q: What happens when you scale from 300 jobs to 10,000+ jobs?**
    A: Currently `SearchService` fetches metadata-filtered SQLAlchemy rows; at 10,000+ rows, pushing top-N `pgvector` `<=>` and `tsvector` `@@` limits directly into PostgreSQL before hydrating ORM rows keeps query latency under ~50ms.
32. **Q: What is the biggest engineering trade-off in the current architecture?**
    A: Using an in-memory `SlidingWindowRateLimiter` and `EmbeddingCache` keeps free-tier infrastructure simple (no Redis needed), with the trade-off that rate-limit counters reset on container restart and are per-instance rather than globally shared.
