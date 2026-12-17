import asyncio
import logging
import time
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from typing import Any

from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.entities import AgentToolCall
from app.schemas.job import JobSearchFilters, JobSearchRequest
from app.schemas.resume import ResumeAnalyseRequest
from app.schemas.tracker import ApplicationCreateRequest, SavedJobCreateRequest
from app.schemas.user import PreferencesUpdateRequest
from app.services.recommendation_service import RecommendationService
from app.services.resume_service import ResumeService
from app.services.search_service import SearchService
from app.services.tracker_service import TrackerService
from app.services.user_service import UserService

logger = logging.getLogger("careerpilot.tools")


@dataclass
class ToolContext:
    user_id: str
    db: AsyncSession
    conversation_id: str | None = None


# --- Tool Input & Output Schemas ---

class SearchJobsInput(BaseModel):
    query: str = ""
    location: str | None = None
    work_mode: str | None = None
    employment_type: str | None = None
    max_experience_years: float | None = Field(default=None, ge=0.0, le=50.0)
    min_salary: int | None = Field(default=None, ge=0)
    limit: int = Field(default=6, ge=1, le=20)


class SearchJobsOutput(BaseModel):
    total: int
    jobs: list[dict[str, Any]]
    degraded_mode: bool = False


class JobIdInput(BaseModel):
    job_id: str = Field(min_length=1)


class JobDetailsOutput(BaseModel):
    job: dict[str, Any] | None = None
    found: bool = False


class EmptyInput(BaseModel):
    pass


class ProfileOutput(BaseModel):
    profile: dict[str, Any]
    preferences: dict[str, Any]


class UpdatePreferencesInput(BaseModel):
    preferred_roles: list[str] | None = None
    preferred_locations: list[str] | None = None
    work_modes: list[str] | None = None
    min_expected_salary: int | None = None
    skills: list[str] | None = None


class UpdatePreferencesOutput(BaseModel):
    updated: bool
    preferences: dict[str, Any]


class AnalyseResumeInput(BaseModel):
    resume_id: str | None = None
    target_job_id: str | None = None
    target_role: str | None = None


class AnalyseResumeOutput(BaseModel):
    found: bool
    analysis: dict[str, Any] = Field(default_factory=dict)


class RecommendJobsInput(BaseModel):
    limit: int = Field(default=5, ge=1, le=15)


class RecommendJobsOutput(BaseModel):
    recommendations: list[dict[str, Any]]


class CompareJobsInput(BaseModel):
    job_ids: list[str] = Field(min_length=2, max_length=4)


class CompareJobsOutput(BaseModel):
    jobs: list[dict[str, Any]]
    shared_skills: list[str]
    unique_skills_by_job: dict[str, list[str]]


class SkillGapInput(BaseModel):
    job_id: str = Field(min_length=1)


class SkillGapOutput(BaseModel):
    job_id: str
    job_title: str
    matched_skills: list[str]
    missing_skills: list[str]
    roadmap_steps: list[str]


class SaveJobInput(BaseModel):
    job_id: str = Field(min_length=1)
    notes: str = ""


class SaveJobOutput(BaseModel):
    saved: bool
    job_id: str
    title: str = ""


class SavedJobsOutput(BaseModel):
    items: list[dict[str, Any]]


class TrackApplicationInput(BaseModel):
    job_id: str = Field(min_length=1)
    status: str = "applied"
    notes: str = ""


class TrackApplicationOutput(BaseModel):
    tracked: bool
    application_id: str
    status: str


class ApplicationStatusOutput(BaseModel):
    counts_by_status: dict[str, int]
    applications: list[dict[str, Any]]


# --- Tool Implementations ---

async def _tool_search_jobs(ctx: ToolContext, args: SearchJobsInput) -> SearchJobsOutput:
    wm = args.work_mode if args.work_mode in {"remote", "hybrid", "onsite"} else None
    et = (
        args.employment_type
        if args.employment_type in {"internship", "full_time", "part_time", "contract"}
        else None
    )
    req = JobSearchRequest(
        query=args.query,
        filters=JobSearchFilters(
            location=args.location,
            work_mode=wm,  # type: ignore[arg-type]
            employment_type=et,  # type: ignore[arg-type]
            max_experience_years=args.max_experience_years,
            min_salary=args.min_salary,
            include_unknown_salary=False,
        ),
        mode="hybrid",
        page=1,
        page_size=args.limit,
    )
    res = await SearchService(ctx.db).search_jobs(req, user_id=ctx.user_id, log_search=False)
    return SearchJobsOutput(
        total=res.total,
        jobs=[j.model_dump(mode="json") for j in res.items],
        degraded_mode=res.degraded_mode,
    )


