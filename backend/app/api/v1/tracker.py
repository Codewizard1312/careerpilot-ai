from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import AuthenticatedUser, get_current_user
from app.db.session import get_db
from app.schemas.tracker import (
    ApplicationCreateRequest,
    ApplicationItem,
    ApplicationsListResponse,
    ApplicationUpdateRequest,
    SavedJobCreateRequest,
    SavedJobItem,
)
from app.services.tracker_service import TrackerService

router = APIRouter(tags=["Saved Jobs & Application Tracker"])


@router.get("/saved-jobs", response_model=list[SavedJobItem])
async def list_saved_jobs(
    user: AuthenticatedUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[SavedJobItem]:
    return await TrackerService(db).list_saved_jobs(user.user_id)


@router.post("/saved-jobs", response_model=SavedJobItem)
async def save_job(
    payload: SavedJobCreateRequest,
    user: AuthenticatedUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> SavedJobItem:
    return await TrackerService(db).save_job(user.user_id, payload)


@router.delete("/saved-jobs/{saved_or_job_id}")
async def delete_saved_job(
    saved_or_job_id: str,
    user: AuthenticatedUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, str]:
    return await TrackerService(db).remove_saved_job(user.user_id, saved_or_job_id)


@router.get("/applications", response_model=ApplicationsListResponse)
async def list_applications(
    status: str | None = None,
    q: str | None = None,
    user: AuthenticatedUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> ApplicationsListResponse:
    return await TrackerService(db).list_applications(
        user.user_id, status_filter=status, query=q
    )


@router.post("/applications", response_model=ApplicationItem)
async def create_application(
    payload: ApplicationCreateRequest,
    user: AuthenticatedUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> ApplicationItem:
    return await TrackerService(db).create_or_update_application(user.user_id, payload)


@router.patch("/applications/{application_id}", response_model=ApplicationItem)
async def patch_application(
    application_id: str,
    payload: ApplicationUpdateRequest,
    user: AuthenticatedUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> ApplicationItem:
    return await TrackerService(db).update_application(user.user_id, application_id, payload)
