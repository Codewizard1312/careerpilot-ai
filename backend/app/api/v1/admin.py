from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.security import AuthenticatedUser, require_admin
from app.db.session import get_db
from app.evaluation.runner import EvaluationRunner
from app.models.entities import EvaluationRun, IngestionRun

router = APIRouter(prefix="/admin", tags=["Admin & Evaluation"])


@router.get("/evaluations")
async def list_evaluations(
    _: AuthenticatedUser = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
) -> dict:
    runs_res = await db.execute(
        select(EvaluationRun)
        .options(selectinload(EvaluationRun.results))
        .order_by(EvaluationRun.started_at.desc())
        .limit(10)
    )
    runs = []
    for r in runs_res.scalars().all():
        runs.append(
            {
                "id": r.id,
                "name": r.name,
                "retrieval_mode": r.retrieval_mode,
                "llm_provider": r.llm_provider,
                "llm_model": r.llm_model,
                "embedding_model": r.embedding_model,
                "dataset_version": r.dataset_version,
                "config": r.config,
                "summary_metrics": r.summary_metrics,
                "started_at": r.started_at.isoformat(),
                "completed_at": r.completed_at.isoformat() if r.completed_at else None,
                "results": [
                    {
                        "case_id": res.case_id,
                        "category": res.category,
                        "passed": res.passed,
                        "metrics": res.metrics,
                        "latency_ms": res.latency_ms,
                        "estimated_tokens": res.estimated_tokens,
                        "details": res.details,
                    }
                    for res in r.results
                ],
            }
        )

    ing_res = await db.execute(
        select(IngestionRun).order_by(IngestionRun.started_at.desc()).limit(10)
    )
    ingestion_runs = [
        {
            "id": i.id,
            "source": i.source,
            "status": i.status,
            "total_seen": i.total_seen,
            "inserted_count": i.inserted_count,
            "updated_count": i.updated_count,
            "skipped_count": i.skipped_count,
            "expired_count": i.expired_count,
            "started_at": i.started_at.isoformat(),
        }
        for i in ing_res.scalars().all()
    ]
    return {"evaluation_runs": runs, "ingestion_runs": ingestion_runs}


@router.post("/evaluations/run")
async def trigger_evaluation_run(
    _: AuthenticatedUser = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
) -> dict:
    return await EvaluationRunner(db).run_full_benchmark()
