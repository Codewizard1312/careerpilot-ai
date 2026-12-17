import pytest

from app.db.session import get_session_factory
from app.ingestion.pipeline import IngestJobRecord, JobIngestionPipeline
from app.services.llm_provider import AIProviderClient, ProviderUnavailableError


@pytest.mark.asyncio
async def test_hybrid_semantic_search_retrieves_llm_nlp_for_chatbot_query(client):
    res = await client.post(
        "/api/v1/jobs/search",
        json={
            "query": "AI chatbot development internship",
            "filters": {"employment_type": "internship"},
            "mode": "hybrid",
            "page": 1,
            "page_size": 10,
        },
    )
    assert res.status_code == 200
    data = res.json()
    assert data["total"] > 0
    titles_and_skills = " ".join(
        j["title"] + " " + " ".join(j["required_skills"]) for j in data["items"]
    ).lower()
    assert any(k in titles_and_skills for k in ("llm", "nlp", "conversational", "ai", "rag"))
    # Verify expired jobs (cp-demo-0295..0300) are excluded
    ext_ids = {j["external_id"] for j in data["items"]}
    assert not (ext_ids & {"cp-demo-0295", "cp-demo-0296", "cp-demo-0300"})


@pytest.mark.asyncio
async def test_hard_filters_and_unknown_salary_handling(client):
    res = await client.post(
        "/api/v1/jobs/search",
        json={
            "query": "Python",
            "filters": {
                "work_mode": "remote",
                "min_salary": 25000,
                "include_unknown_salary": False,
            },
            "mode": "hybrid",
        },
    )
    assert res.status_code == 200
    for item in res.json()["items"]:
        assert item["work_mode"] == "remote"
        assert item["salary_period"] != "unknown"
        assert (item["max_salary"] or item["min_salary"] or 0) >= 25000


@pytest.mark.asyncio
async def test_incremental_ingestion_skips_unchanged_records(seeded_db):
    factory = get_session_factory()
    async with factory() as db:
        rec = IngestJobRecord(
            external_id="inc-test-001",
            title="Test AI Engineer",
            company="TestCorp",
            description="Build FastAPI and pgvector services for career search.",
            required_skills=["Python", "FastAPI"],
            application_url="https://careers.example.test/inc-001",
        )
        run1 = await JobIngestionPipeline(db).ingest_records([rec], source="unit_test")
        assert run1.inserted_count == 1
        run2 = await JobIngestionPipeline(db).ingest_records([rec], source="unit_test")
        assert run2.skipped_count == 1
        assert run2.inserted_count == 0


@pytest.mark.asyncio
async def test_graceful_degradation_when_embedding_provider_fails(seeded_db, monkeypatch):
    async def fail_embed(*args, **kwargs):
        raise ProviderUnavailableError("Quota exhausted", quota_exhausted=True)

    monkeypatch.setattr(AIProviderClient, "embed_text", fail_embed)
    from app.schemas.job import JobSearchRequest
    from app.services.search_service import SearchService

    factory = get_session_factory()
    async with factory() as db:
        res = await SearchService(db).search_jobs(
            JobSearchRequest(query="Python FastAPI", mode="hybrid"), log_search=False
        )
    assert res.degraded_mode is True
    assert res.mode_used == "keyword"
    assert res.total > 0
