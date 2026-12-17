from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

WorkMode = Literal["remote", "hybrid", "onsite"]
EmploymentType = Literal["internship", "full_time", "part_time", "contract"]
RetrievalMode = Literal["hybrid", "vector", "keyword"]


class JobSummary(BaseModel):
    id: str
    external_id: str
    title: str
    company_name: str
    company_industry: str
    location: str
    work_mode: str
    employment_type: str
    min_experience_years: float
    max_experience_years: float | None
    min_salary: int | None
    max_salary: int | None
    salary_currency: str
    salary_period: str
    required_skills: list[str]
    preferred_skills: list[str]
    application_url: str
    source: str
    is_synthetic: bool
    posted_at: datetime
    expires_at: datetime | None
    is_active: bool
    score: float | None = None
    keyword_score: float | None = None
    semantic_score: float | None = None
    match_explanation: str | None = None


class JobDetail(JobSummary):
    description: str
    company_size: str
    company_hq: str
    last_verified_at: datetime


class JobSearchFilters(BaseModel):
    location: str | None = None
    work_mode: WorkMode | None = None
    employment_type: EmploymentType | None = None
    max_experience_years: float | None = Field(default=None, ge=0.0, le=50.0)
    min_salary: int | None = Field(default=None, ge=0)
    include_unknown_salary: bool = False
    skills: list[str] = Field(default_factory=list)
    active_only: bool = True


class JobSearchRequest(BaseModel):
    query: str = Field(default="", max_length=500)
    filters: JobSearchFilters = Field(default_factory=JobSearchFilters)
    mode: RetrievalMode = "hybrid"
    page: int = Field(default=1, ge=1)
    page_size: int = Field(default=20, ge=1, le=50)


class JobSearchResponse(BaseModel):
    items: list[JobSummary]
    total: int
    page: int
    page_size: int
    mode_used: str
    degraded_mode: bool = False
    notice: str | None = None
    latency_ms: float
