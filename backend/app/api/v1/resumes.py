from fastapi import APIRouter, Depends, File, UploadFile
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import AuthenticatedUser, get_current_user
from app.db.session import get_db
from app.schemas.resume import (
    ResumeAnalyseRequest,
    ResumeAnalysisResponse,
    ResumeResponse,
    ResumeReviewUpdateRequest,
)
from app.services.resume_service import ResumeService

router = APIRouter(prefix="/resumes", tags=["Resume Intelligence"])


@router.get("", response_model=list[ResumeResponse])
async def list_resumes(
    user: AuthenticatedUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[ResumeResponse]:
    return await ResumeService(db).list_resumes(user.user_id)


@router.post("/upload", response_model=ResumeResponse)
async def upload_resume(
    file: UploadFile = File(...),
    user: AuthenticatedUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> ResumeResponse:
    content = await file.read()
    return await ResumeService(db).upload_and_parse(
        user.user_id, file.filename or "resume.pdf", content
    )


@router.get("/{resume_id}", response_model=ResumeResponse)
async def get_resume(
    resume_id: str,
    user: AuthenticatedUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> ResumeResponse:
    return await ResumeService(db).get_resume(user.user_id, resume_id)


@router.patch("/{resume_id}", response_model=ResumeResponse)
async def review_resume(
    resume_id: str,
    payload: ResumeReviewUpdateRequest,
    user: AuthenticatedUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> ResumeResponse:
    return await ResumeService(db).update_reviewed_resume(user.user_id, resume_id, payload)


@router.post("/{resume_id}/analyse", response_model=ResumeAnalysisResponse)
async def analyse_resume(
    resume_id: str,
    payload: ResumeAnalyseRequest = ResumeAnalyseRequest(),
    user: AuthenticatedUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> ResumeAnalysisResponse:
    return await ResumeService(db).analyse_resume(user.user_id, resume_id, payload)
