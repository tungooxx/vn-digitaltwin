"""AI assistant routes."""

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from digitaltwin.models.database import get_session
from digitaltwin.models.building import Building
from digitaltwin.services.ai_service import get_ai_response

router = APIRouter(tags=["ai"])


class AIQuery(BaseModel):
    question: str
    city: str = "hanoi"


class AIResponse(BaseModel):
    answer: str
    source: str = "ai"  # "ai" or "fallback"


@router.post("/ai/query", response_model=AIResponse)
async def ai_query(
    req: AIQuery,
    session: AsyncSession = Depends(get_session),
):
    """Ask a natural language question about buildings."""
    # Gather context: building stats for the city
    count = (await session.execute(
        select(func.count()).where(Building.city == req.city)
    )).scalar() or 0
    avg_height = (await session.execute(
        select(func.avg(Building.height)).where(Building.city == req.city)
    )).scalar() or 0
    max_height = (await session.execute(
        select(func.max(Building.height)).where(Building.city == req.city)
    )).scalar() or 0

    context = (
        f"City: {req.city}. Total buildings: {count}. "
        f"Average height: {avg_height:.1f}m. Tallest: {max_height:.1f}m."
    )

    answer, source = await get_ai_response(req.question, context)
    return AIResponse(answer=answer, source=source)
