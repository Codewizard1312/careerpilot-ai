# CareerPilot AI — Cloud Deployment Guide (Free-Tier Architecture)

## 1. Architecture Summary (Target Cost: ₹0)
- **Database & Auth**: Supabase Free Tier (PostgreSQL + `pgvector` + Supabase Auth + RLS)
- **Backend API**: Render Free Web Service (Dockerised FastAPI + Uvicorn)
- **Frontend Web App**: Vercel Hobby Tier (Next.js App Router)
- **LLM & Embeddings**: Google Gemini API Free Tier / Groq API Free Tier

## 2. Step-by-Step Deployment Procedure

1. **Supabase Setup**:
   - Create a Supabase project in a nearby region (e.g., Mumbai / Singapore).
   - Enable `vector` and `pgcrypto` extensions (handled automatically by `migrations/versions/001_initial_schema.py`).
   - Run Alembic migrations against the direct connection string:
     ```powershell
     $env:DIRECT_DATABASE_URL="postgresql+psycopg2://postgres:PASSWORD@db.REF.supabase.co:5432/postgres?sslmode=require"
     cd backend; .\.venv\Scripts\python.exe -m alembic upgrade head
     ```
   - Seed the demonstration catalog and embeddings:
     ```powershell
     $env:DATABASE_URL="postgresql+asyncpg://postgres:PASSWORD@db.REF.supabase.co:5432/postgres?ssl=require"
     .\scripts\seed.ps1
     ```
2. **Render Backend (`render.yaml`)**:
   - Connect the GitHub repository `careerpilot-ai` to Render as a Blueprint or Web Service using `./backend/Dockerfile`.
   - Set environment variables: `DATABASE_URL`, `DIRECT_DATABASE_URL`, `SUPABASE_URL`, `SUPABASE_ANON_KEY`, `SUPABASE_SERVICE_ROLE_KEY`, `SUPABASE_JWT_SECRET`, `GEMINI_API_KEY` (or `GROQ_API_KEY`), `CORS_ORIGINS`, `ADMIN_EMAILS`, `ALLOW_DEV_AUTH_BYPASS=false`.
   - Verify `GET https://<render-url>/api/v1/health` returns `{"status": "ok"}`.
3. **Vercel Frontend (`frontend/`)**:
   - Connect the GitHub repository with Root Directory set to `frontend`.
   - Set `NEXT_PUBLIC_API_URL`, `NEXT_PUBLIC_SUPABASE_URL`, `NEXT_PUBLIC_SUPABASE_ANON_KEY`, `NEXT_PUBLIC_APP_URL`.
   - Add Vercel production & preview URLs to Supabase Auth -> URL Configuration -> Redirect URLs, and to Render `CORS_ORIGINS`.

## 3. Free-Tier Limitations & Cold Starts
- Render Free Web Services spin down after 15 minutes of inactivity; cold starts typically take 20–40 seconds on the first request.
- Gemini / Groq free tiers impose requests-per-minute and daily token quotas; CareerPilot AI retries transient 429s with exponential backoff and degrades gracefully to deterministic/keyword search when quota is exhausted.
