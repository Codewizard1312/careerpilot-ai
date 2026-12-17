import csv
import hashlib
import json
import logging
import re
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import httpx
from pydantic import BaseModel, Field, field_validator
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.entities import Company, IngestionRun, Job, JobEmbedding, JobSkill, Skill
from app.services.llm_provider import AIProviderClient

logger = logging.getLogger("careerpilot.ingestion")


def _slugify(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", value.strip().lower()).strip("-") or "item"


def _parse_dt(val: str | datetime | None) -> datetime | None:
    if val is None or val == "":
        return None
    if isinstance(val, datetime):
        return val if val.tzinfo else val.replace(tzinfo=UTC)
    dt = datetime.fromisoformat(str(val).replace("Z", "+00:00"))
    return dt if dt.tzinfo else dt.replace(tzinfo=UTC)


class IngestJobRecord(BaseModel):
    external_id: str = Field(min_length=1, max_length=128)
    title: str = Field(min_length=2, max_length=220)
    company: str = Field(min_length=1, max_length=160)
    company_industry: str = "Technology"
    company_size: str = "Startup"
    company_hq: str = "India"
    description: str = Field(min_length=10)
    required_skills: list[str] = Field(default_factory=list)
    preferred_skills: list[str] = Field(default_factory=list)
    location: str = "Remote (India)"
    work_mode: str = "remote"
    employment_type: str = "full_time"
    min_experience_years: float = Field(default=0.0, ge=0.0, le=50.0)
    max_experience_years: float | None = Field(default=None, ge=0.0, le=50.0)
    min_salary: int | None = Field(default=None, ge=0)
    max_salary: int | None = Field(default=None, ge=0)
    salary_currency: str = "INR"
    salary_period: str = "unknown"
    application_url: str = Field(min_length=4, max_length=512)
    source: str = "synthetic_demo"
    is_synthetic: bool = True
    posted_at: datetime | None = None
    expires_at: datetime | None = None
    last_verified_at: datetime | None = None

    @field_validator("work_mode", mode="before")
    @classmethod
    def norm_work_mode(cls, v: Any) -> str:
        s = str(v or "remote").strip().lower()
        if "remote" in s or "wfh" in s:
            return "remote"
        if "hybrid" in s:
            return "hybrid"
        return "onsite"

    @field_validator("employment_type", mode="before")
    @classmethod
    def norm_emp_type(cls, v: Any) -> str:
        s = str(v or "full_time").strip().lower().replace("-", "_").replace(" ", "_")
        if "intern" in s:
            return "internship"
        if "part" in s:
            return "part_time"
        if "contract" in s or "freelance" in s:
            return "contract"
        return "full_time"

    @field_validator("salary_period", mode="before")
    @classmethod
    def norm_period(cls, v: Any) -> str:
        s = str(v or "unknown").strip().lower()
        if s in {"monthly", "month", "mo"}:
            return "monthly"
        if s in {"yearly", "annual", "year", "yr", "ctc"}:
            return "yearly"
        if s in {"hourly", "hour", "hr"}:
            return "hourly"
        return "unknown"

    def content_hash(self) -> str:
        canonical = json.dumps(
            {
                "title": self.title.strip(),
                "company": self.company.strip(),
                "description": self.description.strip(),
                "location": self.location.strip(),
                "work_mode": self.work_mode,
                "employment_type": self.employment_type,
                "min_experience_years": self.min_experience_years,
                "max_experience_years": self.max_experience_years,
                "min_salary": self.min_salary,
                "max_salary": self.max_salary,
                "salary_period": self.salary_period,
                "required_skills": sorted(s.strip().lower() for s in self.required_skills),
                "preferred_skills": sorted(s.strip().lower() for s in self.preferred_skills),
                "expires_at": self.expires_at.isoformat() if self.expires_at else None,
            },
            sort_keys=True,
        )
        return hashlib.sha256(canonical.encode("utf-8")).hexdigest()

    def embedding_text(self) -> str:
        skills_str = ", ".join(self.required_skills + self.preferred_skills)
        return (
            f"Title: {self.title}. Company: {self.company}. "
            f"Employment: {self.employment_type}. Work mode: {self.work_mode}. "
            f"Location: {self.location}. Skills: {skills_str}. "
            f"Description: {self.description}"
        )


def load_jobs_from_json(path: Path) -> list[IngestJobRecord]:
    raw = json.loads(path.read_text(encoding="utf-8"))
    return [IngestJobRecord.model_validate(item) for item in raw]


def load_jobs_from_csv(path: Path) -> list[IngestJobRecord]:
    records: list[IngestJobRecord] = []
    with path.open("r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            req = [s.strip() for s in (row.get("required_skills") or "").split(";") if s.strip()]
            pref = [s.strip() for s in (row.get("preferred_skills") or "").split(";") if s.strip()]
            records.append(
                IngestJobRecord.model_validate(
                    {
                        **row,
                        "required_skills": req,
                        "preferred_skills": pref,
                        "min_salary": int(row["min_salary"]) if row.get("min_salary") else None,
                        "max_salary": int(row["max_salary"]) if row.get("max_salary") else None,
                        "min_experience_years": float(row.get("min_experience_years") or 0),
                        "max_experience_years": float(row["max_experience_years"])
                        if row.get("max_experience_years")
                        else None,
                        "is_synthetic": str(row.get("is_synthetic", "true")).lower() == "true",
                    }
                )
            )
    return records


async def fetch_public_job_feed(url: str, timeout: float = 15.0) -> list[IngestJobRecord]:
    async with httpx.AsyncClient(timeout=timeout) as client:
        resp = await client.get(url, headers={"Accept": "application/json"})
        resp.raise_for_status()
        payload = resp.json()
        items = payload.get("jobs", payload) if isinstance(payload, dict) else payload
        return [IngestJobRecord.model_validate(item) for item in items]


class JobIngestionPipeline:
    def __init__(self, db: AsyncSession, ai_client: AIProviderClient | None = None) -> None:
        self.db = db
        self.ai_client = ai_client or AIProviderClient()

    async def deactivate_expired_jobs(self, now: datetime | None = None) -> int:
        ref_now = now or datetime.now(UTC)
        res = await self.db.execute(
            update(Job)
            .where(Job.is_active.is_(True), Job.expires_at.is_not(None), Job.expires_at < ref_now)
            .values(is_active=False)
        )
        await self.db.commit()
        return int(res.rowcount or 0)

    async def ingest_records(
        self, records: list[IngestJobRecord], source: str = "synthetic_demo"
    ) -> IngestionRun:
        now = datetime.now(UTC)
        run = IngestionRun(source=source, status="running", total_seen=len(records), started_at=now)
        self.db.add(run)
        await self.db.flush()

        deduped: dict[str, IngestJobRecord] = {rec.external_id: rec for rec in records}
        company_cache: dict[str, Company] = {}
        skill_cache: dict[str, Skill] = {}
        jobs_needing_embeddings: list[tuple[Job, str, str]] = []
        inserted = updated = skipped = 0

        try:
            for ext_id, rec in deduped.items():
                c_hash = rec.content_hash()
                existing_res = await self.db.execute(select(Job).where(Job.external_id == ext_id))
                existing_job = existing_res.scalar_one_or_none()
                expires_dt = _parse_dt(rec.expires_at)
                is_active = True if (expires_dt is None or expires_dt >= now) else False

                if existing_job is not None and existing_job.content_hash == c_hash:
                    if existing_job.is_active != is_active:
                        existing_job.is_active = is_active
                        updated += 1
                    else:
                        skipped += 1
                    continue

                company = await self._get_or_create_company(rec, company_cache)
                search_text = " ".join(
                    [rec.title, company.name, rec.location, rec.work_mode, rec.employment_type]
                    + rec.required_skills
                    + rec.preferred_skills
                )

                if existing_job is None:
                    job = Job(
                        external_id=ext_id,
                        company_id=company.id,
                        title=rec.title.strip(),
                        description=rec.description.strip(),
                        location=rec.location.strip(),
                        work_mode=rec.work_mode,
                        employment_type=rec.employment_type,
                        min_experience_years=rec.min_experience_years,
                        max_experience_years=rec.max_experience_years,
                        min_salary=rec.min_salary,
                        max_salary=rec.max_salary,
                        salary_currency=rec.salary_currency,
                        salary_period=rec.salary_period,
                        application_url=rec.application_url,
                        source=rec.source,
                        is_synthetic=rec.is_synthetic,
                        content_hash=c_hash,
                        search_text=search_text,
                        posted_at=_parse_dt(rec.posted_at) or now,
                        expires_at=expires_dt,
                        last_verified_at=_parse_dt(rec.last_verified_at) or now,
                        is_active=is_active,
                    )
                    self.db.add(job)
                    await self.db.flush()
                    await self._sync_job_skills(job.id, rec, skill_cache)
                    jobs_needing_embeddings.append((job, rec.embedding_text(), c_hash))
                    inserted += 1
                else:
                    existing_job.company_id = company.id
                    existing_job.title = rec.title.strip()
                    existing_job.description = rec.description.strip()
                    existing_job.location = rec.location.strip()
                    existing_job.work_mode = rec.work_mode
                    existing_job.employment_type = rec.employment_type
                    existing_job.min_experience_years = rec.min_experience_years
                    existing_job.max_experience_years = rec.max_experience_years
                    existing_job.min_salary = rec.min_salary
                    existing_job.max_salary = rec.max_salary
                    existing_job.salary_currency = rec.salary_currency
                    existing_job.salary_period = rec.salary_period
                    existing_job.application_url = rec.application_url
                    existing_job.source = rec.source
                    existing_job.is_synthetic = rec.is_synthetic
                    existing_job.content_hash = c_hash
                    existing_job.search_text = search_text
                    existing_job.expires_at = expires_dt
                    existing_job.last_verified_at = _parse_dt(rec.last_verified_at) or now
                    existing_job.is_active = is_active
                    await self._sync_job_skills(existing_job.id, rec, skill_cache)
                    jobs_needing_embeddings.append((existing_job, rec.embedding_text(), c_hash))
                    updated += 1

            for i in range(0, len(jobs_needing_embeddings), 32):
                chunk = jobs_needing_embeddings[i : i + 32]
                vectors, model_name = await self.ai_client.embed_batch([item[1] for item in chunk])
                for (job, _, c_hash), vec in zip(chunk, vectors, strict=True):
                    emb_res = await self.db.execute(
                        select(JobEmbedding).where(JobEmbedding.job_id == job.id)
                    )
                    emb = emb_res.scalar_one_or_none()
                    if emb is None:
                        self.db.add(
                            JobEmbedding(
                                job_id=job.id,
                                model_name=model_name,
                                dimensions=len(vec),
                                embedding=vec,
                                content_hash=c_hash,
                            )
                        )
                    else:
                        emb.model_name = model_name
                        emb.dimensions = len(vec)
                        emb.embedding = vec
                        emb.content_hash = c_hash

            expired_count = await self.deactivate_expired_jobs(now)
            run.inserted_count = inserted
            run.updated_count = updated
            run.skipped_count = skipped
            run.expired_count = expired_count
            run.status = "completed"
            run.completed_at = datetime.now(UTC)
            await self.db.commit()
            await self.db.refresh(run)
            return run
        except Exception as exc:
            await self.db.rollback()
            logger.exception("Job ingestion failed: %s", exc)
            raise

    async def _get_or_create_company(
        self, rec: IngestJobRecord, cache: dict[str, Company]
    ) -> Company:
        slug = _slugify(rec.company)
        if slug in cache:
            return cache[slug]
        res = await self.db.execute(select(Company).where(Company.slug == slug))
        company = res.scalar_one_or_none()
        if company is None:
            company = Company(
                name=rec.company.strip(),
                slug=slug,
                industry=rec.company_industry,
                size_band=rec.company_size,
                headquarters=rec.company_hq,
                is_synthetic=rec.is_synthetic,
            )
            self.db.add(company)
            await self.db.flush()
        cache[slug] = company
        return company

    async def _sync_job_skills(
        self, job_id: str, rec: IngestJobRecord, cache: dict[str, Skill]
    ) -> None:
        existing_res = await self.db.execute(select(JobSkill).where(JobSkill.job_id == job_id))
        for js in existing_res.scalars().all():
            await self.db.delete(js)
        await self.db.flush()

        seen: set[str] = set()
        for req_type, names in (("required", rec.required_skills), ("preferred", rec.preferred_skills)):
            for raw in names:
                name = raw.strip()
                if not name:
                    continue
                slug = _slugify(name)
                if slug in seen:
                    continue
                seen.add(slug)
                skill = cache.get(slug)
                if skill is None:
                    s_res = await self.db.execute(select(Skill).where(Skill.slug == slug))
                    skill = s_res.scalar_one_or_none()
                    if skill is None:
                        skill = Skill(name=name[:100], slug=slug[:100], category="technical")
                        self.db.add(skill)
                        await self.db.flush()
                    cache[slug] = skill
                self.db.add(JobSkill(job_id=job_id, skill_id=skill.id, requirement_type=req_type))
