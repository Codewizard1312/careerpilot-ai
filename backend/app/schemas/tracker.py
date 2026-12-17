from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

from app.schemas.job import JobSummary

ApplicationStatus = Literal[
    "saved", "applied", "assessment", "interview", "offer", "rejected", "withdrawn"
]


class SavedJobCreateRequest(BaseModel):
    job_id: str
    notes: str = Field(default="", max_length=2000)


class SavedJobItem(BaseModel):
    id: str
    job_id: str
    notes: str
    created_at: datetime
    job: JobSummary


class ApplicationCreateRequest(BaseModel):
    job_id: str
    status: ApplicationStatus = "saved"
    notes: str = Field(default="", max_length=4000)
    applied_at: datetime | None = None
    interview_at: datetime | None = None


class ApplicationUpdateRequest(BaseModel):
    status: ApplicationStatus | None = None
    notes: str | None = Field(default=None, max_length=4000)
    applied_at: datetime | None = None
    interview_at: datetime | None = None
    position_order: int | None = Field(default=None, ge=0)
    status_note: str | None = Field(default=None, max_length=500)


class StatusHistoryItem(BaseModel):
    id: str
    from_status: str | None
    to_status: str
    note: str
    changed_at: datetime


class ApplicationItem(BaseModel):
    id: str
    job_id: str
    status: ApplicationStatus
    notes: str
    applied_at: datetime | None
    interview_at: datetime | None
    position_order: int
    created_at: datetime
    updated_at: datetime
    job: JobSummary
    history: list[StatusHistoryItem] = Field(default_factory=list)


class ApplicationsListResponse(BaseModel):
    items: list[ApplicationItem]
    counts_by_status: dict[str, int]
    total: int
