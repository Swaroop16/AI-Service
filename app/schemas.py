from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field


class CompanyProfileResponse(BaseModel):
    company_id: str
    company_name: str
    questionnaire_answers: dict[str, Any]
    source_headers: list[str]
    source_filename: str | None
    updated_at: datetime


class EvidenceItem(BaseModel):
    document: str
    excerpt: str


class AnswerSuggestion(BaseModel):
    question_id: int
    selected_option_index: int | None = Field(ge=0, le=4)
    option_label: str | None
    score: int | None = Field(ge=1, le=5)
    confidence: float = Field(ge=0, le=1)
    rationale: str
    evidence: list[EvidenceItem] = Field(default_factory=list)


class SuggestionResponse(BaseModel):
    company_id: str
    suggestions: list[AnswerSuggestion]
    needs_user_review: bool = True

