"""Building CRUD API routes."""

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from digitaltwin.models.database import get_session
from digitaltwin.models.building import Building, Floor
from digitaltwin.schemas.building import (
    BuildingCreate, BuildingUpdate, BuildingOut, BuildingListOut,
)

router = APIRouter(tags=["buildings"])


@router.get("/buildings/", response_model=BuildingListOut)
async def list_buildings(
    city: str | None = Query(None),
    district: str | None = Query(None),
    building_type: str | None = Query(None),
    min_height: float | None = Query(None),
    limit: int = Query(200, le=2000),
    offset: int = Query(0, ge=0),
    session: AsyncSession = Depends(get_session),
):
    q = select(Building).options(selectinload(Building.floor_records))
    if city:
        q = q.where(Building.city == city)
    if district:
        q = q.where(Building.district == district)
    if building_type:
        q = q.where(Building.building_type == building_type)
    if min_height is not None:
        q = q.where(Building.height >= min_height)

    # Count
    count_q = select(func.count()).select_from(q.subquery())
    total = (await session.execute(count_q)).scalar() or 0

    # Fetch page
    q = q.offset(offset).limit(limit)
    result = await session.execute(q)
    buildings = result.scalars().all()

    return BuildingListOut(buildings=buildings, total=total)


@router.get("/buildings/{building_id}", response_model=BuildingOut)
async def get_building(
    building_id: int,
    session: AsyncSession = Depends(get_session),
):
    q = select(Building).where(Building.id == building_id).options(
        selectinload(Building.floor_records)
    )
    result = await session.execute(q)
    building = result.scalar_one_or_none()
    if not building:
        raise HTTPException(404, "Building not found")
    return building


@router.post("/buildings/", response_model=BuildingOut, status_code=201)
async def create_building(
    data: BuildingCreate,
    session: AsyncSession = Depends(get_session),
):
    building = Building(**data.model_dump())
    session.add(building)
    await session.commit()
    await session.refresh(building)
    return building


@router.put("/buildings/{building_id}", response_model=BuildingOut)
async def update_building(
    building_id: int,
    data: BuildingUpdate,
    session: AsyncSession = Depends(get_session),
):
    q = select(Building).where(Building.id == building_id).options(
        selectinload(Building.floor_records)
    )
    result = await session.execute(q)
    building = result.scalar_one_or_none()
    if not building:
        raise HTTPException(404, "Building not found")

    for key, val in data.model_dump(exclude_unset=True).items():
        setattr(building, key, val)

    await session.commit()
    await session.refresh(building)
    return building


@router.delete("/buildings/{building_id}", status_code=204)
async def delete_building(
    building_id: int,
    session: AsyncSession = Depends(get_session),
):
    q = select(Building).where(Building.id == building_id)
    result = await session.execute(q)
    building = result.scalar_one_or_none()
    if not building:
        raise HTTPException(404, "Building not found")
    await session.delete(building)
    await session.commit()