async def _tool_get_job_details(ctx: ToolContext, args: JobIdInput) -> JobDetailsOutput:
    job = await SearchService(ctx.db).get_job(args.job_id)
    if job is None:
        return JobDetailsOutput(found=False)
    return JobDetailsOutput(found=True, job=job.model_dump(mode="json"))


async def _tool_get_user_profile(ctx: ToolContext, _: EmptyInput) -> ProfileOutput:
    svc = UserService(ctx.db)
    prof = await svc.get_profile(ctx.user_id)
    pref = await svc.get_preferences(ctx.user_id)
    return ProfileOutput(
        profile=prof.model_dump(mode="json"),
        preferences=pref.model_dump(mode="json"),
    )


async def _tool_update_user_preferences(
    ctx: ToolContext, args: UpdatePreferencesInput
) -> UpdatePreferencesOutput:
    valid_modes = (
        [m for m in args.work_modes if m in {"remote", "hybrid", "onsite"}]
        if args.work_modes is not None
        else None
    )
    pref = await UserService(ctx.db).update_preferences(
        ctx.user_id,
        PreferencesUpdateRequest(
            preferred_roles=args.preferred_roles,
            preferred_locations=args.preferred_locations,
            work_modes=valid_modes,  # type: ignore[arg-type]
            min_expected_salary=args.min_expected_salary,
            skills=args.skills,
        ),
    )
    return UpdatePreferencesOutput(updated=True, preferences=pref.model_dump(mode="json"))


async def _tool_analyse_resume(ctx: ToolContext, args: AnalyseResumeInput) -> AnalyseResumeOutput:
    svc = ResumeService(ctx.db)
    resume_id = args.resume_id
    if not resume_id:
        resumes = await svc.list_resumes(ctx.user_id)
        if not resumes:
            return AnalyseResumeOutput(found=False)
        resume_id = resumes[0].id
    analysis = await svc.analyse_resume(
        ctx.user_id,
        resume_id,
        ResumeAnalyseRequest(target_job_id=args.target_job_id, target_role=args.target_role),
    )
    return AnalyseResumeOutput(found=True, analysis=analysis.model_dump(mode="json"))


async def _tool_recommend_jobs(ctx: ToolContext, args: RecommendJobsInput) -> RecommendJobsOutput:
    res = await RecommendationService(ctx.db).get_recommendations(ctx.user_id, limit=args.limit)
    return RecommendJobsOutput(
        recommendations=[r.model_dump(mode="json") for r in res.items]
    )


async def _tool_compare_jobs(ctx: ToolContext, args: CompareJobsInput) -> CompareJobsOutput:
    svc = SearchService(ctx.db)
    details = []
    skill_sets: dict[str, set[str]] = {}
    for jid in args.job_ids:
        job = await svc.get_job(jid)
        if job is not None:
            details.append(job.model_dump(mode="json"))
            skill_sets[job.id] = set(job.required_skills + job.preferred_skills)
    if not skill_sets:
        return CompareJobsOutput(jobs=[], shared_skills=[], unique_skills_by_job={})
    shared = sorted(set.intersection(*skill_sets.values())) if len(skill_sets) >= 2 else []
    unique = {
        jid: sorted(skills - set(shared)) for jid, skills in skill_sets.items()
    }
    return CompareJobsOutput(jobs=details, shared_skills=shared, unique_skills_by_job=unique)


