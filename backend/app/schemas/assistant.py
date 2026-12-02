import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict

FocusTopicLiteral = Literal["root_cause", "mitigation", "capacity", "executive_summary"]
AssistantLocaleLiteral = Literal["en", "fa"]


class AssistantAnalyzeRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    server_id: uuid.UUID
    locale: AssistantLocaleLiteral = "en"
    focus: FocusTopicLiteral = "root_cause"


class AssistantAnalysisResponse(BaseModel):
    server_id: uuid.UUID
    anonymized_alias: str
    provider: Literal["gemini", "deterministic_fallback"]
    locale: AssistantLocaleLiteral
    focus: FocusTopicLiteral
    risk_level: Literal["low", "elevated", "high", "critical"]
    summary: str
    probable_causes: list[str]
    safe_recommendations: list[str]
    reason_codes: list[str]
    generated_at: datetime
