"""
Scene Builder - Constructs USD scenes from Vietnam building/zone data.

Builds a hierarchical USD stage:
    /World
        /Terrain
        /Buildings
            /Building_001
            /Building_002
            ...
        /Roads
            /Road_001
            ...
        /Zones
            /Zone_Residential
            /Zone_Commercial
            ...
        /Infrastructure
            /Sensors
            /Utilities
        /Environment
            /Lighting
            /Sky
"""

import math
from typing import Dict, List, Optional, Tuple

import carb
import omni.usd
import omni.kit.commands

from .geo_converter import (
    latlon_to_meters,
    polygon_to_usd_points,
    compute_centroid,
    compute_bounding_box,
    set_origin_for_province,
    PROVINCE_ORIGINS,
)

# Default height per floor in meters
DEFAULT_FLOOR_HEIGHT = 3.2

# Material colors by building type (RGBA as 0-1 tuples)
BUILDING_MATERIALS = {
    "residential": (0.7, 0.85, 0.95, 1.0),    # Light blue
    "commercial": (0.3, 0.5, 0.8, 1.0),        # Blue
    "industrial": (0.6, 0.55, 0.5, 1.0),       # Brown-grey
    "mixed": (0.5, 0.7, 0.6, 1.0),             # Teal
    "government": (0.7, 0.6, 0.8, 1.0),        # Purple
    "healthcare": (0.9, 0.3, 0.3, 1.0),        # Red
    "education": (0.9, 0.8, 0.3, 1.0),         # Yellow
    "cultural": (0.9, 0.6, 0.2, 1.0),          # Orange
    "default": (0.6, 0.6, 0.65, 1.0),          # Grey
}

# Risk-based color overlay
RISK_COLORS = {
    "low": (0.2, 0.8, 0.4, 0.3),
    "medium": (1.0, 0.8, 0.0, 0.4),
    "high": (1.0, 0.4, 0.0, 0.5),
    "critical": (1.0, 0.1, 0.1, 0.6),
}


def load_province_scene(province_id: str):
    """
    Load or create a USD scene for the given Vietnam province.

    This sets the coordinate origin, creates the scene hierarchy,
    and populates it with building data from the data service.
    """
    carb.log_info(f"[scene_builder] Loading scene for province: {province_id}")

    # Set coordinate origin
    if province_id in PROVINCE_ORIGINS:
        set_origin_for_province(province_id)

    # Get or create a new stage
    stage = omni.usd.get_context().get_stage()
    if stage is None:
        omni.usd.get_context().new_stage()
        stage = omni.usd.get_context().get_stage()

    if stage is None:
        carb.log_error("[scene_builder] Failed to get/create USD stage")
        return

    # Create scene hierarchy
    _ensure_hierarchy(stage)

    # Set up environment
    _setup_environment(stage, province_id)

    # Try to populate from data service, fall back to demo scene
    has_data = False
    try:
        from vn.digitaltwin.data import data_service
        buildings = data_service.get_buildings()
        zones = data_service.get_zones()
        roads = data_service.get_roads()

        if buildings:
            populate_buildings(stage, buildings)
            has_data = True
        if zones:
            populate_zones(stage, zones)
        if roads:
            populate_roads(stage, roads)

        if has_data:
            carb.log_info(
                f"[scene_builder] Scene loaded: {len(buildings)} buildings, "
                f"{len(zones)} zones, {len(roads)} roads"
            )
    except ImportError:
        carb.log_info("[scene_builder] Data service not available")

    if not has_data:
        carb.log_info(
            f"[scene_builder] No live data for {province_id}, creating demo scene"
        )
        _create_demo_scene(stage, province_id)


def _ensure_hierarchy(stage):
    """Create the standard scene hierarchy if it doesn't exist."""
    from pxr import UsdGeom, Sdf

    paths = [
        "/World",
        "/World/Terrain",
        "/World/Buildings",
        "/World/Roads",
        "/World/Zones",
        "/World/Infrastructure",
        "/World/Infrastructure/Sensors",
        "/World/Infrastructure/Utilities",
        "/World/Environment",
        "/World/Environment/Lighting",
    ]

    for path in paths:
        prim = stage.GetPrimAtPath(Sdf.Path(path))
        if not prim.IsValid():
            UsdGeom.Xform.Define(stage, Sdf.Path(path))


