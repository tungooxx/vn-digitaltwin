"""FastAPI application factory."""

from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from digitaltwin.settings import settings
from digitaltwin.models.database import init_db


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: ensure data dirs exist, init DB
    settings.data_dir.mkdir(parents=True, exist_ok=True)
    settings.usd_dir.mkdir(parents=True, exist_ok=True)
    settings.gltf_cache_dir.mkdir(parents=True, exist_ok=True)
    settings.osm_cache_dir.mkdir(parents=True, exist_ok=True)
    await init_db()
    yield
    # Shutdown


def create_app() -> FastAPI:
    app = FastAPI(
        title="Vietnam Digital Twin",
        description="Omniverse-powered digital twin for building planning & operations",
        version="0.1.0",
        lifespan=lifespan,
    )

    # Static files & templates
    web_dir = settings.web_dir
    app.mount("/static", StaticFiles(directory=str(web_dir / "static")), name="static")

    # Register API routes
    from digitaltwin.api.routes import buildings, assets, simulation, ai, omniverse

    app.include_router(buildings.router, prefix="/api")
    app.include_router(assets.router, prefix="/api")
    app.include_router(simulation.router, prefix="/api")
    app.include_router(ai.router, prefix="/api")
    app.include_router(omniverse.router, prefix="/api")

    # Page routes
    templates = Jinja2Templates(directory=str(web_dir / "templates"))

    @app.get("/")
    async def dashboard(request: "fastapi.Request"):
        from fastapi import Request as _R
        return templates.TemplateResponse("dashboard.html", {
            "request": request,
            "cesium_token": settings.cesium_ion_token,
            "omniverse_enabled": settings.omniverse_enabled,
        })

    @app.get("/building/{building_id}")
    async def building_page(request: "fastapi.Request", building_id: int):
        return templates.TemplateResponse("building.html", {
            "request": request,
            "building_id": building_id,
        })

    # Serve glTF cache
    gltf_dir = settings.gltf_cache_dir
    if gltf_dir.exists():
        app.mount("/gltf", StaticFiles(directory=str(gltf_dir)), name="gltf")

    return app
