"""Pydantic DTOs and uniform error envelopes for API v1."""

from __future__ import annotations

from typing import Any, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, field_validator


ComponentStatus = Literal["loading", "ready", "error", "disabled"]
Mode = Literal["base", "finetuned", "source_only"]
TurnState = Literal["pending", "completed", "failed"]
TurnPhase = Literal["preparing", "understanding", "retrieving", "generating", "validating"]
MessageRole = Literal["user", "assistant"]


class StrictModel(BaseModel):
    """Base schema rejecting unknown fields."""

    model_config = ConfigDict(extra="forbid")


class HealthComponents(StrictModel):
    database: ComponentStatus
    retrieval: ComponentStatus
    model: ComponentStatus


class HealthDTO(StrictModel):
    api_version: Literal["v1"] = "v1"
    ready: bool
    components: HealthComponents
    available_modes: list[Mode]
    inference_busy: bool
    snapshot_date: str | None
    message: str


class CreateConversationRequest(StrictModel):
    client_request_id: UUID


class CreateTurnRequest(StrictModel):
    client_request_id: UUID
    content: str
    mode: Mode

    @field_validator("content")
    @classmethod
    def validate_content_code_points(cls, value: str) -> str:
        trimmed = value.strip()
        if not trimmed:
            raise ValueError("Pesan tidak boleh kosong.")
        if len(trimmed) > 1000:
            raise ValueError("Pesan melebihi batas 1.000 Unicode code point.")
        return trimmed


class ConversationSummaryDTO(StrictModel):
    id: str
    title: str
    created_at: str
    updated_at: str


class ConversationListDTO(StrictModel):
    items: list[ConversationSummaryDTO]
    next_cursor: str | None


class TurnDTO(StrictModel):
    id: str
    conversation_id: str
    client_request_id: str
    state: TurnState
    mode: Mode
    user_message_id: str | None
    assistant_message_id: str | None
    answer: dict[str, Any] | None
    error: dict[str, str] | None
    created_at: str
    started_at: str | None
    finished_at: str | None
    progress_phase: TurnPhase | None = None


class MessageDTO(StrictModel):
    id: str
    conversation_id: str
    turn_id: str
    sequence: int
    role: MessageRole
    content: str | None
    answer: dict[str, Any] | None
    created_at: str
    turn_state: TurnState | None = None
    turn_error_code: str | None = None


class ConversationDetailDTO(ConversationSummaryDTO):
    messages: list[MessageDTO]
    active_turn: TurnDTO | None


class ErrorDetail(StrictModel):
    code: str
    message: str
    request_id: str


class ErrorEnvelope(StrictModel):
    error: ErrorDetail