def _setup_environment(stage, province_id: str):
    """Set up lighting and sky for the province."""
    from pxr import UsdGeom, UsdLux, Gf, Sdf

    # Add a dome light for ambient illumination
    dome_path = Sdf.Path("/World/Environment/Lighting/DomeLight")
    if not stage.GetPrimAtPath(dome_path).IsValid():
        dome = UsdLux.DomeLight.Define(stage, dome_path)
        dome.GetIntensityAttr().Set(1000.0)
        dome.GetColorAttr().Set(Gf.Vec3f(0.9, 0.95, 1.0))

    # Add a distant light (sun)
    sun_path = Sdf.Path("/World/Environment/Lighting/Sun")
    if not stage.GetPrimAtPath(sun_path).IsValid():
        sun = UsdLux.DistantLight.Define(stage, sun_path)
        sun.GetIntensityAttr().Set(3000.0)
        sun.GetAngleAttr().Set(0.53)
        sun.GetColorAttr().Set(Gf.Vec3f(1.0, 0.95, 0.85))

        # Position sun for Vietnam latitude (~10-22N)
        xform = UsdGeom.Xformable(sun.GetPrim())
        xform.AddRotateXYZOp().Set(Gf.Vec3f(-45.0, 30.0, 0.0))


def populate_buildings(stage, buildings: List[dict]):
    """
    Create USD prims for each building from GeoJSON feature data.

    Each building becomes a Cube or extruded mesh under /World/Buildings/.
    """
    from pxr import UsdGeom, Gf, Sdf, Vt

    buildings_root = Sdf.Path("/World/Buildings")

    for idx, feature in enumerate(buildings):
        props = feature.get("properties", {})
        geometry = feature.get("geometry", {})

        name = props.get("name", f"Building_{idx:04d}")
        safe_name = _sanitize_prim_name(name)
        building_path = buildings_root.AppendChild(safe_name)

        # Skip if already exists
        if stage.GetPrimAtPath(building_path).IsValid():
            continue

        # Get building properties
        floors = props.get("floors", 5)
        building_type = props.get("type", "default").lower()
        height = floors * DEFAULT_FLOOR_HEIGHT

        # Get position from geometry
        if geometry.get("type") == "Point":
            coords = geometry.get("coordinates", [0, 0])
            x, z = latlon_to_meters(coords[1], coords[0])
        elif geometry.get("type") == "Polygon":
            ring = geometry.get("coordinates", [[]])[0]
            points = polygon_to_usd_points(ring)
            cx, cz = compute_centroid(points)
            x, z = cx, cz
        else:
            continue

        # Create building as a scaled cube
        cube = UsdGeom.Cube.Define(stage, building_path)

        # Default footprint 20x20m if not specified
        footprint = props.get("footprint_m", 20.0)
        half_fp = footprint / 2.0

        xform = UsdGeom.Xformable(cube.GetPrim())
        xform.AddTranslateOp().Set(Gf.Vec3d(x, height / 2.0, z))
        xform.AddScaleOp().Set(Gf.Vec3d(half_fp, height / 2.0, half_fp))

        # Store metadata as custom attributes
        prim = cube.GetPrim()
        prim.CreateAttribute("vn:building_name", Sdf.ValueTypeNames.String).Set(name)
        prim.CreateAttribute("vn:building_type", Sdf.ValueTypeNames.String).Set(building_type)
        prim.CreateAttribute("vn:floors", Sdf.ValueTypeNames.Int).Set(floors)
        prim.CreateAttribute("vn:height_m", Sdf.ValueTypeNames.Float).Set(height)

        # Apply color based on building type
        color = BUILDING_MATERIALS.get(building_type, BUILDING_MATERIALS["default"])
        cube.GetDisplayColorAttr().Set(
            Vt.Vec3fArray([Gf.Vec3f(color[0], color[1], color[2])])
        )


def populate_zones(stage, zones: List[dict]):
    """Create flat colored rectangles for zone boundaries."""
    from pxr import UsdGeom, Gf, Sdf, Vt

    zones_root = Sdf.Path("/World/Zones")

    for idx, feature in enumerate(zones):
        props = feature.get("properties", {})
        geometry = feature.get("geometry", {})

        name = props.get("name", f"Zone_{idx:04d}")
        safe_name = _sanitize_prim_name(name)
        zone_path = zones_root.AppendChild(safe_name)

        if stage.GetPrimAtPath(zone_path).IsValid():
            continue

        if geometry.get("type") != "Polygon":
            continue

        ring = geometry.get("coordinates", [[]])[0]
        points = polygon_to_usd_points(ring)
        if len(points) < 3:
            continue

        bbox = compute_bounding_box(points)
        cx = (bbox[0] + bbox[2]) / 2.0
        cz = (bbox[1] + bbox[3]) / 2.0
        width = max(bbox[2] - bbox[0], 1.0)
        depth = max(bbox[3] - bbox[1], 1.0)

        # Create a flat cube (plane) for the zone
        cube = UsdGeom.Cube.Define(stage, zone_path)
        xform = UsdGeom.Xformable(cube.GetPrim())
        xform.AddTranslateOp().Set(Gf.Vec3d(cx, 0.1, cz))
        xform.AddScaleOp().Set(Gf.Vec3d(width / 2.0, 0.1, depth / 2.0))

        # Zone color based on risk level
        risk = props.get("risk_level", "low").lower()
        color = RISK_COLORS.get(risk, RISK_COLORS["low"])
        cube.GetDisplayColorAttr().Set(
            Vt.Vec3fArray([Gf.Vec3f(color[0], color[1], color[2])])
        )

        # Store zone metadata
        prim = cube.GetPrim()
        prim.CreateAttribute("vn:zone_name", Sdf.ValueTypeNames.String).Set(name)
        prim.CreateAttribute("vn:risk_level", Sdf.ValueTypeNames.String).Set(risk)


