from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

ExperienceLevel = Literal["student", "fresher", "junior", "mid", "senior"]


class ProfileResponse(BaseModel):
    id: str
    email: str
    full_name: str
    avatar_url: str | None = None
    role: str
    created_at: datetime
    updated_at: datetime


class ProfileUpdateRequest(BaseModel):
    full_name: str | None = Field(default=None, min_length=1, max_length=160)
    avatar_url: str | None = Field(default=None, max_length=512)


class PreferencesResponse(BaseModel):
    user_id: str
    education: str
    graduation_year: int | None
    experience_level: ExperienceLevel
    preferred_roles: list[str]
    preferred_locations: list[str]
    work_modes: list[str]
    min_expected_salary: int | None
    salary_currency: str
    career_goals: str
    skills: list[str]
    onboarding_completed: bool
    updated_at: datetime


class PreferencesUpdateRequest(BaseModel):
    full_name: str | None = Field(default=None, min_length=1, max_length=160)
    education: str | None = Field(default=None, max_length=200)
    graduation_year: int | None = Field(default=None, ge=1990, le=2040)
    experience_level: ExperienceLevel | None = None
    preferred_roles: list[str] | None = Field(default=None, max_length=20)
    preferred_locations: list[str] | None = Field(default=None, max_length=20)
    work_modes: list[Literal["remote", "hybrid", "onsite"]] | None = None
    min_expected_salary: int | None = Field(default=None, ge=0, le=100_000_000)
    salary_currency: str | None = Field(default=None, min_length=3, max_length=10)
    career_goals: str | None = Field(default=None, max_length=2000)
    skills: list[str] | None = Field(default=None, max_length=80)
    onboarding_completed: bool | None = None


class AccountExportResponse(BaseModel):
    exported_at: str
    profile: dict
    preferences: dict | None
    skills: list[str]
    resumes: list[dict]
    saved_jobs: list[dict]
    applications: list[dict]
    conversations: list[dict]
