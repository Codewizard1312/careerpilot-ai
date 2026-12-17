import re

from sqlalchemy import delete, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.entities import (
    Application,
    Conversation,
    Profile,
    Resume,
    SavedJob,
    Skill,
    UserPreference,
    UserSkill,
)


def slugify_skill(name: str) -> str:
    cleaned = re.sub(r"[^a-z0-9]+", "-", name.strip().lower()).strip("-")
    return cleaned or "skill"


class UserRepository:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def get_profile(self, user_id: str) -> Profile | None:
        res = await self.db.execute(select(Profile).where(Profile.id == user_id))
        return res.scalar_one_or_none()

    async def update_profile(
        self, user_id: str, full_name: str | None = None, avatar_url: str | None = None
    ) -> Profile | None:
        profile = await self.get_profile(user_id)
        if profile is None:
            return None
        if full_name is not None:
            profile.full_name = full_name.strip()
        if avatar_url is not None:
            profile.avatar_url = avatar_url.strip() or None
        await self.db.commit()
        await self.db.refresh(profile)
        return profile

    async def get_or_create_preferences(self, user_id: str) -> UserPreference:
        res = await self.db.execute(
            select(UserPreference).where(UserPreference.user_id == user_id)
        )
        pref = res.scalar_one_or_none()
        if pref is None:
            pref = UserPreference(user_id=user_id)
            self.db.add(pref)
            await self.db.commit()
            await self.db.refresh(pref)
        return pref

    async def get_user_skill_names(self, user_id: str) -> list[str]:
        stmt = (
            select(Skill.name)
            .join(UserSkill, UserSkill.skill_id == Skill.id)
            .where(UserSkill.user_id == user_id)
            .order_by(Skill.name.asc())
        )
        res = await self.db.execute(stmt)
        return list(res.scalars().all())

    async def sync_user_skills(
        self, user_id: str, skill_names: list[str], source: str = "manual"
    ) -> list[str]:
        normalized: list[tuple[str, str]] = []
        seen_slugs: set[str] = set()
        for raw in skill_names:
            name = raw.strip()
            if not name:
                continue
            slug = slugify_skill(name)
            if slug not in seen_slugs:
                seen_slugs.add(slug)
                normalized.append((name[:100], slug[:100]))

        # Remove skills for this source not in the new set when manual override
        if source == "manual":
            await self.db.execute(
                delete(UserSkill).where(UserSkill.user_id == user_id, UserSkill.source == "manual")
            )

        existing_user_skills_res = await self.db.execute(
            select(UserSkill.skill_id).where(UserSkill.user_id == user_id)
        )
        existing_skill_ids = set(existing_user_skills_res.scalars().all())

        for name, slug in normalized:
            skill_res = await self.db.execute(
                select(Skill).where(or_(Skill.slug == slug, func.lower(Skill.name) == name.lower()))
            )
            skill = skill_res.scalar_one_or_none()
            if skill is None:
                skill = Skill(name=name, slug=slug, category="technical")
                self.db.add(skill)
                await self.db.flush()
            if skill.id not in existing_skill_ids:
                self.db.add(UserSkill(user_id=user_id, skill_id=skill.id, source=source))
                existing_skill_ids.add(skill.id)

        await self.db.commit()
        return await self.get_user_skill_names(user_id)

    async def export_user_data(self, user_id: str) -> dict:
        profile = await self.get_profile(user_id)
        pref = await self.get_or_create_preferences(user_id)
        skills = await self.get_user_skill_names(user_id)

        resumes_res = await self.db.execute(
            select(Resume).where(Resume.user_id == user_id).order_by(Resume.created_at.desc())
        )
        resumes = [
            {
                "id": r.id,
                "filename": r.filename,
                "file_type": r.file_type,
                "summary": r.summary,
                "extracted_data": r.extracted_data,
                "created_at": r.created_at.isoformat(),
            }
            for r in resumes_res.scalars().all()
        ]

        saved_res = await self.db.execute(
            select(SavedJob).where(SavedJob.user_id == user_id).order_by(SavedJob.created_at.desc())
        )
        saved = [
            {
                "id": s.id,
                "job_id": s.job_id,
                "notes": s.notes,
                "created_at": s.created_at.isoformat(),
            }
            for s in saved_res.scalars().all()
        ]

        apps_res = await self.db.execute(
            select(Application)
            .where(Application.user_id == user_id)
            .order_by(Application.updated_at.desc())
        )
        apps = [
            {
                "id": a.id,
                "job_id": a.job_id,
                "status": a.status,
                "notes": a.notes,
                "applied_at": a.applied_at.isoformat() if a.applied_at else None,
                "interview_at": a.interview_at.isoformat() if a.interview_at else None,
            }
            for a in apps_res.scalars().all()
        ]

        conv_res = await self.db.execute(
            select(Conversation)
            .options(selectinload(Conversation.messages))
            .where(Conversation.user_id == user_id)
            .order_by(Conversation.last_message_at.desc())
        )
        conversations = [
            {
                "id": c.id,
                "title": c.title,
                "summary": c.summary,
                "active_constraints": c.active_constraints,
                "messages": [
                    {"role": m.role, "content": m.content, "created_at": m.created_at.isoformat()}
                    for m in c.messages
                ],
            }
            for c in conv_res.scalars().all()
        ]

        return {
            "profile": {
                "id": profile.id,
                "email": profile.email,
                "full_name": profile.full_name,
                "role": profile.role,
                "created_at": profile.created_at.isoformat(),
            }
            if profile
            else {},
            "preferences": {
                "education": pref.education,
                "graduation_year": pref.graduation_year,
                "experience_level": pref.experience_level,
                "preferred_roles": pref.preferred_roles,
                "preferred_locations": pref.preferred_locations,
                "work_modes": pref.work_modes,
                "min_expected_salary": pref.min_expected_salary,
                "salary_currency": pref.salary_currency,
                "career_goals": pref.career_goals,
                "onboarding_completed": pref.onboarding_completed,
            },
            "skills": skills,
            "resumes": resumes,
            "saved_jobs": saved,
            "applications": apps,
            "conversations": conversations,
        }

    async def delete_account(self, user_id: str) -> bool:
        profile = await self.get_profile(user_id)
        if profile is None:
            return False
        await self.db.delete(profile)
        await self.db.commit()
        return True
