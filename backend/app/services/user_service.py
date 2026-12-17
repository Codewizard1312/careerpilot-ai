from datetime import UTC, datetime

from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.repositories.user_repo import UserRepository
from app.schemas.user import (
    AccountExportResponse,
    PreferencesResponse,
    PreferencesUpdateRequest,
    ProfileResponse,
    ProfileUpdateRequest,
)


class UserService:
    def __init__(self, db: AsyncSession) -> None:
        self.repo = UserRepository(db)

    async def get_profile(self, user_id: str) -> ProfileResponse:
        profile = await self.repo.get_profile(user_id)
        if profile is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={"code": "PROFILE_NOT_FOUND", "message": "User profile not found"},
            )
        return ProfileResponse(
            id=profile.id,
            email=profile.email,
            full_name=profile.full_name,
            avatar_url=profile.avatar_url,
            role=profile.role,
            created_at=profile.created_at,
            updated_at=profile.updated_at,
        )

    async def update_profile(self, user_id: str, payload: ProfileUpdateRequest) -> ProfileResponse:
        profile = await self.repo.update_profile(
            user_id, full_name=payload.full_name, avatar_url=payload.avatar_url
        )
        if profile is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={"code": "PROFILE_NOT_FOUND", "message": "User profile not found"},
            )
        return ProfileResponse(
            id=profile.id,
            email=profile.email,
            full_name=profile.full_name,
            avatar_url=profile.avatar_url,
            role=profile.role,
            created_at=profile.created_at,
            updated_at=profile.updated_at,
        )

    async def get_preferences(self, user_id: str) -> PreferencesResponse:
        pref = await self.repo.get_or_create_preferences(user_id)
        skills = await self.repo.get_user_skill_names(user_id)
        return PreferencesResponse(
            user_id=pref.user_id,
            education=pref.education,
            graduation_year=pref.graduation_year,
            experience_level=pref.experience_level,  # type: ignore[arg-type]
            preferred_roles=pref.preferred_roles,
            preferred_locations=pref.preferred_locations,
            work_modes=pref.work_modes,
            min_expected_salary=pref.min_expected_salary,
            salary_currency=pref.salary_currency,
            career_goals=pref.career_goals,
            skills=skills,
            onboarding_completed=pref.onboarding_completed,
            updated_at=pref.updated_at,
        )

    async def update_preferences(
        self, user_id: str, payload: PreferencesUpdateRequest
    ) -> PreferencesResponse:
        if payload.full_name is not None:
            await self.repo.update_profile(user_id, full_name=payload.full_name)

        pref = await self.repo.get_or_create_preferences(user_id)
        fields = [
            "education",
            "graduation_year",
            "experience_level",
            "preferred_roles",
            "preferred_locations",
            "work_modes",
            "min_expected_salary",
            "salary_currency",
            "career_goals",
            "onboarding_completed",
        ]
        for field in fields:
            val = getattr(payload, field)
            if val is not None:
                setattr(pref, field, val)
        await self.repo.db.commit()
        await self.repo.db.refresh(pref)

        if payload.skills is not None:
            skills = await self.repo.sync_user_skills(user_id, payload.skills, source="manual")
        else:
            skills = await self.repo.get_user_skill_names(user_id)

        return PreferencesResponse(
            user_id=pref.user_id,
            education=pref.education,
            graduation_year=pref.graduation_year,
            experience_level=pref.experience_level,  # type: ignore[arg-type]
            preferred_roles=pref.preferred_roles,
            preferred_locations=pref.preferred_locations,
            work_modes=pref.work_modes,
            min_expected_salary=pref.min_expected_salary,
            salary_currency=pref.salary_currency,
            career_goals=pref.career_goals,
            skills=skills,
            onboarding_completed=pref.onboarding_completed,
            updated_at=pref.updated_at,
        )

    async def export_account(self, user_id: str) -> AccountExportResponse:
        data = await self.repo.export_user_data(user_id)
        return AccountExportResponse(
            exported_at=datetime.now(UTC).isoformat(),
            **data,
        )

    async def delete_account(self, user_id: str) -> dict[str, str]:
        deleted = await self.repo.delete_account(user_id)
        if not deleted:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={"code": "PROFILE_NOT_FOUND", "message": "User profile not found"},
            )
        return {"status": "deleted"}
