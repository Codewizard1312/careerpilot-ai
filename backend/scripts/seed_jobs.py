import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.db.base import Base
from app.db.session import get_engine, get_session_factory
from app.ingestion.pipeline import JobIngestionPipeline, load_jobs_from_json
import app.models  # noqa: F401


async def main() -> None:
    root = Path(__file__).resolve().parents[2]
    seed_path = root / "datasets" / "samples" / "jobs_seed.json"
    engine = get_engine()
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    records = load_jobs_from_json(seed_path)
    factory = get_session_factory()
    async with factory() as db:
        pipeline = JobIngestionPipeline(db)
        run = await pipeline.ingest_records(records, source="synthetic_demo")
        print(
            f"Seed completed: status={run.status} total={run.total_seen} "
            f"inserted={run.inserted_count} updated={run.updated_count} "
            f"skipped={run.skipped_count} expired={run.expired_count}"
        )


if __name__ == "__main__":
    asyncio.run(main())
