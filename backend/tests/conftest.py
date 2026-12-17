import os
from pathlib import Path

import pytest
from httpx import ASGITransport, AsyncClient
from jose import jwt

# Configure isolated test environment before importing app modules
TEST_DB_PATH = Path(__file__).resolve().parent / "test_careerpilot.db"
os.environ["ENVIRONMENT"] = "test"
os.environ["DATABASE_URL"] = f"sqlite+aiosqlite:///{TEST_DB_PATH.as_posix()}"
os.environ["DIRECT_DATABASE_URL"] = f"sqlite:///{TEST_DB_PATH.as_posix()}"
os.environ["SUPABASE_JWT_SECRET"] = "test-super-secret-jwt-key-for-ci-only"
os.environ["ADMIN_EMAILS"] = "admin@careerpilot.test"
os.environ["LLM_PROVIDER"] = "mock"
os.environ["EMBEDDING_PROVIDER"] = "mock"
os.environ["ALLOW_DEV_AUTH_BYPASS"] = "true"

import app.models  # noqa: E402, F401
from app.core.config import get_settings  # noqa: E402
from app.core.rate_limit import rate_limiter  # noqa: E402
from app.db.base import Base  # noqa: E402
from app.db.session import get_engine, get_session_factory, reset_db_engine  # noqa: E402
from app.ingestion.pipeline import JobIngestionPipeline, load_jobs_from_json  # noqa: E402
from app.main import create_app  # noqa: E402


def make_jwt(user_id: str, email: str, full_name: str = "Test User") -> str:
    return jwt.encode(
        {"sub": user_id, "email": email, "user_metadata": {"full_name": full_name}},
        "test-super-secret-jwt-key-for-ci-only",
        algorithm="HS256",
    )


@pytest.fixture(scope="session")
def test_app():
    get_settings.cache_clear()
    reset_db_engine()
    if TEST_DB_PATH.exists():
        TEST_DB_PATH.unlink()
    return create_app()


@pytest.fixture(scope="session")
async def seeded_db(test_app):
    engine = get_engine()
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)

    root = Path(__file__).resolve().parents[2]
    records = load_jobs_from_json(root / "datasets" / "samples" / "jobs_seed.json")
    factory = get_session_factory()
    async with factory() as db:
        await JobIngestionPipeline(db).ingest_records(records[:60] + records[294:], source="synthetic_demo")
    yield
    await engine.dispose()
    if TEST_DB_PATH.exists():
        TEST_DB_PATH.unlink()


@pytest.fixture(autouse=True)
def reset_rate_limiter():
    rate_limiter.clear()


@pytest.fixture
async def client(test_app, seeded_db):
    async with AsyncClient(
        transport=ASGITransport(app=test_app),
        base_url="http://testserver",
    ) as ac:
        yield ac
