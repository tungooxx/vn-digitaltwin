"""Pydantic v2 schemas for buildings."""

from pydantic import BaseModel, Field


class FloorOut(BaseModel):
    id: int
    level: int
    area_sqm: float
    usage: str

    model_config = {"from_attributes": True}


class BuildingBase(BaseModel):
    name: str = ""
    city: str
    district: str
    lat: float
    lng: float
    height: float = 10.0
    floors: int = 3
    building_type: str = "residential"
    footprint_geojson: dict
    ground_elevation: float = 5.0


class BuildingCreate(BuildingBase):
    pass


class BuildingUpdate(BaseModel):
    name: str | None = None
    height: float | None = None
    floors: int | None = None
    building_type: str | None = None
    ground_elevation: float | None = None


class BuildingOut(BuildingBase):
    id: int
    osm_id: str = ""
    usd_path: str = ""
    gltf_path: str = ""
    floor_records: list[FloorOut] = []

    model_config = {"from_attributes": True}


class BuildingListOut(BaseModel):
    buildings: list[BuildingOut]
    total: int


class FloodResult(BaseModel):
    building_id: int
    name: str
    flood_depth: float = Field(description="Flood depth in meters at this building")
    affected: bool


class SimulationRequest(BaseModel):
    water_level: float = Field(ge=0, le=10, description="Water level in meters")
    city: str = "hanoi"
    district: str = "hoan_kiem"


class SimulationResponse(BaseModel):
    water_level: float
    total_buildings: int
    affected_buildings: int
    results: list[FloodResult]
