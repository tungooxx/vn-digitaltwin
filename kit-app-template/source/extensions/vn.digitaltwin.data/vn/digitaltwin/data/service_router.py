"""
Service Router - Exposes the twin data as Omniverse service endpoints.

These endpoints are accessible at http://localhost:8011/docs when the
Kit app is running, allowing external tools to query the Omniverse twin.
"""

from pydantic import BaseModel, Field
from typing import List, Optional

from omni.services.core.routers import ServiceAPIRouter

from . import data_service

router = ServiceAPIRouter(tags=["Vietnam Digital Twin Data"])


# ── Models ─────────────────────────────────────────────────────


class ProvinceRequest(BaseModel):
    province_id: str = Field(default="VN-HN", description="Province ID (e.g. VN-HN, VN-HCM)")


class BuildingQuery(BaseModel):
    province_id: str = Field(default="VN-HN")
    building_id: Optional[str] = None


class SimulationRequest(BaseModel):
    province_id: str = Field(default="VN-HN")
    scenario_type: str = Field(default="flood", description="flood, earthquake, typhoon, fire, heatwave")
    intensity: float = Field(default=0.5, ge=0.0, le=1.0)


class StatusResponse(BaseModel):
    connected: bool
    province: str
    building_count: int
    zone_count: int


# ── Endpoints ──────────────────────────────────────────────────


@router.get("/vn_twin/status")
async def get_status() -> StatusResponse:
    """Get current twin data service status."""
    return StatusResponse(
        connected=data_service.is_connected(),
        province=data_service.get_current_province(),
        building_count=len(data_service.get_buildings()),
        zone_count=len(data_service.get_zones()),
    )


@router.post("/vn_twin/set_province")
async def set_province(req: ProvinceRequest):
    """Switch the active province."""
    data_service.set_province(req.province_id)
    return {"status": "ok", "province": req.province_id}


@router.get("/vn_twin/buildings")
async def get_buildings():
    """Get all buildings in the current province."""
    return {"buildings": data_service.get_buildings()}


@router.get("/vn_twin/zones")
async def get_zones():
    """Get all zones in the current province."""
    return {"zones": data_service.get_zones()}


@router.get("/vn_twin/roads")
async def get_roads():
    """Get road network in the current province."""
    return {"roads": data_service.get_roads()}


@router.get("/vn_twin/dashboard")
async def get_dashboard():
    """Get dashboard data (weather, risk, alerts)."""
    return data_service.get_dashboard() or {"error": "No data available"}


@router.get("/vn_twin/risk")
async def get_risk():
    """Get current risk assessment."""
    return data_service.get_risk_data() or {"error": "No data available"}


@router.post("/vn_twin/simulate")
async def run_simulation(req: SimulationRequest):
    """Run a what-if simulation."""
    result = data_service.run_simulation({
        "province_id": req.province_id,
        "scenario_type": req.scenario_type,
        "intensity": req.intensity,
    })
    return result or {"error": "Simulation failed or backend unavailable"}
