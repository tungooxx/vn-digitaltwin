"""Application settings via Pydantic Settings."""

from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict


BASE_DIR = Path(__file__).resolve().parent.parent.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(BASE_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # Database
    database_url: str = f"sqlite+aiosqlite:///{BASE_DIR / 'data' / 'digitaltwin.db'}"

    # Paths
    base_dir: Path = BASE_DIR
    data_dir: Path = BASE_DIR / "data"
    usd_dir: Path = BASE_DIR / "data" / "usd"
    gltf_cache_dir: Path = BASE_DIR / "data" / "gltf_cache"
    osm_cache_dir: Path = BASE_DIR / "data" / "osm_cache"
    configs_dir: Path = BASE_DIR / "configs"
    web_dir: Path = BASE_DIR / "web"

    # Omniverse
    omniverse_enabled: bool = False
    omniverse_nucleus_url: str = "omniverse://localhost"

    # AI
    openai_api_key: str = ""

    # CesiumJS
    cesium_ion_token: str = ""

    # Server
    host: str = "0.0.0.0"
    port: int = 8888


settings = Settings()
