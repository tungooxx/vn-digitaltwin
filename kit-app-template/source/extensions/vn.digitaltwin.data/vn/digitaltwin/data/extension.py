"""
Vietnam Digital Twin - Data Service Extension

Bridges the Omniverse scene with external data sources:
1. ASEAN Resilience Twin FastAPI backend (risk, weather, zones, buildings)
2. IoT sensor feeds (temperature, humidity, energy, occupancy)
3. BIM/IFC building model data
4. External APIs (weather, AQI, traffic)

Provides a service router for other extensions to consume data,
and runs a background polling loop to keep the twin synchronized.
"""

import asyncio
import json
import threading
from typing import Optional

import carb
import carb.settings
import omni.ext
import omni.kit.app

from . import data_service
from .api_client import APIClient
from .service_router import router


class VNDataServiceExtension(omni.ext.IExt):
    """Data service extension - manages all external data connections."""

    def on_startup(self, ext_id):
        carb.log_info("[vn.digitaltwin.data] Data service starting up")

        self._settings = carb.settings.get_settings()
        self._ext_id = ext_id

        # Configuration
        self._api_base_url = self._settings.get(
            "exts/vn.digitaltwin.data/api_base_url"
        ) or "http://localhost:8888"
        self._update_interval = self._settings.get(
            "exts/vn.digitaltwin.data/update_interval_seconds"
        ) or 10
        self._default_province = self._settings.get(
            "exts/vn.digitaltwin.data/default_province"
        ) or "VN-HN"

        # Initialize API client
        self._api_client = APIClient(self._api_base_url)
        data_service._client = self._api_client
        data_service._current_province = self._default_province

        # Register service router for HTTP endpoints
        try:
            from omni.services.core import main
            main.register_router(router)
            carb.log_info(
                "[vn.digitaltwin.data] Service router registered at http://localhost:8011/docs"
            )
        except Exception as e:
            carb.log_warn(f"[vn.digitaltwin.data] Could not register router: {e}")

        # Start background data polling
        self._running = True
        self._consecutive_failures = 0
        self._backoff_interval = self._update_interval  # starts at configured interval
        self._update_stream = omni.kit.app.get_app().get_update_event_stream()
        self._update_sub = self._update_stream.create_subscription_to_pop(
            self._on_update, name="vn.digitaltwin.data.poll"
        )
        self._poll_timer = 0.0

        carb.log_info(
            f"[vn.digitaltwin.data] Initialized - API: {self._api_base_url}, "
            f"Province: {self._default_province}, Interval: {self._update_interval}s"
        )

    def on_shutdown(self):
        carb.log_info("[vn.digitaltwin.data] Data service shutting down")
        self._running = False

        if self._update_sub:
            self._update_sub = None

        try:
            from omni.services.core import main
            main.deregister_router(router)
        except Exception:
            pass

        data_service._client = None

    def _on_update(self, event):
        """Called every frame - accumulates dt and polls when interval exceeded."""
        if not self._running:
            return

        dt = event.payload.get("dt", 0.0) if hasattr(event, "payload") else 0.016
        self._poll_timer += dt

        if self._poll_timer >= self._backoff_interval:
            self._poll_timer = 0.0
            self._poll_data()

    def _poll_data(self):
        """Fetch latest data from the FastAPI backend (non-blocking)."""
        province_id = data_service._current_province
        if not province_id:
            return

        # Run in background thread to avoid blocking the main loop
        thread = threading.Thread(
            target=self._fetch_province_data,
            args=(province_id,),
            daemon=True,
        )
        thread.start()

    def _fetch_province_data(self, province_id: str):
        """Background thread: fetch data from API and update data_service cache."""
        try:
            # Fetch from existing ASEAN Resilience Twin API
            twin_data = self._api_client.get_sync(
                f"/api/twin/{province_id}/full"
            )
            if twin_data:
                data_service._cache["twin_full"] = twin_data
                # Reset backoff on success
                self._consecutive_failures = 0
                self._backoff_interval = self._update_interval
                carb.log_info(
                    f"[vn.digitaltwin.data] Updated twin data for {province_id}"
                )

                # Also fetch dashboard and risk data
                dashboard_data = self._api_client.get_sync("/api/dashboard")
                if dashboard_data:
                    data_service._cache["dashboard"] = dashboard_data

                risk_data = self._api_client.get_sync("/api/risk/")
                if risk_data:
                    data_service._cache["risk"] = risk_data
            else:
                # Connection failed - apply exponential backoff (max 120s)
                self._consecutive_failures += 1
                self._backoff_interval = min(
                    self._update_interval * (2 ** self._consecutive_failures), 120
                )
                if self._consecutive_failures <= 3:
                    carb.log_warn(
                        f"[vn.digitaltwin.data] Backend unreachable at {self._api_client.base_url} "
                        f"(retry in {self._backoff_interval:.0f}s). "
                        f"Start backend with: python run.py"
                    )
                elif self._consecutive_failures == 4:
                    carb.log_warn(
                        "[vn.digitaltwin.data] Backend still unreachable. "
                        "Suppressing further warnings. Running in offline/demo mode."
                    )
                # After 4 failures, silently poll without logging

        except Exception as e:
            carb.log_warn(f"[vn.digitaltwin.data] Poll error: {e}")
