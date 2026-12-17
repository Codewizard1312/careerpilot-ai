# CareerPilot AI — Database Architecture

## 1. Design Decisions

1. **PostgreSQL + pgvector**: Unifies relational user/job/tracker state, PostgreSQL native `tsvector` full-text search (GIN index), and 768-dimension semantic vector search (`HNSW` `vector_cosine_ops`) inside a single managed Supabase database.
2. **Normalized 20-Table Schema**: Separates `companies`, `jobs`, `skills`, `job_skills`, and `job_embeddings` so company metadata and skill tags are not duplicated across listings, and embeddings can be updated selectively via `content_hash`.
3. **Row Level Security (RLS)**: Every user-owned table (`user_preferences`, `user_skills`, `resumes`, `conversations`, `messages`, `agent_tool_calls`, `saved_jobs`, `applications`, `application_status_history`, `recommendation_feedback`) enforces `auth.uid()::text = user_id::text` at the PostgreSQL layer, complementing FastAPI JWT authorization.
4. **Cross-Dialect Testability**: Custom SQLAlchemy `GUID`, `JSONType`, and `VectorType` types map to PostgreSQL `UUID`/`JSONB`/`VECTOR(768)` in production and `VARCHAR(36)`/`JSON` in fast offline SQLite test runs.

## 2. Entity Relationship Diagram

```mermaid
erDiagram
    profiles ||--o| user_preferences : has
    profiles ||--o{ user_skills : has
    skills ||--o{ user_skills : referenced_by
    profiles ||--o{ resumes : owns
    profiles ||--o{ conversations : starts
    conversations ||--o{ messages : contains
    conversations ||--o{ agent_tool_calls : logs
    profiles ||--o{ saved_jobs : bookmarks
    profiles ||--o{ applications : tracks
    applications ||--o{ application_status_history : records
    profiles ||--o{ recommendation_feedback : submits
    companies ||--o{ jobs : publishes
    jobs ||--o{ job_skills : requires
    skills ||--o{ job_skills : tags
    jobs ||--o| job_embeddings : embeds
    jobs ||--o{ saved_jobs : saved_in
    jobs ||--o{ applications : tracked_in
    evaluation_runs ||--o{ evaluation_results : contains
```

## 3. Indexes & Query Plans

- `ix_jobs_search_tsv`: GIN index on `jobs.search_tsv` (`GENERATED ALWAYS AS (to_tsvector('english', ...)) STORED`) for sub-10ms lexical ranking via `websearch_to_tsquery`.
- `ix_job_embeddings_hnsw`: `CREATE INDEX ix_job_embeddings_hnsw ON job_embeddings USING hnsw (embedding vector_cosine_ops) WITH (m = 16, ef_construction = 64);` for approximate nearest neighbor cosine distance (`<=>`) without full sequential scans as the catalog scales to 10,000+ listings.
- `ix_jobs_filters`: Composite B-tree index on `(is_active, work_mode, employment_type, location)` so hard filters prune inactive/ineligible rows before ranking.
