from typing import Literal

from pydantic import BaseModel, field_validator

from backend.app.config.settings import settings


class QuestionRequest(BaseModel):
    question: str

    @field_validator("question")
    @classmethod
    def validate_question(cls, value: str) -> str:
        value = value.strip()

        if not value:
            raise ValueError("Question must not be empty.")

        if len(value) > settings.AI_MAX_QUESTION_LENGTH:
            raise ValueError(
                f"Question must be at most {settings.AI_MAX_QUESTION_LENGTH} characters."
            )

        return value


class CitationResponse(BaseModel):
    source_path: str
    title: str
    chunk_index: int
    score: float
    excerpt: str
    section: str = ""


class KnowledgeQueryResponse(BaseModel):
    status: Literal["answered", "no_context", "empty_knowledge_base"]
    question: str
    answer: str | None
    citations: list[CitationResponse]
    retrieved_chunk_count: int
    message: str
    # How the answer text was produced. "extractive" = verbatim quotes
    # of the retrieved chunks; no language model is involved.
    generator: Literal["extractive", "claude"] = "extractive"
    indexed_document_count: int
    indexed_chunk_count: int


class AgentStepResponse(BaseModel):
    name: str
    label: str
    ran: bool
    status: str
    message: str


class DecisionReportResponse(BaseModel):
    verified_facts: list[str]
    retrieved_evidence: list[str]
    predictions: list[str]
    recommendations: list[str]


class DecisionQueryResponse(BaseModel):
    status: Literal["answered", "insufficient_evidence"]
    question: str
    active_specialists: list[str]
    steps: list[AgentStepResponse]
    report: DecisionReportResponse
    final_answer: str | None
    citations: list[CitationResponse]
    message: str
    synthesis_provider: str
    analytics: dict | None
    forecast: dict | None
    knowledge: dict | None
