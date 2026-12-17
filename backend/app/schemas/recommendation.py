from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

from app.schemas.job import JobSummary


class ScoreBreakdown(BaseModel):
    semantic_relevance: float
    skill_compatibility: float
    role_preference: float
    experience_compatibility: float
    location_and_work_mode: float
    freshness: float
    feedback_adjustment: float = 0.0


class RecommendationItem(BaseModel):
    job: JobSummary
    compatibility_score: float = Field(ge=0.0, le=100.0)
    matched_skills: list[str]
    missing_skills: list[str]
    explanation: str
    eligibility_concerns: list[str]
    score_breakdown: ScoreBreakdown
    disclaimer: str = "Heuristic compatibility estimate based on profile preferences and skill overlap; not a probability of receiving an offer."


class RecommendationsResponse(BaseModel):
    items: list[RecommendationItem]
    total: int
    weights: dict[str, float]
    degraded_mode: bool = False


class FeedbackRequest(BaseModel):
    job_id: str
    signal: Literal["interested", "not_interested", "saved", "applied"]
    context: dict = Field(default_factory=dict)


class FeedbackResponse(BaseModel):
    id: str
    job_id: str
    signal: str
    created_at: datetime