async def _tool_analyse_skill_gap(ctx: ToolContext, args: SkillGapInput) -> SkillGapOutput:
    job = await SearchService(ctx.db).get_job(args.job_id)
    if job is None:
        raise ValueError("Target job not found")
    pref = await UserService(ctx.db).get_preferences(ctx.user_id)
    user_skills = {s.lower() for s in pref.skills}
    if not user_skills:
        resumes = await ResumeService(ctx.db).list_resumes(ctx.user_id)
        if resumes:
            user_skills = {s.lower() for s in resumes[0].extracted_data.technical_skills}

    req_and_pref = job.required_skills + [s for s in job.preferred_skills if s not in job.required_skills]
    matched = [s for s in req_and_pref if s.lower() in user_skills]
    missing = [s for s in req_and_pref if s.lower() not in user_skills]
    roadmap = [
        f"Week 1-2: Build core proficiency in {missing[0]} via official docs and a focused mini-module."
        if missing
        else "Week 1: Review system architecture and testing patterns for your matched stack.",
        f"Week 3-4: Combine {', '.join(missing[:3])} in a deployable portfolio feature with automated tests."
        if missing
        else "Week 2: Benchmark latency, edge cases, and write end-to-end integration tests.",
        f"Week 5: Practice role-specific interview problems aligned with {job.title} at {job.company_name}.",
    ]
    return SkillGapOutput(
        job_id=job.id,
        job_title=job.title,
        matched_skills=matched,
        missing_skills=missing,
        roadmap_steps=roadmap,
    )


async def _tool_save_job(ctx: ToolContext, args: SaveJobInput) -> SaveJobOutput:
    saved = await TrackerService(ctx.db).save_job(
        ctx.user_id, SavedJobCreateRequest(job_id=args.job_id, notes=args.notes)
    )
    return SaveJobOutput(saved=True, job_id=saved.job_id, title=saved.job.title)


async def _tool_get_saved_jobs(ctx: ToolContext, _: EmptyInput) -> SavedJobsOutput:
    items = await TrackerService(ctx.db).list_saved_jobs(ctx.user_id)
    return SavedJobsOutput(items=[i.model_dump(mode="json") for i in items])


async def _tool_track_application(
    ctx: ToolContext, args: TrackApplicationInput
) -> TrackApplicationOutput:
    valid_status = (
        args.status
        if args.status in {"saved", "applied", "assessment", "interview", "offer", "rejected", "withdrawn"}
        else "saved"
    )
    app_item = await TrackerService(ctx.db).create_or_update_application(
        ctx.user_id,
        ApplicationCreateRequest(
            job_id=args.job_id,
            status=valid_status,  # type: ignore[arg-type]
            notes=args.notes,
        ),
    )
    return TrackApplicationOutput(
        tracked=True, application_id=app_item.id, status=app_item.status
    )


async def _tool_get_application_status(
    ctx: ToolContext, _: EmptyInput
) -> ApplicationStatusOutput:
    res = await TrackerService(ctx.db).list_applications(ctx.user_id)
    return ApplicationStatusOutput(
        counts_by_status=res.counts_by_status,
        applications=[a.model_dump(mode="json") for a in res.items],
    )


@dataclass
class ToolDefinition:
    name: str
    description: str
    input_schema: type[BaseModel]
    output_schema: type[BaseModel]
    handler: Callable[[ToolContext, Any], Awaitable[BaseModel]]
    timeout_seconds: float = 10.0


