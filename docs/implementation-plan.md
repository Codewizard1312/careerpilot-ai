# CareerPilot AI — Phased Implementation Plan

## Phase 0: Planning (Current)
- Inspect local environment (`Python`, `Node`, `npm`, `git`, `uv`, `Vercel MCP`).
- Author `docs/architecture.md`, `docs/implementation-plan.md`, and `TASKS.md`.
- Identify required external credentials (Supabase, Gemini/Groq, GitHub, Render).

## Phase 1: Foundation
- Create monorepo directory layout (`frontend/`, `backend/`, `datasets/`, `docs/`, `scripts/`, `.github/`).
- Initialise backend FastAPI skeleton, structured config (`pydantic-settings`), logging with secret redaction, request IDs, rate limiting, and health/ready endpoints.
- Initialise Next.js App Router frontend with TypeScript strict mode, Tailwind CSS, design tokens (Linear/Perplexity/Raycast-inspired light & dark themes), and core layout primitives.
- Add `.gitignore`, `.env.example`, `LICENSE` (MIT), `docker-compose.yml`, `render.yaml`, and PowerShell setup scripts.

## Phase 2: Database & Authentication
- Implement all 20 SQLAlchemy models and Alembic migrations (`001_initial_schema.py`), including `pgvector`, `tsvector`, HNSW/GIN indexes, check constraints, and PostgreSQL RLS policies.
- Implement Supabase JWT verification + dev/test auth dependency and user-scoped repositories.
- Implement `/api/v1/profile`, `/api/v1/preferences`, `/api/v1/account` (export + delete) and frontend Sign-up, Login, Onboarding, Profile, and Settings pages.
- Verify user isolation via automated tests.

## Phase 3: Job Ingestion & Semantic Search
- Create `datasets/samples/jobs_seed.json` & `.csv` (300 clearly labelled synthetic demo listings) and `datasets/PROVENANCE.md`.
- Build modular ingestion pipeline (CSV/JSON/feed adapters, normalisation, content hashing, deduplication, incremental updates, expired job handling, batch embeddings, ingestion run logs).
- Implement PostgreSQL FTS + pgvector cosine similarity + RRF hybrid search + hard filters + explanations + pagination.
- Implement `/api/v1/jobs`, `/api/v1/jobs/{id}`, `/api/v1/jobs/search` and frontend Job Discovery & Job Details pages.

## Phase 4: AI Career Agent & Persistent Memory
- Implement provider-independent LLM & Embedding adapter (`gemini`, `groq`, deterministic `mock` fallback) with retries, timeouts, and structured JSON output validation.
- Implement 12 typed, authorised tools with input/output schemas, timeouts, logging, and unit tests.
- Implement 9-node LangGraph workflow with bounded tool loops, follow-up constraint merging, prompt-injection hardening, and SSE streaming (`/api/v1/chat`, `/api/v1/chat/stream`).
- Implement thread management (`/api/v1/conversations`, delete memory) and frontend AI Career Agent & History pages.

## Phase 5: Resume Intelligence, Recommendations & Tracker
- Implement PDF (`pdfplumber`) and DOCX (`python-docx`) extraction, untrusted-input wrapping, structured LLM extraction, review/edit flow, skill gap analysis, and keyword suggestions.
- Implement hybrid recommendation engine (35/30/15/10/5/5 formula + strict eligibility checks + feedback loop + transparent explanations).
- Implement Saved Jobs and Kanban Application Tracker (7 statuses, drag-and-drop, notes, dates, status history, analytics).

## Phase 6: Complete Frontend & Visual Polish
- Build all 16 required pages with empty, loading, and error states, reduced-motion Framer Motion animations, keyboard navigation, and mobile responsiveness.
- Build interactive Landing Page demo (natural-language search preview, semantic search demo, resume preview, privacy section, truthful copy).

## Phase 7: Evaluation Framework & Reliability
- Build 60-case evaluation dataset (`datasets/evaluation/eval_cases.json`) with human-labelled retrieval qrels and adversarial/memory/tool cases.
- Implement retrieval benchmarks (Keyword vs Vector vs Hybrid vs Hybrid+Personalised: Precision@K, Recall@K, MRR, NDCG@K) and agent/LLM metrics (Faithfulness, Answer Relevance, Tool Accuracy, JSON Validity, Latency, Token Estimate).
- Build protected Admin & Evaluation Dashboard displaying real recorded runs.

## Phase 8: Quality Assurance
- Run complete backend pytest suite (unit, API, auth, search, recommendations, tools, memory isolation, security).
- Run frontend typecheck, lint, component tests, production build, and Playwright E2E user journey tests.
- Fix all defects and verify security checklist.

## Phase 9 & 10: GitHub, Cloud Deployment & Handover
- Finalise all 7 docs (`architecture.md`, `database.md`, `api.md`, `evaluation.md`, `deployment.md`, `security.md`, `interview-guide.md`) and `README.md`.
- Obtain user approval for GitHub repo visibility & push; configure Supabase, Render, and Vercel deployments with real HTTP & browser verification.
