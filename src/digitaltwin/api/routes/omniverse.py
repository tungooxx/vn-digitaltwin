"""Omniverse connector routes."""

from fastapi import APIRouter
from pydantic import BaseModel

from digitaltwin.settings import settings
from digitaltwin.services.omniverse_connector import (
    get_omniverse_status, push_scene_to_nucleus,
)

router = APIRouter(tags=["omniverse"])


class OmniverseStatus(BaseModel):
    enabled: bool
    connected: bool
    nucleus_url: str
    message: str


class PushResult(BaseModel):
    success: bool
    message: str
    nucleus_path: str = ""


@router.get("/omniverse/status", response_model=OmniverseStatus)
async def omniverse_status():
    """Check Omniverse connection status."""
    status = await get_omniverse_status()
    return status


@router.post("/omniverse/push/{city}/{district}", response_model=PushResult)
async def push_to_omniverse(city: str, district: str):
    """Push a city/district USD scene to Omniverse Nucleus."""
    if not settings.omniverse_enabled:
        return PushResult(
            success=False,
            message="Omniverse is not enabled. Set OMNIVERSE_ENABLED=true in .env",
        )

    result = await push_scene_to_nucleus(city, district)
    return result