TOOL_REGISTRY: dict[str, ToolDefinition] = {
    "search_jobs": ToolDefinition(
        name="search_jobs",
        description="Search active jobs using hybrid semantic + keyword retrieval and hard metadata filters.",
        input_schema=SearchJobsInput,
        output_schema=SearchJobsOutput,
        handler=_tool_search_jobs,
    ),
    "get_job_details": ToolDefinition(
        name="get_job_details",
        description="Retrieve full description, skills, salary, and metadata for a specific job ID.",
        input_schema=JobIdInput,
        output_schema=JobDetailsOutput,
        handler=_tool_get_job_details,
    ),
    "get_user_profile": ToolDefinition(
        name="get_user_profile",
        description="Get the authenticated user's career profile, skills, and preferences.",
        input_schema=EmptyInput,
        output_schema=ProfileOutput,
        handler=_tool_get_user_profile,
    ),
    "update_user_preferences": ToolDefinition(
        name="update_user_preferences",
        description="Update the authenticated user's preferred roles, locations, work modes, salary, or skills.",
        input_schema=UpdatePreferencesInput,
        output_schema=UpdatePreferencesOutput,
        handler=_tool_update_user_preferences,
    ),
    "analyse_resume": ToolDefinition(
        name="analyse_resume",
        description="Analyse the user's latest or specified resume for skill extraction, job compatibility, and gaps.",
        input_schema=AnalyseResumeInput,
        output_schema=AnalyseResumeOutput,
        handler=_tool_analyse_resume,
    ),
    "recommend_jobs": ToolDefinition(
        name="recommend_jobs",
        description="Generate personalised hybrid job recommendations ranked for the authenticated user.",
        input_schema=RecommendJobsInput,
        output_schema=RecommendJobsOutput,
        handler=_tool_recommend_jobs,
    ),
    "compare_jobs": ToolDefinition(
        name="compare_jobs",
        description="Compare 2-4 jobs side by side on skills, compensation, work mode, and experience.",
        input_schema=CompareJobsInput,
        output_schema=CompareJobsOutput,
        handler=_tool_compare_jobs,
    ),
    "analyse_skill_gap": ToolDefinition(
        name="analyse_skill_gap",
        description="Compute matched and missing skills plus a structured learning roadmap for a target job.",
        input_schema=SkillGapInput,
        output_schema=SkillGapOutput,
        handler=_tool_analyse_skill_gap,
    ),
    "save_job": ToolDefinition(
        name="save_job",
        description="Bookmark a job listing to the authenticated user's saved jobs.",
        input_schema=SaveJobInput,
        output_schema=SaveJobOutput,
        handler=_tool_save_job,
    ),
    "get_saved_jobs": ToolDefinition(
        name="get_saved_jobs",
        description="List jobs saved by the authenticated user.",
        input_schema=EmptyInput,
        output_schema=SavedJobsOutput,
        handler=_tool_get_saved_jobs,
    ),
    "track_application": ToolDefinition(
        name="track_application",
        description="Add or update a job application status in the user's application tracker.",
        input_schema=TrackApplicationInput,
        output_schema=TrackApplicationOutput,
        handler=_tool_track_application,
    ),
    "get_application_status": ToolDefinition(
        name="get_application_status",
        description="Retrieve the user's application tracker counts and tracked applications.",
        input_schema=EmptyInput,
        output_schema=ApplicationStatusOutput,
        handler=_tool_get_application_status,
    ),
}


class ToolExecutor:
    def __init__(self, ctx: ToolContext) -> None:
        self.ctx = ctx

    async def execute(self, tool_name: str, raw_args: dict[str, Any]) -> dict[str, Any]:
        if not self.ctx.user_id:
            raise PermissionError("Authorised user context required for tool execution")
        tool = TOOL_REGISTRY.get(tool_name)
        if tool is None:
            return {
                "tool_name": tool_name,
                "status": "error",
                "latency_ms": 0.0,
                "error": f"Unknown tool: {tool_name}",
                "output": None,
            }

        start = time.perf_counter()
        status_str = "success"
        err_msg: str | None = None
        output_dict: dict[str, Any] | None = None

        try:
            validated_in = tool.input_schema.model_validate(raw_args)
            raw_out = await asyncio.wait_for(
                tool.handler(self.ctx, validated_in),
                timeout=tool.timeout_seconds,
            )
            validated_out = tool.output_schema.model_validate(raw_out)
            output_dict = validated_out.model_dump(mode="json")
        except TimeoutError:
            status_str = "timeout"
            err_msg = f"Tool {tool_name} exceeded {tool.timeout_seconds}s timeout"
            logger.warning(err_msg)
        except Exception as exc:
            status_str = "error"
            err_msg = str(exc)
            logger.warning("Tool %s failed: %s", tool_name, exc)

        latency_ms = round((time.perf_counter() - start) * 1000, 2)
        if self.ctx.conversation_id:
            try:
                self.ctx.db.add(
                    AgentToolCall(
                        conversation_id=self.ctx.conversation_id,
                        user_id=self.ctx.user_id,
                        tool_name=tool_name,
                        arguments=raw_args,
                        result_summary={"ok": status_str == "success"},
                        status=status_str,
                        latency_ms=latency_ms,
                        error_message=err_msg,
                    )
                )
                await self.ctx.db.flush()
            except Exception:
                pass

        return {
            "tool_name": tool_name,
            "arguments": raw_args,
            "status": status_str,
            "latency_ms": latency_ms,
            "error": err_msg,
            "output": output_dict,
        }
