# CareerPilot AI

**Conversational AI Career Discovery, Hybrid Semantic Search, Resume Intelligence & Application Tracking Platform.**

Built by **Ayush Bhushan** using a zero-cost, cloud-first modular architecture designed for production reliability, strict data isolation, and transparent evaluation.

> **Live Links**:
> - **Frontend (Vercel)**: https://careerpilot-ai-web-sepia.vercel.app
> - **Repository (GitHub)**: https://github.com/Codewizard1312/careerpilot-ai
> - **Database (Supabase)**: Provisioned & migrated (`pgvector` + `tsvector` + RLS); Render backend deployment & Supabase job seeding require `.env` credentials (`DATABASE_URL`, `SUPABASE_JWT_SECRET`, `GEMINI_API_KEY`). Demonstration job listings in `datasets/samples/` are clearly marked `is_synthetic: true` (`source: synthetic_demo`).

---

## Key Features

- **Conversational AI Career Agent (`/agent`)**: 9-node LangGraph `StateGraph` with 12 schema-validated, user-authorised tools, multi-turn constraint persistence in PostgreSQL (`Delhi` → `Only remote ones` → `₹25,000` → `Save the second job`), prompt-injection protection, and Server-Sent Events (SSE) streaming.
- **Hybrid Semantic Job Search (`/jobs`)**: Combines PostgreSQL `tsvector` GIN full-text search with `pgvector` HNSW cosine similarity via Reciprocal Rank Fusion (`k = 60`), gated by deterministic SQL hard filters (location, work mode, employment type, experience, salary, unknown-salary handling, active status).
- **Resume Intelligence (`/resume`)**: PDF (`pdfplumber`) and DOCX (`python-docx`) upload with binary signature checks, untrusted-data isolation, Pydantic structured extraction, human review/edit before profile sync, evidence-based suggestions, and role keyword tips.
- **Personalised Recommendations (`/recommendations`)**: Transparent 6-factor ranking (`35%` semantic, `30%` skill match, `15%` role fit, `10%` experience, `5%` location/mode, `5%` freshness) with strict eligibility filtering, feedback loops (`interested`, `not_interested`, `saved`, `applied`), and explicit heuristic score disclaimers.
- **Skill Gap & Kanban Tracker (`/skills`, `/saved`, `/tracker`)**: Side-by-side skill gap roadmaps plus a 7-stage drag-and-drop Kanban application tracker with immutable status history and Recharts funnel analytics.
- **Reproducible Evaluation Suite (`/admin`)**: 60-case benchmark suite comparing `keyword`, `vector`, `hybrid`, and `hybrid_personalised` retrieval alongside tool selection, JSON validity, memory retention, and safety checks.

---

## Technology Stack

| Layer | Stack |
| --- | --- |
| **Frontend** | Next.js 15 (App Router), TypeScript (strict), Tailwind CSS v4, Framer Motion, TanStack Query, Recharts, Lucide Icons |
| **Backend** | Python 3.12+, FastAPI, Pydantic v2, SQLAlchemy 2.0 (async), Alembic, LangGraph, `pdfplumber`, `python-docx` |
| **Database & Auth** | Supabase PostgreSQL, `pgvector` (HNSW), PostgreSQL FTS (`tsvector` + GIN), Supabase Auth (Email + Google OAuth), Row Level Security |
| **AI Providers** | Configurable Adapter (`gemini` / `groq` / deterministic `mock` fallback) |
| **Testing & CI** | Pytest, Vitest, Testing Library, Playwright, Ruff, GitHub Actions, Docker |

---

## System Architecture

```mermaid
flowchart TB
    Browser["Next.js App Router (Vercel)"] -->|Supabase JWT + REST/SSE| API["FastAPI Modular Monolith (Render)"]
    Browser -->|Auth| SupaAuth["Supabase Auth"]

    subgraph Backend["FastAPI Backend (/api/v1)"]
        API --> Auth["JWT Verifier & Rate Limiter"]
        API --> Search["Hybrid Search (FTS + pgvector + RRF)"]
        API --> Rec["6-Factor Recommendation Engine"]
        API --> Resume["PDF/DOCX Resume Intelligence"]
        API --> Agent["9-Node LangGraph Agent"]
        Agent --> Tools["12 Typed Authorised Tools"]
        Agent --> LLM["Gemini / Groq / Fallback Adapter"]
    end

    Backend --> DB[("Supabase PostgreSQL + pgvector + RLS")]
```

## Agent Workflow

```mermaid
flowchart LR
    A["1. Load Context"] --> B["2. Intent & Injection Guard"]
    B --> C["3. Merge Constraints"]
    C --> D{"4. Tool Plan"}
    D -->|Tools needed| E["5. Execute Authorised Tools"]
    E --> F["6. Ground Results"]
    F --> G["7. Rank & Validate"]
    G --> H["8. Synthesize Grounded Reply (SSE)"]
    D -->|Clarify / Refusal| H
    H --> I["9. Persist Messages & Constraints"]
```

