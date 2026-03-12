"""3D asset serving routes (USD, glTF)."""

from pathlib import Path

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse

from digitaltwin.settings import settings

router = APIRouter(tags=["assets"])


@router.get("/assets/{city}/{filename}")
async def get_asset(city: str, filename: str):
    """Serve glTF/GLB files for web viewers."""
    file_path = settings.gltf_cache_dir / city / filename
    if not file_path.exists():
        raise HTTPException(404, f"Asset not found: {city}/{filename}")

    media_type = "model/gltf-binary" if filename.endswith(".glb") else "model/gltf+json"
    return FileResponse(str(file_path), media_type=media_type)


@router.get("/assets/usd/{city}/{filename}")
async def get_usd_asset(city: str, filename: str):
    """Serve USD files (for Omniverse or download)."""
    file_path = settings.usd_dir / city / filename
    if not file_path.exists():
        raise HTTPException(404, f"USD asset not found: {city}/{filename}")

    return FileResponse(str(file_path), media_type="application/octet-stream")
