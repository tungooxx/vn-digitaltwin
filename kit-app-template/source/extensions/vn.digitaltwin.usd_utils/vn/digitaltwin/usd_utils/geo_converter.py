"""
GeoJSON to USD Coordinate Converter

Converts WGS84 (lat/lon) coordinates from GeoJSON into local
Cartesian coordinates suitable for USD scene placement.

Uses a simple equirectangular projection centered on the province origin.
For Vietnam, this is sufficiently accurate for city-scale twins.
"""

import math
from typing import List, Tuple

import carb.settings

# Earth radius in meters
EARTH_RADIUS = 6_371_000.0


def get_origin() -> Tuple[float, float]:
    """Get the configured coordinate origin (lat, lon)."""
    settings = carb.settings.get_settings()
    lat = settings.get("exts/vn.digitaltwin.usd_utils/coordinate_origin_lat") or 21.0285
    lon = settings.get("exts/vn.digitaltwin.usd_utils/coordinate_origin_lon") or 105.8542
    return (lat, lon)


# Province origins (lat, lon) for each supported Vietnam province
PROVINCE_ORIGINS = {
    "VN-HN": (21.0285, 105.8542),   # Ha Noi - Hoan Kiem Lake
    "VN-HCM": (10.7769, 106.7009),  # Ho Chi Minh City - District 1
    "VN-DN": (16.0544, 108.2022),   # Da Nang - Han River
    "VN-QN": (15.8794, 108.3350),   # Quang Nam - Hoi An
    "VN-MD": (10.0452, 105.7469),   # Mekong Delta - Can Tho
    "VN-LC": (22.3380, 103.8440),   # Lao Cai - Sa Pa
}


def set_origin_for_province(province_id: str):
    """Set the coordinate origin for a given province."""
    origin = PROVINCE_ORIGINS.get(province_id)
    if origin:
        settings = carb.settings.get_settings()
        settings.set("exts/vn.digitaltwin.usd_utils/coordinate_origin_lat", origin[0])
        settings.set("exts/vn.digitaltwin.usd_utils/coordinate_origin_lon", origin[1])
        carb.log_info(f"[geo_converter] Origin set to {province_id}: {origin}")


def latlon_to_meters(lat: float, lon: float) -> Tuple[float, float]:
    """
    Convert a WGS84 coordinate to local meters relative to the origin.

    Returns (x, z) where:
    - x = East-West (positive = East)
    - z = North-South (positive = North)

    Note: In USD, Y is typically up, so we map:
    - lon -> X axis
    - lat -> Z axis
    """
    origin_lat, origin_lon = get_origin()

    # Latitude difference -> Z (North-South)
    dlat = math.radians(lat - origin_lat)
    z = dlat * EARTH_RADIUS

    # Longitude difference -> X (East-West), corrected for latitude
    dlon = math.radians(lon - origin_lon)
    x = dlon * EARTH_RADIUS * math.cos(math.radians(origin_lat))

    return (x, z)


def meters_to_latlon(x: float, z: float) -> Tuple[float, float]:
    """Convert local meters back to WGS84 coordinates."""
    origin_lat, origin_lon = get_origin()

    lat = origin_lat + math.degrees(z / EARTH_RADIUS)
    lon = origin_lon + math.degrees(x / (EARTH_RADIUS * math.cos(math.radians(origin_lat))))

    return (lat, lon)


def polygon_to_usd_points(coordinates: List[List[float]]) -> List[Tuple[float, float]]:
    """
    Convert a GeoJSON polygon ring (list of [lon, lat] pairs)
    to USD-space (x, z) points in meters.
    """
    points = []
    for coord in coordinates:
        if len(coord) >= 2:
            lon, lat = coord[0], coord[1]
            x, z = latlon_to_meters(lat, lon)
            points.append((x, z))
    return points


def compute_centroid(points: List[Tuple[float, float]]) -> Tuple[float, float]:
    """Compute the centroid of a list of 2D points."""
    if not points:
        return (0.0, 0.0)
    cx = sum(p[0] for p in points) / len(points)
    cz = sum(p[1] for p in points) / len(points)
    return (cx, cz)


def compute_bounding_box(
    points: List[Tuple[float, float]],
) -> Tuple[float, float, float, float]:
    """Compute axis-aligned bounding box: (min_x, min_z, max_x, max_z)."""
    if not points:
        return (0.0, 0.0, 0.0, 0.0)
    xs = [p[0] for p in points]
    zs = [p[1] for p in points]
    return (min(xs), min(zs), max(xs), max(zs))
