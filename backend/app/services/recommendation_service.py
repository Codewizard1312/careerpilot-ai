import math
from datetime import UTC, datetime

import numpy as np
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.entities import (
    Job,
    JobSkill,
    RecommendationFeedback,
    Resume,
    Skill,
    UserPreference,
    UserSkill,
)
from app.schemas.recommendation import (
    FeedbackRequest,
    FeedbackResponse,
    RecommendationItem,
    RecommendationsResponse,
    ScoreBreakdown,
)
from app.services.llm_provider import AIProviderClient, ProviderUnavailableError
from app.services.search_service import job_to_summary

DEFAULT_WEIGHTS = {
    "semantic_relevance": 0.35,
    "skill_compatibility": 0.30,
    "role_preference": 0.15,
    "experience_compatibility": 0.10,
    "location_and_work_mode": 0.05,
    "freshness": 0.05,
}

EXP_LEVEL_MAX_YEARS = {
    "student": 1.0,
    "fresher": 1.5,
    "junior": 3.0,
    "mid": 5.0,
    "senior": 12.0,
}


class RecommendationService:
    def __init__(
        self,
        db: AsyncSession,
        ai_client: AIProviderClient | None = None,
        weights: dict[str, float] | None = None,
    ) -> None:
        self.db = db
        self.ai_client = ai_client or AIProviderClient()
        self.weights = weights or DEFAULT_WEIGHTS

    async def get_recommendations(
        self, user_id: str, limit: int = 20, strict_eligibility: bool = True
    ) -> RecommendationsResponse:
        pref_res = await self.db.execute(
            select(UserPreference).where(UserPreference.user_id == user_id)
        )
        pref = pref_res.scalar_one_or_none()

        skills_res = await self.db.execute(
            select(Skill.name)
            .join(UserSkill, UserSkill.skill_id == Skill.id)
            .where(UserSkill.user_id == user_id)
        )
        user_skills = list(skills_res.scalars().all())

        # Include skills from latest verified/parsed resume if user_skills is empty
        resume_res = await self.db.execute(
            select(Resume)
            .where(Resume.user_id == user_id)
            .order_by(Resume.updated_at.desc())
            .limit(1)
        )
        latest_resume = resume_res.scalar_one_or_none()
        if not user_skills and latest_resume and latest_resume.extracted_data:
            user_skills = list(latest_resume.extracted_data.get("technical_skills", []))

        user_skills_lower = {s.lower() for s in user_skills}
        exp_level = pref.experience_level if pref else "student"
        user_max_years = EXP_LEVEL_MAX_YEARS.get(exp_level, 1.0)
        pref_roles = [r.lower() for r in (pref.preferred_roles if pref else [])]
        pref_locs = [loc.lower() for loc in (pref.preferred_locations if pref else [])]
        pref_modes = {m.lower() for m in (pref.work_modes if pref else [])}
        career_goals = pref.career_goals if pref else ""

        # Feedback signals for transparent adjustment
        fb_res = await self.db.execute(
            select(RecommendationFeedback).where(RecommendationFeedback.user_id == user_id)
        )
        feedbacks = list(fb_res.scalars().all())
        disliked_job_ids = {f.job_id for f in feedbacks if f.signal == "not_interested"}
        liked_job_ids = {f.job_id for f in feedbacks if f.signal in {"interested", "saved", "applied"}}

        # Build user profile semantic text
        profile_text = " ".join(
            [
                f"Experience level: {exp_level}.",
                f"Roles: {', '.join(pref_roles)}." if pref_roles else "",
                f"Skills: {', '.join(user_skills)}." if user_skills else "",
                f"Locations: {', '.join(pref_locs)}." if pref_locs else "",
                f"Work modes: {', '.join(pref_modes)}." if pref_modes else "",
                career_goals,
            ]
        ).strip() or "Software and AI engineering internship and entry-level roles"

        degraded = False
        user_vec_np: np.ndarray | None = None
        try:
            u_vec, _ = await self.ai_client.embed_text(profile_text)
            arr = np.asarray(u_vec, dtype=np.float32)
            norm = float(np.linalg.norm(arr))
            if norm > 1e-8:
                user_vec_np = arr / norm
        except ProviderUnavailableError:
            degraded = True

        jobs_res = await self.db.execute(
            select(Job)
            .options(
                selectinload(Job.company),
                selectinload(Job.job_skills).selectinload(JobSkill.skill),
                selectinload(Job.embedding_record),
            )
            .where(Job.is_active.is_(True))
        )
        jobs = list(jobs_res.scalars().all())

        now = datetime.now(UTC)
        scored: list[RecommendationItem] = []

        for job in jobs:
            if job.id in disliked_job_ids:
                continue

            concerns: list[str] = []
            # Strict eligibility constraints before ranking
            if job.min_experience_years > user_max_years:
                concerns.append(
                    f"Requires {job.min_experience_years:g}+ yrs experience (above {exp_level} baseline)."
                )
                if strict_eligibility and job.min_experience_years > user_max_years + 1.0:
                    continue

            if pref and pref.min_expected_salary and job.salary_period == "monthly" and job.max_salary:
                if job.max_salary < pref.min_expected_salary * 0.7:
                    concerns.append("Compensation below expected threshold.")

            # 1. Semantic relevance (0..1)
            sem_score = 0.5
            if user_vec_np is not None and job.embedding_record and job.embedding_record.embedding:
                j_arr = np.asarray(job.embedding_record.embedding, dtype=np.float32)
                j_norm = float(np.linalg.norm(j_arr))
                if j_norm > 1e-8 and j_arr.shape == user_vec_np.shape:
                    sem_score = max(0.0, min(1.0, float(np.dot(user_vec_np, j_arr / j_norm))))

            # 2. Skill compatibility (0..1)
            req_skills = [js.skill.name for js in job.job_skills if js.skill and js.requirement_type == "required"]
            pref_skills = [js.skill.name for js in job.job_skills if js.skill and js.requirement_type == "preferred"]
            all_skills = req_skills + pref_skills
            matched = [s for s in all_skills if s.lower() in user_skills_lower]
            missing = [s for s in req_skills if s.lower() not in user_skills_lower]

            if user_skills_lower and (req_skills or pref_skills):
                denom = len(req_skills) + 0.5 * len(pref_skills)
                hits = sum(1.0 for s in req_skills if s.lower() in user_skills_lower) + sum(
                    0.5 for s in pref_skills if s.lower() in user_skills_lower
                )
                skill_score = min(1.0, hits / max(1.0, denom))
            else:
                skill_score = 0.35

            # 3. Role preference (0..1)
            title_l = job.title.lower()
            if pref_roles:
                role_hits = sum(1 for r in pref_roles if r in title_l or any(w in title_l for w in r.split() if len(w) > 2))
                role_score = min(1.0, 0.35 + (0.65 * role_hits / len(pref_roles))) if role_hits else 0.15
                if exp_level == "student" and job.employment_type == "internship":
                    role_score = min(1.0, role_score + 0.15)
            else:
                role_score = 0.85 if (exp_level == "student" and job.employment_type == "internship") else 0.55

            # 4. Experience compatibility (0..1)
            if job.min_experience_years <= user_max_years:
                exp_score = 1.0
            else:
                gap = job.min_experience_years - user_max_years
                exp_score = max(0.0, 1.0 - (gap / 3.0))

            # 5. Location & work mode (0..1)
            loc_l = job.location.lower()
            loc_match = 1.0 if (not pref_locs or any(pl in loc_l for pl in pref_locs) or job.work_mode == "remote") else 0.25
            mode_match = 1.0 if (not pref_modes or job.work_mode.lower() in pref_modes) else 0.25
            loc_mode_score = 0.5 * (loc_match + mode_match)

            # 6. Freshness (0..1)
            posted = job.posted_at if job.posted_at.tzinfo else job.posted_at.replace(tzinfo=UTC)
            age_days = max(0.0, (now - posted).total_seconds() / 86400.0)
            freshness_score = math.exp(-age_days / 30.0)

            raw_weighted = (
                self.weights["semantic_relevance"] * sem_score
                + self.weights["skill_compatibility"] * skill_score
                + self.weights["role_preference"] * role_score
                + self.weights["experience_compatibility"] * exp_score
                + self.weights["location_and_work_mode"] * loc_mode_score
                + self.weights["freshness"] * freshness_score
            )

            fb_adj = 0.05 if job.id in liked_job_ids else 0.0
            final_score = round(min(100.0, max(0.0, (raw_weighted + fb_adj) * 100.0)), 1)

            reasons: list[str] = []
            if matched:
                reasons.append(f"matches {len(matched)} skill(s): {', '.join(matched[:4])}")
            if role_score >= 0.7:
                reasons.append("aligns with your target role/level")
            if job.work_mode in pref_modes:
                reasons.append(f"matches {job.work_mode} preference")
            if fb_adj > 0:
                reasons.append("boosted by prior positive feedback")
            explanation = "; ".join(reasons).capitalize() if reasons else "General catalog match based on active eligibility."

            scored.append(
                RecommendationItem(
                    job=job_to_summary(job, score=final_score / 100.0, sem_score=sem_score),
                    compatibility_score=final_score,
                    matched_skills=matched,
                    missing_skills=missing,
                    explanation=explanation,
                    eligibility_concerns=concerns,
                    score_breakdown=ScoreBreakdown(
                        semantic_relevance=round(sem_score, 3),
                        skill_compatibility=round(skill_score, 3),
                        role_preference=round(role_score, 3),
                        experience_compatibility=round(exp_score, 3),
                        location_and_work_mode=round(loc_mode_score, 3),
                        freshness=round(freshness_score, 3),
                        feedback_adjustment=fb_adj,
                    ),
                )
            )

        scored.sort(key=lambda r: r.compatibility_score, reverse=True)
        sliced = scored[:limit]
        return RecommendationsResponse(
            items=sliced,
            total=len(scored),
            weights=self.weights,
            degraded_mode=degraded,
        )

    async def record_feedback(
        self, user_id: str, payload: FeedbackRequest
    ) -> FeedbackResponse:
        fb = RecommendationFeedback(
            user_id=user_id,
            job_id=payload.job_id,
            signal=payload.signal,
            context=payload.context,
        )
        self.db.add(fb)
        await self.db.commit()
        await self.db.refresh(fb)
        return FeedbackResponse(
            id=fb.id,
            job_id=fb.job_id,
            signal=fb.signal,
            created_at=fb.created_at,
        )
