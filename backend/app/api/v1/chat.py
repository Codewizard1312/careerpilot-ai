import asyncio
import json

from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.responses import StreamingResponse
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.agents.career_agent import CareerAgentOrchestrator
from app.core.config import get_settings
from app.core.rate_limit import enforce_rate_limit
from app.core.security import AuthenticatedUser, get_current_user
from app.db.session import get_db
from app.models.entities import Conversation
from app.schemas.chat import (
    ChatRequest,
    ChatResponse,
    ConversationDetailResponse,
    ConversationSummaryItem,
    MessageItem,
    ToolCallSummary,
)
from app.schemas.job import JobSummary

router = APIRouter(tags=["AI Career Agent & Memory"])


def _sse_event(event: str, data: dict) -> str:
    return f"event: {event}\ndata: {json.dumps(data, ensure_ascii=False)}\n\n"


@router.post("/chat", response_model=ChatResponse)
async def chat_turn(
    request: Request,
    payload: ChatRequest,
    user: AuthenticatedUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> ChatResponse:
    settings = get_settings()
    enforce_rate_limit(request, settings.chat_rate_limit_per_minute, scope="chat")
    result = await CareerAgentOrchestrator(db).run_turn(
        user_id=user.user_id,
        message=payload.message,
        conversation_id=payload.conversation_id,
    )
    return ChatResponse(
        conversation_id=result["conversation_id"],
        message_id=result["message_id"],
        reply=result["reply"],
        jobs=[JobSummary.model_validate(j) for j in result["jobs"]],
        tool_calls=[ToolCallSummary.model_validate(tc) for tc in result["tool_calls"]],
        active_constraints=result["active_constraints"],
        degraded_mode=result["degraded_mode"],
    )


@router.post("/chat/stream")
async def chat_stream(
    request: Request,
    payload: ChatRequest,
    user: AuthenticatedUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> StreamingResponse:
    settings = get_settings()
    enforce_rate_limit(request, settings.chat_rate_limit_per_minute, scope="chat")

    async def event_generator():
        try:
            yield _sse_event("status", {"stage": "understanding_intent"})
            result = await CareerAgentOrchestrator(db).run_turn(
                user_id=user.user_id,
                message=payload.message,
                conversation_id=payload.conversation_id,
            )
            for tc in result["tool_calls"]:
                yield _sse_event("tool", tc)
            if result["jobs"]:
                yield _sse_event("jobs", {"jobs": result["jobs"]})

            # Stream grounded reply tokens cleanly in small chunks
            reply_text = result["reply"]
            words = reply_text.split(" ")
            chunk_size = 6
            for i in range(0, len(words), chunk_size):
                piece = " ".join(words[i : i + chunk_size])
                if i + chunk_size < len(words):
                    piece += " "
                yield _sse_event("token", {"text": piece})
                await asyncio.sleep(0.01)

            yield _sse_event(
                "done",
                {
                    "conversation_id": result["conversation_id"],
                    "message_id": result["message_id"],
                    "active_constraints": result["active_constraints"],
                    "degraded_mode": result["degraded_mode"],
                },
            )
        except Exception as exc:
            yield _sse_event("error", {"message": str(exc)})

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


@router.get("/conversations", response_model=list[ConversationSummaryItem])
async def list_conversations(
    user: AuthenticatedUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[ConversationSummaryItem]:
    res = await db.execute(
        select(Conversation)
        .where(Conversation.user_id == user.user_id)
        .order_by(Conversation.last_message_at.desc())
    )
    return [
        ConversationSummaryItem(
            id=c.id,
            title=c.title,
            summary=c.summary,
            active_constraints=c.active_constraints or {},
            last_message_at=c.last_message_at,
            created_at=c.created_at,
        )
        for c in res.scalars().all()
    ]


@router.get("/conversations/{conversation_id}", response_model=ConversationDetailResponse)
async def get_conversation(
    conversation_id: str,
    user: AuthenticatedUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> ConversationDetailResponse:
    res = await db.execute(
        select(Conversation)
        .options(selectinload(Conversation.messages), selectinload(Conversation.tool_calls))
        .where(Conversation.id == conversation_id, Conversation.user_id == user.user_id)
    )
    conv = res.scalar_one_or_none()
    if conv is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "CONVERSATION_NOT_FOUND", "message": "Conversation not found"},
        )
    return ConversationDetailResponse(
        id=conv.id,
        title=conv.title,
        summary=conv.summary,
        active_constraints=conv.active_constraints or {},
        last_message_at=conv.last_message_at,
        created_at=conv.created_at,
        messages=[
            MessageItem(
                id=m.id,
                role=m.role,
                content=m.content,
                structured_payload=m.structured_payload or {},
                created_at=m.created_at,
            )
            for m in conv.messages
        ],
        tool_calls=[
            ToolCallSummary(
                tool_name=tc.tool_name,
                arguments=tc.arguments or {},
                status=tc.status,
                latency_ms=tc.latency_ms,
                summary=f"{tc.tool_name} ({tc.status})",
            )
            for tc in conv.tool_calls
        ],
    )


@router.delete("/conversations/{conversation_id}")
async def delete_conversation(
    conversation_id: str,
    user: AuthenticatedUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, str]:
    res = await db.execute(
        select(Conversation).where(
            Conversation.id == conversation_id, Conversation.user_id == user.user_id
        )
    )
    conv = res.scalar_one_or_none()
    if conv is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "CONVERSATION_NOT_FOUND", "message": "Conversation not found"},
        )
    await db.delete(conv)
    await db.commit()
    return {"status": "deleted"}
