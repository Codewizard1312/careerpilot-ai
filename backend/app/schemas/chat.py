from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field

from app.schemas.job import JobSummary


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=4000)
    conversation_id: str | None = None


class ToolCallSummary(BaseModel):
    tool_name: str
    arguments: dict[str, Any]
    status: str
    latency_ms: float
    summary: str = ""


class ChatResponse(BaseModel):
    conversation_id: str
    message_id: str
    reply: str
    jobs: list[JobSummary] = Field(default_factory=list)
    tool_calls: list[ToolCallSummary] = Field(default_factory=list)
    active_constraints: dict[str, Any] = Field(default_factory=dict)
    degraded_mode: bool = False


class MessageItem(BaseModel):
    id: str
    role: str
    content: str
    structured_payload: dict[str, Any] = Field(default_factory=dict)
    created_at: datetime


class ConversationSummaryItem(BaseModel):
    id: str
    title: str
    summary: str
    active_constraints: dict[str, Any]
    last_message_at: datetime
    created_at: datetime


class ConversationDetailResponse(ConversationSummaryItem):
    messages: list[MessageItem]
    tool_calls: list[ToolCallSummary] = Field(default_factory=list)