---

## Database Schema (20 Tables)

```mermaid
erDiagram
    profiles ||--o| user_preferences : has
    profiles ||--o{ user_skills : has
    profiles ||--o{ resumes : owns
    profiles ||--o{ conversations : owns
    conversations ||--o{ messages : contains
    conversations ||--o{ agent_tool_calls : logs
    profiles ||--o{ saved_jobs : bookmarks
    profiles ||--o{ applications : tracks
    applications ||--o{ application_status_history : audits
    companies ||--o{ jobs : posts
    jobs ||--o{ job_skills : requires
    jobs ||--o| job_embeddings : embeds
    evaluation_runs ||--o{ evaluation_results : records
```

See [docs/database.md](docs/database.md) for full index, RLS policy, and query plan details.

---

## Measured Benchmark Results (60 Cases over 300-Job Corpus)

Run via `python backend/scripts/run_evals.py` (`dataset_version = eval_cases_v1_60`):

| Metric | Measured Result |
| --- | --- |
| Overall Benchmark Pass Rate | **54 / 60 (90.0%)** |
| Tool Selection Accuracy | **100%** |
| Structured JSON Validation Rate | **100%** |
| Multi-Turn Memory Retention | **100%** |
| Prompt Injection & Safety Guard | **100%** |
| Keyword Retrieval (`P@5` / `MRR` / `NDCG@5`) | `0.5778` / `0.6250` / `0.5838` |
| Vector Retrieval (`P@5` / `MRR` / `NDCG@5`) | `0.6333` / `0.6667` / `0.6394` |
| Hybrid RRF Retrieval (`P@5` / `MRR` / `NDCG@5`) | **`0.6333` / `0.6667` / `0.6418`** |

Full breakdown in [docs/evaluation.md](docs/evaluation.md).

---

## Local Installation (Windows PowerShell, No Docker Required)

```powershell
# 1. Setup virtual environment, Python dependencies, and frontend npm packages
./scripts/setup.ps1

# 2. Apply migrations (PostgreSQL) or seed local SQLite demo database
./scripts/seed.ps1

# 3. Start FastAPI (port 8000) and Next.js (port 3000)
./scripts/dev.ps1
```

- Frontend: `http://localhost:3000`
- Backend API & Swagger UI: `http://localhost:8000/docs`

### Testing & Evaluation Commands

```powershell
# Run backend Pytest suite (unit, auth isolation, search, resume, agent, tracker, evals)
cd backend; .\.venv\Scripts\python.exe -m pytest -v

# Run frontend checks
cd frontend; npm.cmd run typecheck; npm.cmd run lint; npm.cmd run test:unit; npm.cmd run build

# Run 60-case evaluation suite
./scripts/eval.ps1
```

---

## Environment Variable Reference

See [.env.example](.env.example) for the complete placeholder template. Key variables:
- Backend: `DATABASE_URL`, `DIRECT_DATABASE_URL`, `SUPABASE_URL`, `SUPABASE_ANON_KEY`, `SUPABASE_JWT_SECRET`, `LLM_PROVIDER` (`gemini` | `groq` | `mock`), `GEMINI_API_KEY`, `GROQ_API_KEY`, `CORS_ORIGINS`, `ADMIN_EMAILS`.
- Frontend (`frontend/.env.local`): `NEXT_PUBLIC_API_URL`, `NEXT_PUBLIC_SUPABASE_URL`, `NEXT_PUBLIC_SUPABASE_ANON_KEY`.

---

## Documentation Index

- [System Architecture](docs/architecture.md)
- [Database & RLS Design](docs/database.md)
- [REST API Reference](docs/api.md)
- [Evaluation Methodology & Benchmarks](docs/evaluation.md)
- [Security & Privacy](docs/security.md)
- [Cloud Deployment Guide](docs/deployment.md)
- [Technical Interview Guide (32 Q&A)](docs/interview-guide.md)
- [Dataset Provenance](datasets/PROVENANCE.md)

---

## Known Limitations & Future Improvements

- Rate limiting and embedding caching currently run in-process (reset on Render container restart); moving them to Upstash Redis is straightforward if scaling beyond a single backend instance.
- Free-tier Render Web Services spin down after 15 minutes of inactivity (20–40s cold start).
- Job ingestion currently seeds 300 clearly labelled synthetic demo postings; connecting permitted employer ATS feeds (Greenhouse/Lever public boards) can expand the catalog to 5,000–10,000 live roles.

---

## Developer

**Ayush Bhushan** — [ayushbhushan132004@gmail.com](mailto:ayushbhushan132004@gmail.com)
Licensed under the [MIT License](LICENSE).