def populate_roads(stage, roads: List[dict]):
    """Create road segments as thin boxes along LineString geometries."""
    from pxr import UsdGeom, Gf, Sdf, Vt

    roads_root = Sdf.Path("/World/Roads")

    for idx, feature in enumerate(roads):
        props = feature.get("properties", {})
        geometry = feature.get("geometry", {})

        name = props.get("name", f"Road_{idx:04d}")
        safe_name = _sanitize_prim_name(name)
        road_path = roads_root.AppendChild(safe_name)

        if stage.GetPrimAtPath(road_path).IsValid():
            continue

        if geometry.get("type") != "LineString":
            continue

        coords = geometry.get("coordinates", [])
        if len(coords) < 2:
            continue

        # Create road segments between consecutive points
        width = props.get("width_m", 8.0)
        is_blocked = props.get("blocked", False)

        for seg_idx in range(len(coords) - 1):
            p1 = latlon_to_meters(coords[seg_idx][1], coords[seg_idx][0])
            p2 = latlon_to_meters(coords[seg_idx + 1][1], coords[seg_idx + 1][0])

            cx = (p1[0] + p2[0]) / 2.0
            cz = (p1[1] + p2[1]) / 2.0

            dx = p2[0] - p1[0]
            dz = p2[1] - p1[1]
            length = math.sqrt(dx * dx + dz * dz)
            if length < 0.1:
                continue

            angle_y = math.degrees(math.atan2(dx, dz))

            seg_name = f"{safe_name}_seg{seg_idx:03d}"
            seg_path = road_path.AppendChild(seg_name)

            cube = UsdGeom.Cube.Define(stage, seg_path)
            xform = UsdGeom.Xformable(cube.GetPrim())
            xform.AddTranslateOp().Set(Gf.Vec3d(cx, 0.05, cz))
            xform.AddRotateYOp().Set(angle_y)
            xform.AddScaleOp().Set(Gf.Vec3d(width / 2.0, 0.05, length / 2.0))

            # Color: grey for normal, red for blocked
            if is_blocked:
                color = Gf.Vec3f(0.8, 0.2, 0.2)
            else:
                color = Gf.Vec3f(0.4, 0.4, 0.45)
            cube.GetDisplayColorAttr().Set(Vt.Vec3fArray([color]))


