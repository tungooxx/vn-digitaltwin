"""Import buildings from OpenStreetMap Overpass API."""

import json
import hashlib
from pathlib import Path

import httpx
from shapely.geometry import shape, mapping

from digitaltwin.settings import settings

OVERPASS_URL = "https://overpass-api.de/api/interpreter"


async def fetch_buildings(bbox: dict, city: str, district: str) -> list[dict]:
    """Fetch buildings from Overpass API for a bounding box.

    Args:
        bbox: {"south": float, "west": float, "north": float, "east": float}
        city: City name for tagging
        district: District name for tagging

    Returns:
        List of building dicts ready for DB insertion.
    """
    # Check cache first
    cache_key = hashlib.md5(json.dumps(bbox, sort_keys=True).encode()).hexdigest()
    cache_file = settings.osm_cache_dir / f"{city}_{district}_{cache_key}.json"

    if cache_file.exists():
        with open(cache_file, "r", encoding="utf-8") as f:
            raw = json.load(f)
    else:
        raw = await _query_overpass(bbox)
        settings.osm_cache_dir.mkdir(parents=True, exist_ok=True)
        with open(cache_file, "w", encoding="utf-8") as f:
            json.dump(raw, f)

    return _parse_buildings(raw, city, district)


async def _query_overpass(bbox: dict) -> dict:
    """Query Overpass API for buildings in a bounding box."""
    s, w, n, e = bbox["south"], bbox["west"], bbox["north"], bbox["east"]
    query = f"""
    [out:json][timeout:120];
    (
      way["building"]({s},{w},{n},{e});
      relation["building"]({s},{w},{n},{e});
    );
    out body;
    >;
    out skel qt;
    """

    async with httpx.AsyncClient(timeout=180.0) as client:
        resp = await client.post(OVERPASS_URL, data={"data": query})
        resp.raise_for_status()
        return resp.json()


def _parse_buildings(raw: dict, city: str, district: str) -> list[dict]:
    """Parse Overpass response into building records."""
    elements = raw.get("elements", [])

    # Index nodes by ID for resolving way geometries
    nodes = {}
    for el in elements:
        if el["type"] == "node":
            nodes[el["id"]] = (el["lon"], el["lat"])

    buildings = []
    for el in elements:
        if el["type"] != "way" or "building" not in el.get("tags", {}):
            continue

        # Resolve node references to coordinates
        coords = []
        for nid in el.get("nodes", []):
            if nid in nodes:
                coords.append(nodes[nid])
        if len(coords) < 3:
            continue

        # Close the ring if not closed
        if coords[0] != coords[-1]:
            coords.append(coords[0])

        tags = el.get("tags", {})

        # Estimate height
        height = _parse_height(tags)
        floors = _parse_floors(tags, height)

        # Building type
        building_type = tags.get("building", "yes")
        if building_type == "yes":
            building_type = "residential"

        # Centroid for lat/lng
        geojson_geom = {"type": "Polygon", "coordinates": [coords]}
        try:
            geom = shape(geojson_geom)
            centroid = geom.centroid
            lat, lng = centroid.y, centroid.x
        except Exception:
            lat = sum(c[1] for c in coords) / len(coords)
            lng = sum(c[0] for c in coords) / len(coords)

        name = tags.get("name", tags.get("name:vi", tags.get("name:en", "")))

        buildings.append({
            "name": name,
            "city": city,
            "district": district,
            "lat": lat,
            "lng": lng,
            "height": height,
            "floors": floors,
            "building_type": building_type,
            "footprint_geojson": geojson_geom,
            "ground_elevation": 5.0 + (hash(str(el["id"])) % 30) / 10.0,  # Simulated elevation 5-8m
            "osm_id": str(el["id"]),
        })

    return buildings


def _parse_height(tags: dict) -> float:
    """Extract building height from OSM tags."""
    if "height" in tags:
        try:
            h = tags["height"].replace("m", "").strip()
            return float(h)
        except (ValueError, AttributeError):
            pass
    if "building:levels" in tags:
        try:
            return float(tags["building:levels"]) * 3.2
        except (ValueError, AttributeError):
            pass
    # Default: random-ish based on building type
    return 10.0


def _parse_floors(tags: dict, height: float) -> int:
    """Extract floor count from OSM tags or estimate from height."""
    if "building:levels" in tags:
        try:
            return int(tags["building:levels"])
        except (ValueError, AttributeError):
            pass
    return max(1, int(height / 3.2))
