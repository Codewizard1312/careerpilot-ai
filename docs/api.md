# CareerPilot AI — REST API Reference (`/api/v1`)

All protected endpoints verify Supabase JWTs (`Authorization: Bearer <token>`) and return structured errors:
```json
{ "error": { "code": "ERROR_CODE", "message": "Human readable summary", "request_id": "..." } }
```

## Endpoints

| Method | Path | Auth | Description |
| --- | --- | --- | --- |
| `GET` | `/api/v1/health` | Public | Liveness probe |
| `GET` | `/api/v1/ready` | Public | Readiness & provider status |
| `GET` | `/api/v1/jobs` | Public | Paginated active job listing with hard metadata filters |
| `GET` | `/api/v1/jobs/{id}` | Public | Full job details, company metadata, and verification timestamp |
| `POST` | `/api/v1/jobs/search` | Optional | Hybrid semantic + FTS + RRF search (`hybrid` / `vector` / `keyword`) |
| `GET` | `/api/v1/recommendations` | Required | Personalised 6-factor hybrid recommendations with score breakdown |
| `POST` | `/api/v1/feedback` | Required | Record `interested`, `not_interested`, `saved`, or `applied` signals |
| `POST` | `/api/v1/chat` | Required | Synchronous LangGraph conversational agent turn |
| `POST` | `/api/v1/chat/stream` | Required | Server-Sent Events (`status`, `tool`, `jobs`, `token`, `done`) |
| `GET` | `/api/v1/conversations` | Required | List user's conversation threads |
| `GET` | `/api/v1/conversations/{id}` | Required | Retrieve messages, active constraints, and tool call logs |
| `DELETE` | `/api/v1/conversations/{id}` | Required | Permanently delete conversation memory |
| `GET` | `/api/v1/resumes` | Required | List user's uploaded resumes |
| `POST` | `/api/v1/resumes/upload` | Required | Upload & parse PDF/DOCX resume (<= 5 MB) |
| `GET` | `/api/v1/resumes/{id}` | Required | Retrieve parsed resume record |
| `PATCH` | `/api/v1/resumes/{id}` | Required | Review, edit, and sync extracted skills to profile |
| `POST` | `/api/v1/resumes/{id}/analyse` | Required | Generate skill gaps, keyword tips, and job compatibility |
| `GET` | `/api/v1/profile` | Required | Get authenticated user profile |
| `PATCH` | `/api/v1/profile` | Required | Update profile fields |
| `GET` | `/api/v1/preferences` | Required | Get onboarding preferences and synced skills |
| `PATCH` | `/api/v1/preferences` | Required | Update onboarding preferences and skills |
| `GET` | `/api/v1/account/export` | Required | Export all user records as JSON |
| `DELETE` | `/api/v1/account` | Required | Permanently delete account and cascade user data |
| `GET` | `/api/v1/saved-jobs` | Required | List saved jobs |
| `POST` | `/api/v1/saved-jobs` | Required | Bookmark a job |
| `DELETE` | `/api/v1/saved-jobs/{id}` | Required | Remove bookmark by saved ID or job ID |
| `GET` | `/api/v1/applications` | Required | List tracked applications and per-status counts |
| `POST` | `/api/v1/applications` | Required | Add or update application in tracker |
| `PATCH` | `/api/v1/applications/{id}` | Required | Transition Kanban status, notes, order, or interview date |
| `GET` | `/api/v1/admin/evaluations` | Admin | View persisted evaluation benchmarks and ingestion runs |
| `POST` | `/api/v1/admin/evaluations/run` | Admin | Execute 60-case benchmark suite and persist metrics |
