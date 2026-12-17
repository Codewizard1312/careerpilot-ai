from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


class ExtractedResumeSchema(BaseModel):
    candidate_name: str = ""
    education: list[str] = Field(default_factory=list)
    technical_skills: list[str] = Field(default_factory=list)
    projects: list[str] = Field(default_factory=list)
    work_experience: list[str] = Field(default_factory=list)
    certifications: list[str] = Field(default_factory=list)
    achievements: list[str] = Field(default_factory=list)
    preferred_or_inferred_roles: list[str] = Field(default_factory=list)
    experience_level: Literal["student", "fresher", "junior", "mid", "senior"] = "student"


class ResumeResponse(BaseModel):
    id: str
    user_id: str
    filename: str
    file_type: str
    file_size_bytes: int
    status: str
    summary: str
    extracted_data: ExtractedResumeSchema
    analysis_data: dict
    created_at: datetime
    updated_at: datetime


class ResumeReviewUpdateRequest(BaseModel):
    extracted_data: ExtractedResumeSchema
    sync_skills_to_profile: bool = True


class ResumeAnalyseRequest(BaseModel):
    target_job_id: str | None = None
    target_role: str | None = Field(default=None, max_length=160)


class JobCompatibilityItem(BaseModel):
    job_id: str
    title: str
    company_name: str
    compatibility_score: float
    matched_skills: list[str]
    missing_skills: list[str]
    note: str = "Heuristic skill & semantic compatibility estimate, not an offer probability."


class ResumeAnalysisResponse(BaseModel):
    resume_id: str
    summary: str
    extracted_skills: list[str]
    missing_skills: list[str]
    improvement_suggestions: list[str]
    keyword_recommendations: list[str]
    compatible_jobs: list[JobCompatibilityItem]
    degraded_mode: bool = False
