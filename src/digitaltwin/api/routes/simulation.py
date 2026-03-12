"""Flood and energy simulation routes."""

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from digitaltwin.models.database import get_session
from digitaltwin.models.building import Building
from digitaltwin.schemas.building import SimulationRequest, SimulationResponse, FloodResult

router = APIRouter(tags=["simulation"])


@router.post("/simulate/flood", response_model=SimulationResponse)
async def simulate_flood(
    req: SimulationRequest,
    session: AsyncSession = Depends(get_session),
):
    """Simulate flood impact on buildings at a given water level."""
    q = select(Building).where(
        Building.city == req.city,
        Building.district == req.district,
    )
    result = await session.execute(q)
    buildings = result.scalars().all()

    results = []
    affected_count = 0
    for b in buildings:
        flood_depth = max(0.0, req.water_level - b.ground_elevation)
        affected = flood_depth > 0
        if affected:
            affected_count += 1
        results.append(FloodResult(
            building_id=b.id,
            name=b.name or f"Building #{b.id}",
            flood_depth=round(flood_depth, 2),
            affected=affected,
        ))

    return SimulationResponse(
        water_level=req.water_level,
        total_buildings=len(buildings),
        affected_buildings=affected_count,
        results=results,
    )
