import uuid

import pytest

from app.db.session import get_session_factory
from app.evaluation.runner import EvaluationRunner
from tests.conftest import make_jwt


@pytest.mark.asyncio
async def test_saved_jobs_and_kanban_application_tracker(client):
    uid = str(uuid.uuid4())
    hdr = {"Authorization": f"Bearer {make_jwt(uid, 'tracker_user@example.com', 'Kabir')}"}

    jobs_res = await client.get("/api/v1/jobs?page=1&page_size=2")
    assert jobs_res.status_code == 200
    job_id = jobs_res.json()["items"][0]["id"]

    # Save job
    s_res = await client.post("/api/v1/saved-jobs", headers=hdr, json={"job_id": job_id, "notes": "Top target"})
    assert s_res.status_code == 200

    # Create application & transition across statuses
    app_res = await client.post(
        "/api/v1/applications",
        headers=hdr,
        json={"job_id": job_id, "status": "saved", "notes": "Preparing resume"},
    )
    assert app_res.status_code == 200
    app_id = app_res.json()["id"]

    p1 = await client.patch(
        f"/api/v1/applications/{app_id}",
        headers=hdr,
        json={"status": "applied", "status_note": "Submitted via portal"},
    )
    assert p1.status_code == 200
    assert p1.json()["applied_at"] is not None

    p2 = await client.patch(
        f"/api/v1/applications/{app_id}",
        headers=hdr,
        json={"status": "interview", "status_note": "Technical round scheduled"},
    )
    assert p2.status_code == 200
    assert len(p2.json()["history"]) == 3

    list_res = await client.get("/api/v1/applications", headers=hdr)
    assert list_res.status_code == 200
    assert list_res.json()["counts_by_status"]["interview"] == 1


@pytest.mark.asyncio
async def test_evaluation_runner_executes_all_60_cases(seeded_db):
    factory = get_session_factory()
    async with factory() as db:
        out = await EvaluationRunner(db).run_full_benchmark()
    summary = out["summary_metrics"]
    assert summary["total_cases"] == 60
    assert summary["overall_pass_rate"] >= 0.85
    assert summary["json_validation_success_rate"] == 1.0
    assert summary["tool_call_accuracy"] >= 0.85
    assert "keyword" in summary["retrieval_comparison"]
    assert "hybrid" in summary["retrieval_comparison"]
