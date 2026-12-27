from dataclasses import asdict

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from backend.app.agents.graph import run_strategix_agent_query
from backend.app.auth.dependencies import get_current_user
from backend.app.config.settings import settings
from backend.app.core.logger import logger
from backend.app.core.rate_limit import SlidingWindowLimiter
from backend.app.database.session import get_db
from backend.app.llm.claude import get_llm_provider
from backend.app.models.user import User
from backend.app.rag.pipeline import build_knowledge_base, run_rag_query
from backend.app.schemas.ai import (
    DecisionQueryResponse,
    KnowledgeQueryResponse,
    QuestionRequest,
)

questions_per_minute = SlidingWindowLimiter(settings.AI_QUESTIONS_PER_MINUTE, 60)
questions_per_day = SlidingWindowLimiter(settings.AI_QUESTIONS_PER_DAY, 24 * 60 * 60)


def limit_ai_questions(current_user: User = Depends(get_current_user)) -> User:
    """Caps questions per user: each one can be a paid Claude request,
    and the demo login is shared with the public."""
    key = str(current_user.id)
    wait = questions_per_day.retry_after(key) or questions_per_minute.hit(key)
    if wait:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Too many questions. Please wait a moment and try again.",
            headers={"Retry-After": str(wait)},
        )
    questions_per_day.record(key)
    return current_user


router = APIRouter(
    prefix="/ai",
    tags=["AI Assistants"],
)


@router.post(
    "/knowledge/query",
    response_model=KnowledgeQueryResponse,
)
def query_knowledge_base(
    request: QuestionRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(limit_ai_questions),
):
    """Answers from the project documentation and the live business
    records (read-only). With an Anthropic API key, Claude writes the
    answer from the retrieved passages; otherwise the best-matching lines
    are quoted. `no_context` is returned, without calling Claude, when
    nothing indexed is relevant to the question.
    """
    try:
        knowledge_base = build_knowledge_base(db=db)
        result = run_rag_query(request.question, knowledge_base, get_llm_provider())
    except Exception:  # noqa: BLE001
        logger.exception("Knowledge retrieval failed")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Knowledge retrieval is currently unavailable.",
        )

    return {
        "status": result.status,
        "question": request.question,
        "answer": result.answer,
        "citations": [asdict(citation) for citation in result.citations],
        "retrieved_chunk_count": result.retrieved_chunk_count,
        "message": result.message,
        "generator": result.generator,
        "indexed_document_count": len(
            {chunk.doc_id for chunk in knowledge_base.chunks}
        ),
        "indexed_chunk_count": len(knowledge_base.chunks),
    }


@router.post(
    "/decision/query",
    response_model=DecisionQueryResponse,
)
def query_decision_workflow(
    request: QuestionRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(limit_ai_questions),
):
    """Runs the read-only multi-agent workflow (router -> analytics /
    forecast / knowledge specialists -> synthesis) for one question."""
    try:
        result = run_strategix_agent_query(request.question, db, get_llm_provider())
    except Exception:  # noqa: BLE001
        logger.exception("Decision workflow failed")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="The decision workflow is currently unavailable.",
        )

    return {
        "status": result.status,
        "question": request.question,
        "active_specialists": result.active_specialists,
        "steps": result.steps,
        "report": result.report,
        "final_answer": result.final_answer,
        "citations": result.citations,
        "message": result.message,
        "synthesis_provider": result.synthesis_provider,
        "analytics": result.analytics,
        "forecast": result.forecast,
        "knowledge": result.knowledge,
    }
