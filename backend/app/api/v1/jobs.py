from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import AuthenticatedUser, get_optional_user
from app.db.session import get_db
from app.schemas.job import JobDetail, JobSearchFilters, JobSearchRequest, JobSearchResponse
from app.services.search_service import SearchService

router = APIRouter(prefix="/jobs", tags=["Jobs & Search"])


@router.get("", response_model=JobSearchResponse)
async def list_jobs(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=50),
    location: str | None = None,
    work_mode: str | None = None,
    employment_type: str | None = None,
    max_experience_years: float | None = Query(default=None, ge=0.0, le=50.0),
    min_salary: int | None = Query(default=None, ge=0),
    include_unknown_salary: bool = False,
    db: AsyncSession = Depends(get_db),
) -> JobSearchResponse:
    flt = JobSearchFilters(
        location=location,
        work_mode=work_mode if work_mode in {"remote", "hybrid", "onsite"} else None,  # type: ignore[arg-type]
        employment_type=employment_type
        if employment_type in {"internship", "full_time", "part_time", "contract"}
        else None,  # type: ignore[arg-type]
        max_experience_years=max_experience_years,
        min_salary=min_salary,
        include_unknown_salary=include_unknown_salary,
    )
    return await SearchService(db).list_jobs(page=page, page_size=page_size, filters=flt)


@router.post("/search", response_model=JobSearchResponse)
async def search_jobs(
    payload: JobSearchRequest,
    user: AuthenticatedUser | None = Depends(get_optional_user),
    db: AsyncSession = Depends(get_db),
) -> JobSearchResponse:
    return await SearchService(db).search_jobs(
        payload, user_id=user.user_id if user else None
    )


@router.get("/{job_id}", response_model=JobDetail)
async def get_job_detail(
    job_id: str,
    db: AsyncSession = Depends(get_db),
) -> JobDetail:
    job = await SearchService(db).get_job(job_id)
    if job is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "JOB_NOT_FOUND", "message": "Job listing not found"},
        )
    return job
