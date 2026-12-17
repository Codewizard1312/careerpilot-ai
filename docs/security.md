# CareerPilot AI — Security & Privacy Architecture

1. **Zero Frontend Secrets**: `GEMINI_API_KEY`, `GROQ_API_KEY`, `SUPABASE_SERVICE_ROLE_KEY`, `SUPABASE_JWT_SECRET`, and `DATABASE_URL` exist only on the backend environment.
2. **Authentication & Authorization**: Every user endpoint verifies the Supabase JWT (`sub` + `email`) via JWKS or `SUPABASE_JWT_SECRET` and derives `user_id` exclusively from verified claims. Admin endpoints additionally enforce role membership via `ADMIN_EMAILS`.
3. **Row Level Security**: PostgreSQL RLS policies (`auth.uid()::text = user_id::text`) enforce tenant isolation inside Supabase itself.
4. **Untrusted Content Isolation**: Uploaded resumes and job descriptions are wrapped in `<UNTRUSTED_RESUME_TEXT>` delimiters. The LangGraph agent inspects user turns for prompt-injection patterns and never executes arbitrary shell commands or raw SQL.
5. **Upload Validation**: `/api/v1/resumes/upload` validates file extension (`.pdf`, `.docx`), size (`<= MAX_UPLOAD_SIZE_MB`), and binary magic signatures (`%PDF` / `PK\x03\x04`) before parsing.
6. **Structured Log Redaction**: `app/core/logging.py` automatically masks Bearer tokens, Gemini keys (`AIza...`), Groq keys (`gsk_...`), JWTs, and PostgreSQL connection passwords before emitting JSON logs.
7. **Rate Limiting & CORS**: Sliding-window per-user/IP rate limits protect API and `/chat` endpoints; CORS origins are explicitly restricted via `CORS_ORIGINS`.
8. **Data Rights**: Users can export all personal records (`GET /api/v1/account/export`), delete individual conversation threads (`DELETE /api/v1/conversations/{id}`), or delete their entire account (`DELETE /api/v1/account`).
