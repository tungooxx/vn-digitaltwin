"""
Vietnam Digital Twin - USD Scene Utilities Extension

Provides tools for:
- Converting GeoJSON building/zone data to USD prims
- Generating procedural city blocks from province configs
- Managing LOD (Level of Detail) for large-scale city views
- Applying materials based on building type/risk status
- Camera presets for Vietnam province views
"""

import carb
import carb.settings
import omni.ext


class VNUsdUtilsExtension(omni.ext.IExt):
    """USD utility extension for Vietnam building scenes."""

    def on_startup(self, ext_id):
        carb.log_info("[vn.digitaltwin.usd_utils] USD utilities starting up")
        self._settings = carb.settings.get_settings()

    def on_shutdown(self):
        carb.log_info("[vn.digitaltwin.usd_utils] USD utilities shutting down")
