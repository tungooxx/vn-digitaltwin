"""USD pipeline: create building USD stages from geometry data.

Supports two modes:
1. usd-core available: Direct USD stage authoring via pxr
2. Fallback: Generate trimesh geometry and export as USDA text
"""

import json
import math
from pathlib import Path

import numpy as np
import trimesh
from shapely.geometry import shape

from digitaltwin.settings import settings

# Try importing OpenUSD
try:
    from pxr import Usd, UsdGeom, UsdShade, Gf, Sdf, Vt
    HAS_USD = True
except ImportError:
    HAS_USD = False

# Building type → color (R, G, B) normalized 0-1
BUILDING_COLORS = {
    "residential": (0.72, 0.66, 0.60),
    "commercial": (0.77, 0.65, 0.30),
    "apartments": (0.55, 0.60, 0.76),
    "office": (0.60, 0.70, 0.82),
    "industrial": (0.54, 0.54, 0.54),
    "retail": (0.80, 0.60, 0.35),
    "hotel": (0.65, 0.55, 0.75),
    "school": (0.42, 0.62, 0.85),
    "hospital": (0.88, 0.33, 0.33),
    "government": (0.35, 0.54, 0.75),
    "church": (0.70, 0.70, 0.60),
    "temple": (0.85, 0.65, 0.20),
}
DEFAULT_COLOR = (0.65, 0.65, 0.65)


def create_building_usd(building_data: dict, output_dir: Path | None = None) -> Path:
    """Create a USD file for a single building.

    Args:
        building_data: Dict with footprint_geojson, height, building_type, name, etc.
        output_dir: Directory to save the USD file.

    Returns:
        Path to the created .usda file.
    """
    if output_dir is None:
        city = building_data.get("city", "unknown")
        district = building_data.get("district", "unknown")
        output_dir = settings.usd_dir / city / district
    output_dir.mkdir(parents=True, exist_ok=True)

    building_id = building_data.get("id", building_data.get("osm_id", "0"))
    filename = f"building_{building_id}.usda"
    usd_path = output_dir / filename

    # Generate 3D mesh from footprint
    mesh = _extrude_footprint(building_data)

    if HAS_USD:
        _write_usd_pxr(usd_path, mesh, building_data)
    else:
        _write_usda_text(usd_path, mesh, building_data)

    return usd_path


def compose_city_scene(city: str, district: str) -> Path:
    """Compose all building USDs in a district into a single scene."""
    scene_dir = settings.usd_dir / city
    scene_dir.mkdir(parents=True, exist_ok=True)
    scene_path = scene_dir / f"{district}.usda"

    building_dir = settings.usd_dir / city / district
    if not building_dir.exists():
        # Empty scene
        scene_path.write_text('#usda 1.0\ndef Xform "World" {}\n')
        return scene_path

    building_files = sorted(building_dir.glob("building_*.usda"))

    if HAS_USD:
        _compose_scene_pxr(scene_path, building_files, city, district)
    else:
        _compose_scene_text(scene_path, building_files, city, district)

    return scene_path


def _extrude_footprint(building_data: dict) -> trimesh.Trimesh:
    """Extrude a GeoJSON polygon footprint to a 3D mesh."""
    geojson = building_data["footprint_geojson"]
    height = building_data.get("height", 10.0)

    geom = shape(geojson)
    centroid = geom.centroid

    # Convert to local meters (approximate at Vietnam latitudes ~10-21°N)
    lat_scale = 111320.0  # meters per degree latitude
    lng_scale = 111320.0 * math.cos(math.radians(centroid.y))

    # Get exterior coordinates relative to centroid
    coords = list(geom.exterior.coords)
    local_coords = [
        ((c[0] - centroid.x) * lng_scale, (c[1] - centroid.y) * lat_scale)
        for c in coords
    ]

    # Create 2D polygon path and extrude
    try:
        path2d = trimesh.path.polygons.edges_to_polygons(
            edges=[[i, (i + 1) % len(local_coords)] for i in range(len(local_coords) - 1)],
            vertices=np.array(local_coords),
        )
        if path2d:
            mesh = trimesh.creation.extrude_polygon(path2d[0], height)
        else:
            mesh = _fallback_extrusion(local_coords, height)
    except Exception:
        mesh = _fallback_extrusion(local_coords, height)

    return mesh


def _fallback_extrusion(local_coords: list, height: float) -> trimesh.Trimesh:
    """Simple box extrusion fallback when polygon extrusion fails."""
    xs = [c[0] for c in local_coords]
    ys = [c[1] for c in local_coords]
    w = max(xs) - min(xs)
    d = max(ys) - min(ys)
    w = max(w, 2.0)
    d = max(d, 2.0)
    box = trimesh.creation.box(extents=[w, d, height])
    box.apply_translation([0, 0, height / 2])
    return box


