from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import AuthenticatedUser, get_current_user
from app.db.session import get_db
from app.schemas.user import (
    AccountExportResponse,
    PreferencesResponse,
    PreferencesUpdateRequest,
    ProfileResponse,
    ProfileUpdateRequest,
)
from app.services.user_service import UserService

router = APIRouter(tags=["Profile & Preferences"])


@router.get("/profile", response_model=ProfileResponse)
async def get_profile(
    user: AuthenticatedUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> ProfileResponse:
    return await UserService(db).get_profile(user.user_id)


@router.patch("/profile", response_model=ProfileResponse)
async def patch_profile(
    payload: ProfileUpdateRequest,
    user: AuthenticatedUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> ProfileResponse:
    return await UserService(db).update_profile(user.user_id, payload)


@router.get("/preferences", response_model=PreferencesResponse)
async def get_preferences(
    user: AuthenticatedUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> PreferencesResponse:
    return await UserService(db).get_preferences(user.user_id)


@router.patch("/preferences", response_model=PreferencesResponse)
async def patch_preferences(
    payload: PreferencesUpdateRequest,
    user: AuthenticatedUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> PreferencesResponse:
    return await UserService(db).update_preferences(user.user_id, payload)


@router.get("/account/export", response_model=AccountExportResponse)
async def export_account(
    user: AuthenticatedUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> AccountExportResponse:
    return await UserService(db).export_account(user.user_id)


@router.delete("/account")
async def delete_account(
    user: AuthenticatedUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, str]:
    return await UserService(db).delete_account(user.user_id)
