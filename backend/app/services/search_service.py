import logging
import re
import time
from typing import Any

import numpy as np
from sqlalchemy import and_, or_, select, text
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.entities import Job, JobSkill, SearchLog
from app.schemas.job import JobDetail, JobSearchFilters, JobSearchRequest, JobSearchResponse, JobSummary
from app.services.llm_provider import AIProviderClient, ProviderUnavailableError

logger = logging.getLogger("careerpilot.search")


def _tokenize(text_val: str) -> list[str]:
    return [t for t in re.findall(r"[a-z0-9+.#-]+", text_val.lower()) if len(t) > 1]


def job_to_summary(
    job: Job,
    score: float | None = None,
    kw_score: float | None = None,
    sem_score: float | None = None,
    explanation: str | None = None,
) -> JobSummary:
    req = [js.skill.name for js in job.job_skills if js.requirement_type == "required" and js.skill]
    pref = [js.skill.name for js in job.job_skills if js.requirement_type == "preferred" and js.skill]
    return JobSummary(
        id=job.id,
        external_id=job.external_id,
        title=job.title,
        company_name=job.company.name if job.company else "Unknown",
        company_industry=job.company.industry if job.company else "Technology",
        location=job.location,
        work_mode=job.work_mode,
        employment_type=job.employment_type,
        min_experience_years=job.min_experience_years,
        max_experience_years=job.max_experience_years,
        min_salary=job.min_salary,
        max_salary=job.max_salary,
        salary_currency=job.salary_currency,
        salary_period=job.salary_period,
        required_skills=req,
        preferred_skills=pref,
        application_url=job.application_url,
        source=job.source,
        is_synthetic=job.is_synthetic,
        posted_at=job.posted_at,
        expires_at=job.expires_at,
        is_active=job.is_active,
        score=round(score, 4) if score is not None else None,
        keyword_score=round(kw_score, 4) if kw_score is not None else None,
        semantic_score=round(sem_score, 4) if sem_score is not None else None,
        match_explanation=explanation,
    )


