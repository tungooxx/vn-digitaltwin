"""
Data Service Module - Global data access point for all extensions.

Other extensions import this module to access cached twin data:
    from vn.digitaltwin.data import data_service
    buildings = data_service.get_buildings()
    risk = data_service.get_risk_data()
"""

from typing import Any, Dict, List, Optional

# Module-level state (set by the extension on startup)
_client = None  # APIClient instance
_current_province: str = "VN-HN"
_cache: Dict[str, Any] = {}
_listeners: List = []


def set_province(province_id: str):
    """Switch the active province and trigger data refresh."""
    global _current_province
    _current_province = province_id
    _cache.clear()
    request_province_data(province_id)


def get_current_province() -> str:
    return _current_province


def request_province_data(province_id: str):
    """Request fresh data for a province (async, results go to cache)."""
    global _current_province
    _current_province = province_id
    # The extension's poll loop will pick this up


# ── Cached Data Accessors ──────────────────────────────────────


def get_twin_data() -> Optional[dict]:
    """Get the full twin data (zones, buildings, roads, analysis)."""
    return _cache.get("twin_full")


def get_buildings() -> List[dict]:
    """Get building list from cached twin data."""
    twin = _cache.get("twin_full")
    if twin and "buildings" in twin:
        features = twin["buildings"].get("features", [])
        return features
    return []


def get_zones() -> List[dict]:
    """Get zone list from cached twin data."""
    twin = _cache.get("twin_full")
    if twin and "zones" in twin:
        features = twin["zones"].get("features", [])
        return features
    return []


def get_roads() -> List[dict]:
    """Get road network from cached twin data."""
    twin = _cache.get("twin_full")
    if twin and "roads" in twin:
        features = twin["roads"].get("features", [])
        return features
    return []


def get_analysis() -> Optional[dict]:
    """Get analysis results (isolation, shelter safety, blocked roads)."""
    twin = _cache.get("twin_full")
    if twin:
        return twin.get("analysis")
    return None


def get_dashboard() -> Optional[dict]:
    """Get dashboard data (weather, risk level, alerts)."""
    return _cache.get("dashboard")


def get_risk_data() -> Optional[dict]:
    """Get current risk assessment."""
    return _cache.get("risk")


def get_building_by_id(building_id: str) -> Optional[dict]:
    """Find a specific building by its ID property."""
    for b in get_buildings():
        props = b.get("properties", {})
        if props.get("id") == building_id or props.get("name") == building_id:
            return b
    return None


# ── Direct API Calls (blocking) ────────────────────────────────


def fetch_building_details(building_id: str) -> Optional[dict]:
    """Fetch detailed building info directly from API."""
    if _client is None:
        return None
    return _client.get_sync(f"/api/twin/{_current_province}/buildings/{building_id}")


def submit_report(report_data: dict) -> Optional[dict]:
    """Submit a community report via the API."""
    if _client is None:
        return None
    return _client.post_sync("/api/reports/", report_data)


def run_simulation(scenario: dict) -> Optional[dict]:
    """Run a what-if simulation via the API."""
    if _client is None:
        return None
    return _client.post_sync("/api/simulate/", scenario)


def compose_action(zone_id: str, role: str) -> Optional[dict]:
    """Get AI-composed action instructions."""
    if _client is None:
        return None
    return _client.post_sync("/api/actions/compose", {
        "zone_id": zone_id,
        "role": role,
    })


def is_connected() -> bool:
    """Check if the backend API is reachable."""
    return _client is not None and _client.is_connected