def _create_demo_scene(stage, province_id: str):
    """Create a demo scene with sample buildings when no backend data is available."""
    from pxr import UsdGeom, Gf, Sdf, Vt

    carb.log_info(f"[scene_builder] Creating demo scene for {province_id}")

    # Demo buildings for each province
    demo_configs = {
        "VN-HN": {
            "name": "Ha Noi",
            "buildings": [
                {"name": "Lotte_Center", "x": 0, "z": 0, "floors": 65, "type": "commercial", "fp": 50},
                {"name": "Keangnam_Tower", "x": 200, "z": 100, "floors": 72, "type": "mixed", "fp": 45},
                {"name": "Vincom_Center", "x": -150, "z": 50, "floors": 48, "type": "commercial", "fp": 40},
                {"name": "Vietcombank_Tower", "x": 100, "z": -100, "floors": 35, "type": "commercial", "fp": 35},
                {"name": "Hanoi_Tower", "x": -80, "z": -150, "floors": 28, "type": "mixed", "fp": 30},
                {"name": "Pacific_Place", "x": 50, "z": 200, "floors": 22, "type": "commercial", "fp": 35},
                {"name": "Residential_Block_A", "x": -200, "z": 200, "floors": 15, "type": "residential", "fp": 25},
                {"name": "Residential_Block_B", "x": -250, "z": 180, "floors": 12, "type": "residential", "fp": 25},
                {"name": "School_Complex", "x": 300, "z": -50, "floors": 5, "type": "education", "fp": 60},
                {"name": "Hospital", "x": -100, "z": -250, "floors": 10, "type": "healthcare", "fp": 50},
            ],
        },
        "VN-HCM": {
            "name": "Ho Chi Minh City",
            "buildings": [
                {"name": "Landmark_81", "x": 0, "z": 0, "floors": 81, "type": "mixed", "fp": 55},
                {"name": "Bitexco_Tower", "x": 300, "z": -200, "floors": 68, "type": "commercial", "fp": 40},
                {"name": "Vinhomes_Central", "x": -100, "z": 150, "floors": 50, "type": "residential", "fp": 45},
                {"name": "Times_Square", "x": 200, "z": 100, "floors": 40, "type": "commercial", "fp": 40},
                {"name": "Saigon_Centre", "x": 350, "z": -100, "floors": 42, "type": "commercial", "fp": 38},
                {"name": "District_7_Tower", "x": -300, "z": -100, "floors": 35, "type": "mixed", "fp": 35},
                {"name": "Masteri_Thao_Dien", "x": 150, "z": 250, "floors": 45, "type": "residential", "fp": 30},
                {"name": "ThuDuc_Tech_Hub", "x": -200, "z": 300, "floors": 20, "type": "commercial", "fp": 50},
                {"name": "Cho_Ray_Hospital", "x": 400, "z": 50, "floors": 12, "type": "healthcare", "fp": 60},
                {"name": "University_Campus", "x": -350, "z": 200, "floors": 6, "type": "education", "fp": 80},
            ],
        },
        "VN-DN": {
            "name": "Da Nang",
            "buildings": [
                {"name": "Novotel_DaNang", "x": 0, "z": 0, "floors": 36, "type": "commercial", "fp": 35},
                {"name": "Azura_Tower", "x": 150, "z": 80, "floors": 30, "type": "residential", "fp": 30},
                {"name": "DaNang_Admin", "x": -100, "z": -80, "floors": 15, "type": "government", "fp": 40},
                {"name": "Beach_Resort", "x": 200, "z": -150, "floors": 20, "type": "commercial", "fp": 50},
                {"name": "Han_Market_Area", "x": -50, "z": 100, "floors": 4, "type": "commercial", "fp": 60},
                {"name": "Coastal_Residential", "x": 100, "z": -200, "floors": 25, "type": "residential", "fp": 28},
            ],
        },
    }

    # Use province config or default to VN-HN
    config = demo_configs.get(province_id, demo_configs["VN-HN"])

    for b in config["buildings"]:
        name = b["name"]
        building_path = Sdf.Path(f"/World/Buildings/{name}")

        if stage.GetPrimAtPath(building_path).IsValid():
            continue

        height = b["floors"] * DEFAULT_FLOOR_HEIGHT
        half_fp = b["fp"] / 2.0
        building_type = b.get("type", "default")

        cube = UsdGeom.Cube.Define(stage, building_path)
        xform = UsdGeom.Xformable(cube.GetPrim())
        xform.AddTranslateOp().Set(Gf.Vec3d(float(b["x"]), height / 2.0, float(b["z"])))
        xform.AddScaleOp().Set(Gf.Vec3d(half_fp, height / 2.0, half_fp))

        color = BUILDING_MATERIALS.get(building_type, BUILDING_MATERIALS["default"])
        cube.GetDisplayColorAttr().Set(
            Vt.Vec3fArray([Gf.Vec3f(color[0], color[1], color[2])])
        )

        prim = cube.GetPrim()
        prim.CreateAttribute("vn:building_name", Sdf.ValueTypeNames.String).Set(name.replace("_", " "))
        prim.CreateAttribute("vn:building_type", Sdf.ValueTypeNames.String).Set(building_type)
        prim.CreateAttribute("vn:floors", Sdf.ValueTypeNames.Int).Set(b["floors"])
        prim.CreateAttribute("vn:height_m", Sdf.ValueTypeNames.Float).Set(height)

    # Add a ground plane
    ground_path = Sdf.Path("/World/Terrain/GroundPlane")
    if not stage.GetPrimAtPath(ground_path).IsValid():
        ground = UsdGeom.Cube.Define(stage, ground_path)
        xform = UsdGeom.Xformable(ground.GetPrim())
        xform.AddTranslateOp().Set(Gf.Vec3d(0, -0.5, 0))
        xform.AddScaleOp().Set(Gf.Vec3d(500, 0.5, 500))
        ground.GetDisplayColorAttr().Set(
            Vt.Vec3fArray([Gf.Vec3f(0.15, 0.2, 0.12)])
        )

    carb.log_info(
        f"[scene_builder] Demo scene created: {len(config['buildings'])} buildings"
    )


def _sanitize_prim_name(name: str) -> str:
    """Convert a human-readable name to a valid USD prim name."""
    # Replace spaces and special chars with underscores
    safe = ""
    for ch in name:
        if ch.isalnum() or ch == "_":
            safe += ch
        else:
            safe += "_"
    # Ensure starts with letter
    if safe and not safe[0].isalpha():
        safe = "P_" + safe
    return safe or "Unnamed"