class SearchService:
    def __init__(self, db: AsyncSession, ai_client: AIProviderClient | None = None) -> None:
        self.db = db
        self.ai_client = ai_client or AIProviderClient()

    def _build_hard_filter_clauses(self, filters: JobSearchFilters) -> list[Any]:
        clauses: list[Any] = []
        if filters.active_only:
            clauses.append(Job.is_active.is_(True))
        if filters.work_mode:
            clauses.append(Job.work_mode == filters.work_mode)
        if filters.employment_type:
            clauses.append(Job.employment_type == filters.employment_type)
        if filters.location:
            loc = filters.location.strip()
            if loc:
                clauses.append(Job.location.ilike(f"%{loc}%"))
        if filters.max_experience_years is not None:
            clauses.append(Job.min_experience_years <= filters.max_experience_years)
        if filters.min_salary is not None:
            if filters.include_unknown_salary:
                clauses.append(
                    or_(
                        Job.min_salary >= filters.min_salary,
                        Job.max_salary >= filters.min_salary,
                        Job.salary_period == "unknown",
                        Job.min_salary.is_(None),
                    )
                )
            else:
                clauses.append(
                    and_(
                        Job.salary_period != "unknown",
                        or_(
                            Job.min_salary >= filters.min_salary,
                            Job.max_salary >= filters.min_salary,
                        ),
                    )
                )
        return clauses

    async def list_jobs(
        self,
        page: int = 1,
        page_size: int = 20,
        filters: JobSearchFilters | None = None,
    ) -> JobSearchResponse:
        start = time.perf_counter()
        flt = filters or JobSearchFilters()
        clauses = self._build_hard_filter_clauses(flt)
        stmt = (
            select(Job)
            .options(
                selectinload(Job.company),
                selectinload(Job.job_skills).selectinload(JobSkill.skill),
            )
            .where(*clauses)
            .order_by(Job.posted_at.desc())
        )
        res = await self.db.execute(stmt)
        all_jobs = list(res.scalars().all())
        if flt.skills:
            wanted = {s.strip().lower() for s in flt.skills if s.strip()}
            all_jobs = [
                j
                for j in all_jobs
                if wanted & {js.skill.name.lower() for js in j.job_skills if js.skill}
            ]
        total = len(all_jobs)
        offset = (page - 1) * page_size
        page_items = [job_to_summary(j) for j in all_jobs[offset : offset + page_size]]
        return JobSearchResponse(
            items=page_items,
            total=total,
            page=page,
            page_size=page_size,
            mode_used="browse",
            latency_ms=round((time.perf_counter() - start) * 1000, 2),
        )

    async def get_job(self, job_id: str) -> JobDetail | None:
        stmt = (
            select(Job)
            .options(
                selectinload(Job.company),
                selectinload(Job.job_skills).selectinload(JobSkill.skill),
            )
            .where(Job.id == job_id)
        )
        res = await self.db.execute(stmt)
        job = res.scalar_one_or_none()
        if job is None:
            return None
        summary = job_to_summary(job)
        return JobDetail(
            **summary.model_dump(),
            description=job.description,
            company_size=job.company.size_band if job.company else "Startup",
            company_hq=job.company.headquarters if job.company else "India",
            last_verified_at=job.last_verified_at,
        )

    async def search_jobs(
        self,
        req: JobSearchRequest,
        user_id: str | None = None,
        log_search: bool = True,
    ) -> JobSearchResponse:
        start = time.perf_counter()
        query = req.query.strip()
        if not query:
            return await self.list_jobs(page=req.page, page_size=req.page_size, filters=req.filters)

        clauses = self._build_hard_filter_clauses(req.filters)
        stmt = (
            select(Job)
            .options(
                selectinload(Job.company),
                selectinload(Job.job_skills).selectinload(JobSkill.skill),
                selectinload(Job.embedding_record),
            )
            .where(*clauses)
        )
        res = await self.db.execute(stmt)
        candidates = list(res.scalars().all())

        if req.filters.skills:
            wanted = {s.strip().lower() for s in req.filters.skills if s.strip()}
            candidates = [
                j
                for j in candidates
                if wanted & {js.skill.name.lower() for js in j.job_skills if js.skill}
            ]

        if not candidates:
            return JobSearchResponse(
                items=[],
                total=0,
                page=req.page,
                page_size=req.page_size,
                mode_used=req.mode,
                latency_ms=round((time.perf_counter() - start) * 1000, 2),
            )

        mode_used = req.mode
        degraded = False
        notice: str | None = None

        kw_scores = await self._compute_keyword_scores(query, candidates)
        sem_scores: dict[str, float] = {}
        if req.mode in {"hybrid", "vector"}:
            try:
                query_vec, _ = await self.ai_client.embed_text(query)
                sem_scores = await self._compute_vector_scores(query_vec, candidates)
            except ProviderUnavailableError as exc:
                logger.warning("Embedding unavailable during search, falling back to keyword: %s", exc)
                mode_used = "keyword"
                degraded = True
                notice = "Semantic embeddings temporarily unavailable; showing keyword search results."

        ranked = self._fuse_and_rerank(
            query=query,
            candidates=candidates,
            kw_scores=kw_scores,
            sem_scores=sem_scores,
            mode=mode_used,
            filters=req.filters,
        )

        total = len(ranked)
        offset = (req.page - 1) * req.page_size
        page_slice = ranked[offset : offset + req.page_size]
        latency_ms = round((time.perf_counter() - start) * 1000, 2)

        if log_search:
            try:
                self.db.add(
                    SearchLog(
                        user_id=user_id,
                        query_text=query,
                        filters=req.filters.model_dump(),
                        retrieval_mode=mode_used,
                        result_count=total,
                        latency_ms=latency_ms,
                    )
                )
                await self.db.commit()
            except Exception:
                await self.db.rollback()

        return JobSearchResponse(
            items=page_slice,
            total=total,
            page=req.page,
            page_size=req.page_size,
            mode_used=mode_used,
            degraded_mode=degraded,
            notice=notice,
            latency_ms=latency_ms,
        )

    async def _compute_keyword_scores(self, query: str, candidates: list[Job]) -> dict[str, float]:
        dialect = self.db.bind.dialect.name if self.db.bind else "sqlite"
        if dialect == "postgresql":
            try:
                ids = [j.id for j in candidates]
                pg_sql = text(
                    """
                    SELECT id::text, ts_rank_cd(search_tsv, websearch_to_tsquery('english', :q)) AS rank
                    FROM jobs
                    WHERE id::text = ANY(:ids)
                      AND search_tsv @@ websearch_to_tsquery('english', :q)
                    """
                )
                pg_res = await self.db.execute(pg_sql, {"q": query, "ids": ids})
                pg_scores = {row[0]: float(row[1]) for row in pg_res.fetchall()}
                if pg_scores:
                    max_s = max(pg_scores.values()) or 1.0
                    return {k: v / max_s for k, v in pg_scores.items()}
            except Exception:
                pass

        q_tokens = _tokenize(query)
        if not q_tokens:
            return {}
        scores: dict[str, float] = {}
        for job in candidates:
            title_l = job.title.lower()
            skills_l = " ".join(js.skill.name.lower() for js in job.job_skills if js.skill)
            loc_l = job.location.lower()
            desc_l = job.description.lower()
            raw = 0.0
            for tok in q_tokens:
                if tok in title_l:
                    raw += 3.0
                if tok in skills_l:
                    raw += 2.5
                if tok in loc_l:
                    raw += 1.5
                if tok in desc_l:
                    raw += 1.0
            if raw > 0:
                scores[job.id] = raw / (len(q_tokens) * 5.0)
        return scores

    async def _compute_vector_scores(
        self, query_vec: list[float], candidates: list[Job]
    ) -> dict[str, float]:
        dialect = self.db.bind.dialect.name if self.db.bind else "sqlite"
        if dialect == "postgresql":
            try:
                ids = [j.id for j in candidates]
                vec_literal = "[" + ",".join(f"{x:.6f}" for x in query_vec) + "]"
                pg_sql = text(
                    """
                    SELECT job_id::text, 1 - (embedding <=> CAST(:qvec AS vector)) AS sim
                    FROM job_embeddings
                    WHERE job_id::text = ANY(:ids)
                    ORDER BY embedding <=> CAST(:qvec AS vector)
                    LIMIT 250
                    """
                )
                pg_res = await self.db.execute(pg_sql, {"qvec": vec_literal, "ids": ids})
                return {row[0]: max(0.0, float(row[1])) for row in pg_res.fetchall()}
            except Exception:
                pass

        q_np = np.asarray(query_vec, dtype=np.float32)
        q_norm = float(np.linalg.norm(q_np)) or 1.0
        q_np = q_np / q_norm
        scores: dict[str, float] = {}
        for job in candidates:
            emb_rec = job.embedding_record
            if emb_rec is None or not emb_rec.embedding:
                continue
            v_np = np.asarray(emb_rec.embedding, dtype=np.float32)
            v_norm = float(np.linalg.norm(v_np))
            if v_norm > 1e-8 and v_np.shape == q_np.shape:
                sim = float(np.dot(q_np, v_np / v_norm))
                scores[job.id] = max(0.0, sim)
        return scores

    def _fuse_and_rerank(
        self,
        query: str,
        candidates: list[Job],
        kw_scores: dict[str, float],
        sem_scores: dict[str, float],
        mode: str,
        filters: JobSearchFilters,
    ) -> list[JobSummary]:
        kw_ranked = sorted(kw_scores.items(), key=lambda x: x[1], reverse=True)
        sem_ranked = sorted(sem_scores.items(), key=lambda x: x[1], reverse=True)
        kw_rank_map = {jid: idx + 1 for idx, (jid, _) in enumerate(kw_ranked)}
        sem_rank_map = {jid: idx + 1 for idx, (jid, _) in enumerate(sem_ranked)}

        q_tokens = set(_tokenize(query))
        k_rrf = 60.0
        scored_items: list[tuple[float, JobSummary]] = []

        for job in candidates:
            kw_s = kw_scores.get(job.id, 0.0)
            sem_s = sem_scores.get(job.id, 0.0)

            if mode == "keyword":
                if kw_s <= 0:
                    continue
                fused = kw_s
            elif mode == "vector":
                fused = sem_s
            else:
                rrf = 0.0
                if job.id in sem_rank_map:
                    rrf += 0.6 / (k_rrf + sem_rank_map[job.id])
                if job.id in kw_rank_map:
                    rrf += 0.4 / (k_rrf + kw_rank_map[job.id])
                fused = (rrf * 35.0) + (0.45 * sem_s) + (0.25 * kw_s)

            job_skills = [js.skill.name for js in job.job_skills if js.skill]
            matched_tokens = [s for s in job_skills if any(t in s.lower() for t in q_tokens)]
            reasons: list[str] = []
            if sem_s >= 0.35:
                reasons.append(f"semantic alignment ({sem_s:.2f})")
            if kw_s > 0.1:
                reasons.append(f"keyword match ({kw_s:.2f})")
            if matched_tokens:
                reasons.append("skills: " + ", ".join(matched_tokens[:4]))
            if filters.work_mode:
                reasons.append(f"{job.work_mode} filter")
            if filters.employment_type:
                reasons.append(f"{job.employment_type.replace('_', ' ')} filter")
            explanation = "Matched via " + "; ".join(reasons) if reasons else "Matched active catalog filters"

            summary = job_to_summary(
                job,
                score=fused,
                kw_score=kw_s,
                sem_score=sem_s if mode != "keyword" else None,
                explanation=explanation,
            )
            scored_items.append((fused, summary))

        scored_items.sort(key=lambda pair: pair[0], reverse=True)
        return [item for _, item in scored_items]
