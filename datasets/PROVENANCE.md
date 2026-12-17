# Dataset Provenance

## `datasets/samples/jobs_seed.json` and `datasets/samples/jobs_seed.csv`

- **Status**: Synthetic demonstration dataset (`is_synthetic = true`, `source = "synthetic_demo"`).
- **Count**: 300 listings (294 active, 6 intentionally expired for expiry-lifecycle verification; ~10% with `salary_period = "unknown"` for unknown-compensation filter verification).
- **Purpose**: Provide a reproducible, legally clean, zero-scraping development and evaluation corpus across AI/LLM Engineering, Python Backend, Full-Stack Next.js, Data & ML Analytics, Cloud/DevOps, and Security/QA roles.
- **Important Notice**: Company names and application URLs (`https://careers.example.test/...`) are synthetic placeholders and must never be represented as live external job postings. The ingestion pipeline also supports importing real CSV/JSON exports or permitted public employer JSON feeds while preserving `source` and `is_synthetic` provenance flags.
