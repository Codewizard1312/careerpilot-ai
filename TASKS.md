# CareerPilot AI — Task Checklist

## Phase 0: Planning
- [x] Inspect local development environment and installed tools
- [x] Initialize Git repository (`main`)
- [x] Create `docs/architecture.md`
- [x] Create `docs/implementation-plan.md`
- [x] Create `TASKS.md`
- [x] Identify required external credentials (Supabase, Gemini/Groq, GitHub, Render, Vercel)

## Phase 1: Foundation
- [x] Create monorepo folder structure & `.gitignore` / `.env.example` / `LICENSE`
- [x] Set up Python backend (`pyproject.toml`, `requirements.txt`, `Dockerfile`, FastAPI app, config, logging, rate limiter)
- [x] Set up Next.js frontend (TypeScript strict, Tailwind CSS, design tokens, theme switcher, query provider, layout shell)
- [x] Create PowerShell setup & dev scripts (`scripts/*.ps1`), `docker-compose.yml`, `render.yaml`

## Phase 2: Database & Authentication
- [x] Implement 20 SQLAlchemy models & Alembic initial migration (including pgvector + RLS SQL)
- [x] Implement Supabase JWT auth verification & user isolation dependencies
- [x] Implement profile, preferences, onboarding, data export & account deletion endpoints
- [x] Build Sign-up, Login, Onboarding, Profile, and Settings pages

## Phase 3: Job Ingestion & Semantic Search
- [x] Generate 300-job synthetic/curated dataset + provenance doc
- [x] Implement modular ingestion pipeline (CSV/JSON/API, dedup, content hashing, batch embeddings, expiration)
- [x] Implement FTS + pgvector HNSW + RRF hybrid search engine & hard filters
- [x] Build Job Discovery & Individual Job Details pages

## Phase 4: Conversational AI Career Agent & Memory
- [x] Implement configurable LLM & Embedding provider adapter (Gemini, Groq, graceful fallback)
- [x] Implement 12 typed tools with validation, auth, timeouts, logging
- [x] Implement 9-node LangGraph workflow with constraint persistence & SSE streaming
- [x] Build Conversational Agent & Search/Conversation History pages

## Phase 5: Resume Intelligence, Recommendations & Application Tracker
- [x] Implement PDF/DOCX resume parser, structured extraction, review/save, skill gap & keyword analysis
- [x] Implement hybrid personalised recommendation engine & feedback signals
- [x] Implement Saved Jobs & Kanban Application Tracker with status history & Recharts analytics
- [x] Build Resume Analysis, Recommendations, Skill Gap, Saved Jobs & Application Tracker pages

## Phase 6: Landing Page & Dashboard Polish
- [x] Build Landing Page with interactive product demo (truthful copy, zero fabricated claims)
- [x] Build Main Dashboard & polish all 16 pages (empty/loading/error states, mobile, a11y, reduced-motion)

## Phase 7: Evaluation Framework & Admin Dashboard
- [x] Create 60-case evaluation suite & human-labelled retrieval qrels
- [x] Implement retrieval & agent evaluation runner storing real metrics in DB
- [x] Build Protected Admin & Evaluation Dashboard

## Phase 8: Testing, Security & QA
- [x] Run backend pytest suite & fix any failures (13/13 passed)
- [x] Run frontend lint, typecheck, unit tests, production build & Playwright E2E
- [x] Verify security requirements & secret scanning

## Phase 9 & 10: Documentation, GitHub & Cloud Deployment
- [x] Complete all 7 documentation files & recruiter-ready `README.md`
- [ ] Obtain user approval & push to GitHub (`careerpilot-ai`) — pending GitHub CLI/auth & visibility approval
- [ ] Deploy Supabase, Render backend & Vercel frontend and verify live endpoints — pending cloud credentials & approvals
