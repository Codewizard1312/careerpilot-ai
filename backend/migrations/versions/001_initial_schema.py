"""Initial CareerPilot AI schema with pgvector, FTS, and RLS

Revision ID: 001_initial_schema
Revises:
Create Date: 2026-12-17
"""
from collections.abc import Sequence

from alembic import op

import app.models  # noqa: F401
from app.db.base import Base

revision: str = "001_initial_schema"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

USER_OWNED_TABLES = [
    "user_preferences",
    "user_skills",
    "resumes",
    "conversations",
    "messages",
    "agent_tool_calls",
    "saved_jobs",
    "applications",
    "application_status_history",
    "recommendation_feedback",
]


def upgrade() -> None:
    bind = op.get_bind()
    is_pg = bind.dialect.name == "postgresql"

    if is_pg:
        op.execute("CREATE EXTENSION IF NOT EXISTS vector;")
        op.execute("CREATE EXTENSION IF NOT EXISTS pgcrypto;")

    # Create all tables defined in SQLAlchemy metadata
    Base.metadata.create_all(bind=bind)

    if is_pg:
        # Full-text search generated column and GIN index on jobs
        op.execute(
            """
            ALTER TABLE jobs
            ADD COLUMN IF NOT EXISTS search_tsv tsvector
            GENERATED ALWAYS AS (
                to_tsvector(
                    'english',
                    coalesce(title, '') || ' ' || coalesce(location, '') || ' ' ||
                    coalesce(description, '') || ' ' || coalesce(search_text, '')
                )
            ) STORED;
            """
        )
        op.execute(
            "CREATE INDEX IF NOT EXISTS ix_jobs_search_tsv ON jobs USING GIN (search_tsv);"
        )
        op.execute(
            "CREATE INDEX IF NOT EXISTS ix_agent_tool_calls_message_id ON agent_tool_calls (message_id);"
        )
        op.execute(
            """
            CREATE INDEX IF NOT EXISTS ix_job_embeddings_hnsw
            ON job_embeddings USING hnsw (embedding vector_cosine_ops)
            WITH (m = 16, ef_construction = 64);
            """
        )

        # Row Level Security for profile and user-owned tables
        op.execute("ALTER TABLE profiles ENABLE ROW LEVEL SECURITY;")
        op.execute(
            """
            DO $$
            BEGIN
                IF NOT EXISTS (
                    SELECT 1 FROM pg_policies WHERE tablename = 'profiles' AND policyname = 'profiles_owner_policy'
                ) THEN
                    CREATE POLICY profiles_owner_policy ON profiles
                        USING (auth.uid()::text = id::text)
                        WITH CHECK (auth.uid()::text = id::text);
                END IF;
            END $$;
            """
        )

        for tbl in USER_OWNED_TABLES:
            op.execute(f"ALTER TABLE {tbl} ENABLE ROW LEVEL SECURITY;")
            op.execute(
                f"""
                DO $$
                BEGIN
                    IF NOT EXISTS (
                        SELECT 1 FROM pg_policies WHERE tablename = '{tbl}' AND policyname = '{tbl}_owner_policy'
                    ) THEN
                        CREATE POLICY {tbl}_owner_policy ON {tbl}
                            TO authenticated
                            USING ((select auth.uid())::text = user_id::text)
                            WITH CHECK ((select auth.uid())::text = user_id::text);
                    END IF;
                END $$;
                """  # noqa: S608
            )

        # Public read access for active jobs, companies, skills
        for pub_tbl in ("companies", "jobs", "skills", "job_skills", "job_embeddings"):
            op.execute(f"ALTER TABLE {pub_tbl} ENABLE ROW LEVEL SECURITY;")
            op.execute(
                f"""
                DO $$
                BEGIN
                    IF NOT EXISTS (
                        SELECT 1 FROM pg_policies WHERE tablename = '{pub_tbl}' AND policyname = '{pub_tbl}_public_read'
                    ) THEN
                        CREATE POLICY {pub_tbl}_public_read ON {pub_tbl}
                            FOR SELECT USING (true);
                    END IF;
                END $$;
                """  # noqa: S608
            )


def downgrade() -> None:
    bind = op.get_bind()
    Base.metadata.drop_all(bind=bind)
