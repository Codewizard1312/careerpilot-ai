import asyncio
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.db.base import Base
from app.db.session import get_engine, get_session_factory
from app.evaluation.runner import EvaluationRunner
from app.ingestion.pipeline import JobIngestionPipeline, load_jobs_from_json
import app.models  # noqa: F401


async def main() -> None:
    root = Path(__file__).resolve().parents[2]
    engine = get_engine()
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    factory = get_session_factory()
    async with factory() as db:
        # Ensure dataset is seeded before benchmarking
        seed_path = root / "datasets" / "samples" / "jobs_seed.json"
        records = load_jobs_from_json(seed_path)
        await JobIngestionPipeline(db).ingest_records(records, source="synthetic_demo")

        result = await EvaluationRunner(db).run_full_benchmark()
        print(json.dumps(result, indent=2))


if __name__ == "__main__":
    asyncio.run(main())