def _write_usd_pxr(usd_path: Path, mesh: trimesh.Trimesh, building_data: dict):
    """Write USD using the pxr (OpenUSD) library."""
    stage = Usd.Stage.CreateNew(str(usd_path))
    stage.SetMetadata("upAxis", "Z")
    stage.SetStartTimeCode(0)
    stage.SetEndTimeCode(0)

    # Root xform
    name = building_data.get("name", "").replace(" ", "_").replace("-", "_") or "Building"
    name = f"Building_{building_data.get('id', building_data.get('osm_id', '0'))}"
    root = UsdGeom.Xform.Define(stage, f"/{name}")

    # Mesh prim
    mesh_prim = UsdGeom.Mesh.Define(stage, f"/{name}/Mesh")
    verts = mesh.vertices.tolist()
    faces = mesh.faces.tolist()

    mesh_prim.GetPointsAttr().Set(Vt.Vec3fArray([Gf.Vec3f(*v) for v in verts]))
    mesh_prim.GetFaceVertexCountsAttr().Set(Vt.IntArray([3] * len(faces)))
    mesh_prim.GetFaceVertexIndicesAttr().Set(Vt.IntArray([idx for face in faces for idx in face]))

    # Material
    color = BUILDING_COLORS.get(building_data.get("building_type", ""), DEFAULT_COLOR)
    mat = UsdShade.Material.Define(stage, f"/{name}/Material")
    shader = UsdShade.Shader.Define(stage, f"/{name}/Material/Shader")
    shader.CreateIdAttr("UsdPreviewSurface")
    shader.CreateInput("diffuseColor", Sdf.ValueTypeNames.Color3f).Set(Gf.Vec3f(*color))
    shader.CreateInput("roughness", Sdf.ValueTypeNames.Float).Set(0.7)
    mat.CreateSurfaceOutput().ConnectToSource(shader.ConnectableAPI(), "surface")
    UsdShade.MaterialBindingAPI(mesh_prim.GetPrim()).Bind(mat)

    # Custom metadata
    root.GetPrim().SetCustomDataByKey("building_type", building_data.get("building_type", ""))
    root.GetPrim().SetCustomDataByKey("height", building_data.get("height", 0))
    root.GetPrim().SetCustomDataByKey("floors", building_data.get("floors", 0))
    root.GetPrim().SetCustomDataByKey("city", building_data.get("city", ""))
    root.GetPrim().SetCustomDataByKey("district", building_data.get("district", ""))
    root.GetPrim().SetCustomDataByKey("lat", building_data.get("lat", 0))
    root.GetPrim().SetCustomDataByKey("lng", building_data.get("lng", 0))

    stage.GetRootLayer().Save()


def _write_usda_text(usd_path: Path, mesh: trimesh.Trimesh, building_data: dict):
    """Write USDA as plain text (fallback when pxr is not available)."""
    bid = building_data.get("id", building_data.get("osm_id", "0"))
    name = f"Building_{bid}"
    color = BUILDING_COLORS.get(building_data.get("building_type", ""), DEFAULT_COLOR)

    verts = mesh.vertices
    faces = mesh.faces

    points_str = ", ".join(f"({v[0]:.4f}, {v[1]:.4f}, {v[2]:.4f})" for v in verts)
    face_counts_str = ", ".join(["3"] * len(faces))
    face_indices_str = ", ".join(str(idx) for face in faces for idx in face)

    usda = f'''#usda 1.0
(
    upAxis = "Z"
)

def Xform "{name}" (
    customData = {{
        string building_type = "{building_data.get('building_type', '')}"
        double height = {building_data.get('height', 0)}
        int floors = {building_data.get('floors', 0)}
        string city = "{building_data.get('city', '')}"
        string district = "{building_data.get('district', '')}"
        double lat = {building_data.get('lat', 0)}
        double lng = {building_data.get('lng', 0)}
    }}
)
{{
    def Mesh "Mesh"
    {{
        int[] faceVertexCounts = [{face_counts_str}]
        int[] faceVertexIndices = [{face_indices_str}]
        point3f[] points = [{points_str}]

        rel material:binding = </{name}/Material>
    }}

    def Material "Material"
    {{
        token outputs:surface.connect = </{name}/Material/Shader.outputs:surface>

        def Shader "Shader"
        {{
            uniform token info:id = "UsdPreviewSurface"
            color3f inputs:diffuseColor = ({color[0]:.3f}, {color[1]:.3f}, {color[2]:.3f})
            float inputs:roughness = 0.7
            token outputs:surface
        }}
    }}
}}
'''
    usd_path.write_text(usda, encoding="utf-8")


def _compose_scene_pxr(scene_path: Path, building_files: list[Path], city: str, district: str):
    """Compose scene using pxr references."""
    stage = Usd.Stage.CreateNew(str(scene_path))
    stage.SetMetadata("upAxis", "Z")

    world = UsdGeom.Xform.Define(stage, "/World")

    for i, bf in enumerate(building_files):
        ref_name = bf.stem
        prim_path = f"/World/{ref_name}"
        prim = stage.DefinePrim(prim_path)
        prim.GetReferences().AddReference(f"./{district}/{bf.name}")

    stage.GetRootLayer().Save()


def _compose_scene_text(scene_path: Path, building_files: list[Path], city: str, district: str):
    """Compose scene as USDA text with references."""
    refs = []
    for bf in building_files:
        ref_name = bf.stem
        refs.append(f'''
    def "{ref_name}" (
        references = @./{district}/{bf.name}@
    )
    {{
    }}''')

    usda = f'''#usda 1.0
(
    upAxis = "Z"
)

def Xform "World"
{{{"".join(refs)}
}}
'''
    scene_path.write_text(usda, encoding="utf-8")
