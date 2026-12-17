from datetime import UTC, datetime

from fastapi import HTTPException, status
from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.entities import (
    Application,
    ApplicationStatusHistory,
    Job,
    JobSkill,
    SavedJob,
)
from app.schemas.tracker import (
    ApplicationCreateRequest,
    ApplicationItem,
    ApplicationsListResponse,
    ApplicationUpdateRequest,
    SavedJobCreateRequest,
    SavedJobItem,
    StatusHistoryItem,
)
from app.services.search_service import job_to_summary

ALL_STATUSES = ("saved", "applied", "assessment", "interview", "offer", "rejected", "withdrawn")


class TrackerService:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def _ensure_job_exists(self, job_id: str) -> Job:
        res = await self.db.execute(
            select(Job)
            .options(
                selectinload(Job.company),
                selectinload(Job.job_skills).selectinload(JobSkill.skill),
            )
            .where(Job.id == job_id)
        )
        job = res.scalar_one_or_none()
        if job is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={"code": "JOB_NOT_FOUND", "message": "Job listing not found"},
            )
        return job

    async def list_saved_jobs(self, user_id: str) -> list[SavedJobItem]:
        stmt = (
            select(SavedJob)
            .options(
                selectinload(SavedJob.job).selectinload(Job.company),
                selectinload(SavedJob.job).selectinload(Job.job_skills).selectinload(JobSkill.skill),
            )
            .where(SavedJob.user_id == user_id)
            .order_by(SavedJob.created_at.desc())
        )
        res = await self.db.execute(stmt)
        items: list[SavedJobItem] = []
        for s in res.scalars().all():
            if s.job:
                items.append(
                    SavedJobItem(
                        id=s.id,
                        job_id=s.job_id,
                        notes=s.notes,
                        created_at=s.created_at,
                        job=job_to_summary(s.job),
                    )
                )
        return items

    async def save_job(self, user_id: str, payload: SavedJobCreateRequest) -> SavedJobItem:
        job = await self._ensure_job_exists(payload.job_id)
        existing_res = await self.db.execute(
            select(SavedJob).where(SavedJob.user_id == user_id, SavedJob.job_id == payload.job_id)
        )
        saved = existing_res.scalar_one_or_none()
        if saved is None:
            saved = SavedJob(user_id=user_id, job_id=payload.job_id, notes=payload.notes)
            self.db.add(saved)
        elif payload.notes:
            saved.notes = payload.notes
        await self.db.commit()
        await self.db.refresh(saved)
        return SavedJobItem(
            id=saved.id,
            job_id=saved.job_id,
            notes=saved.notes,
            created_at=saved.created_at,
            job=job_to_summary(job),
        )

    async def remove_saved_job(self, user_id: str, item_or_job_id: str) -> dict[str, str]:
        res = await self.db.execute(
            select(SavedJob).where(
                SavedJob.user_id == user_id,
                or_(SavedJob.id == item_or_job_id, SavedJob.job_id == item_or_job_id),
            )
        )
        saved = res.scalar_one_or_none()
        if saved is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={"code": "SAVED_JOB_NOT_FOUND", "message": "Saved job not found"},
            )
        await self.db.delete(saved)
        await self.db.commit()
        return {"status": "deleted"}

    async def list_applications(
        self, user_id: str, status_filter: str | None = None, query: str | None = None
    ) -> ApplicationsListResponse:
        stmt = (
            select(Application)
            .options(
                selectinload(Application.job).selectinload(Job.company),
                selectinload(Application.job)
                .selectinload(Job.job_skills)
                .selectinload(JobSkill.skill),
                selectinload(Application.history),
            )
            .where(Application.user_id == user_id)
            .order_by(Application.position_order.asc(), Application.updated_at.desc())
        )
        res = await self.db.execute(stmt)
        apps = list(res.scalars().all())
        counts = {s: 0 for s in ALL_STATUSES}
        for app in apps:
            counts[app.status] = counts.get(app.status, 0) + 1

        if status_filter and status_filter in ALL_STATUSES:
            apps = [a for a in apps if a.status == status_filter]
        if query:
            q = query.strip().lower()
            apps = [
                a
                for a in apps
                if a.job
                and (
                    q in a.job.title.lower()
                    or (a.job.company and q in a.job.company.name.lower())
                    or q in a.notes.lower()
                )
            ]

        items = [self._to_app_item(a) for a in apps if a.job is not None]
        return ApplicationsListResponse(items=items, counts_by_status=counts, total=len(items))

    async def create_or_update_application(
        self, user_id: str, payload: ApplicationCreateRequest
    ) -> ApplicationItem:
        await self._ensure_job_exists(payload.job_id)
        existing_res = await self.db.execute(
            select(Application)
            .options(selectinload(Application.history))
            .where(Application.user_id == user_id, Application.job_id == payload.job_id)
        )
        app = existing_res.scalar_one_or_none()
        now = datetime.now(UTC)

        if app is None:
            applied_at = payload.applied_at or (now if payload.status == "applied" else None)
            app = Application(
                user_id=user_id,
                job_id=payload.job_id,
                status=payload.status,
                notes=payload.notes,
                applied_at=applied_at,
                interview_at=payload.interview_at,
            )
            self.db.add(app)
            await self.db.flush()
            self.db.add(
                ApplicationStatusHistory(
                    application_id=app.id,
                    user_id=user_id,
                    from_status=None,
                    to_status=payload.status,
                    note="Application added to tracker",
                )
            )
        else:
            prev_status = app.status
            app.status = payload.status
            if payload.notes:
                app.notes = payload.notes
            if payload.applied_at is not None:
                app.applied_at = payload.applied_at
            elif payload.status == "applied" and app.applied_at is None:
                app.applied_at = now
            if payload.interview_at is not None:
                app.interview_at = payload.interview_at
            if prev_status != payload.status:
                self.db.add(
                    ApplicationStatusHistory(
                        application_id=app.id,
                        user_id=user_id,
                        from_status=prev_status,
                        to_status=payload.status,
                        note="Status updated",
                    )
                )

        await self.db.commit()
        return await self._get_app_item(user_id, app.id)

    async def update_application(
        self, user_id: str, app_id: str, payload: ApplicationUpdateRequest
    ) -> ApplicationItem:
        res = await self.db.execute(
            select(Application).where(Application.id == app_id, Application.user_id == user_id)
        )
        app = res.scalar_one_or_none()
        if app is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={"code": "APPLICATION_NOT_FOUND", "message": "Application not found"},
            )
        now = datetime.now(UTC)
        if payload.status is not None and payload.status != app.status:
            prev = app.status
            app.status = payload.status
            if payload.status == "applied" and app.applied_at is None and payload.applied_at is None:
                app.applied_at = now
            self.db.add(
                ApplicationStatusHistory(
                    application_id=app.id,
                    user_id=user_id,
                    from_status=prev,
                    to_status=payload.status,
                    note=payload.status_note or f"Moved from {prev} to {payload.status}",
                )
            )
        if payload.notes is not None:
            app.notes = payload.notes
        if payload.applied_at is not None:
            app.applied_at = payload.applied_at
        if payload.interview_at is not None:
            app.interview_at = payload.interview_at
        if payload.position_order is not None:
            app.position_order = payload.position_order

        await self.db.commit()
        return await self._get_app_item(user_id, app.id)

    async def _get_app_item(self, user_id: str, app_id: str) -> ApplicationItem:
        res = await self.db.execute(
            select(Application)
            .options(
                selectinload(Application.job).selectinload(Job.company),
                selectinload(Application.job)
                .selectinload(Job.job_skills)
                .selectinload(JobSkill.skill),
                selectinload(Application.history),
            )
            .where(Application.id == app_id, Application.user_id == user_id)
        )
        app = res.scalar_one()
        return self._to_app_item(app)

    def _to_app_item(self, app: Application) -> ApplicationItem:
        return ApplicationItem(
            id=app.id,
            job_id=app.job_id,
            status=app.status,  # type: ignore[arg-type]
            notes=app.notes,
            applied_at=app.applied_at,
            interview_at=app.interview_at,
            position_order=app.position_order,
            created_at=app.created_at,
            updated_at=app.updated_at,
            job=job_to_summary(app.job),
            history=[
                StatusHistoryItem(
                    id=h.id,
                    from_status=h.from_status,
                    to_status=h.to_status,
                    note=h.note,
                    changed_at=h.changed_at,
                )
                for h in app.history
            ],
        )
