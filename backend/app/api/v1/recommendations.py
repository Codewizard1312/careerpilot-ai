from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import AuthenticatedUser, get_current_user
from app.db.session import get_db
from app.schemas.recommendation import FeedbackRequest, FeedbackResponse, RecommendationsResponse
from app.services.recommendation_service import RecommendationService

router = APIRouter(tags=["Recommendations & Feedback"])


@router.get("/recommendations", response_model=RecommendationsResponse)
async def get_recommendations(
    limit: int = Query(default=20, ge=1, le=50),
    strict_eligibility: bool = True,
    user: AuthenticatedUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> RecommendationsResponse:
    return await RecommendationService(db).get_recommendations(
        user.user_id, limit=limit, strict_eligibility=strict_eligibility
    )


@router.post("/feedback", response_model=FeedbackResponse)
async def post_feedback(
    payload: FeedbackRequest,
    user: AuthenticatedUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> FeedbackResponse:
    return await RecommendationService(db).record_feedback(user.user_id, payload)
