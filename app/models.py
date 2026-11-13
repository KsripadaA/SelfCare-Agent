from enum import Enum
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


class CareAction(str, Enum):
    CLARIFICATION = "0A_NO_ESCALATION_INFO_NEEDED"
    SELF_CARE = "0B_NO_ESCALATION_SELF_CARE_MONITOR"
    NONURGENT = "1A_ESCALATION_NONURGENT_CARE"
    URGENT = "1B_ESCALATION_URGENT_CARE"


class ConversationTurn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    role: Literal["user", "assistant"]
    content: str = Field(min_length=1, max_length=4000)


class TriageRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    message: str = Field(min_length=1, max_length=4000)
    conversation: list[ConversationTurn] = Field(default_factory=list, max_length=12)

    @field_validator("message")
    @classmethod
    def reject_blank_message(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Message cannot be blank.")
        return cleaned


class TriageDecision(BaseModel):
    model_config = ConfigDict(extra="forbid")

    action: CareAction
    red_flags: list[str] = Field(default_factory=list)
    explanation: str
    clarifying_question: str | None
    next_step: str
    clinician_summary: str
    safety_notice: str


class HealthResponse(BaseModel):
    status: Literal["ok"] = "ok"
    mode: Literal["llm", "demo"]
