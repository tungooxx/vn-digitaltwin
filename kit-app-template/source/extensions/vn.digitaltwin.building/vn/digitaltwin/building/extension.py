"""
Vietnam Digital Twin - Building Planning & Operations Extension

Main extension that provides the UI panels for:
- Building overview dashboard (floor plans, occupancy, energy)
- Operations monitoring (HVAC, electrical, plumbing systems)
- Planning mode (zoning, construction phases, what-if)
- Alert management (structural, environmental, safety)
"""

import omni.ext
import omni.ui as ui
import omni.kit.commands
import carb.settings

from .ui.dashboard_window import DashboardWindow
from .ui.building_panel import BuildingPanel
from .ui.operations_panel import OperationsPanel
from .ui.planning_panel import PlanningPanel


class VNBuildingTwinExtension(omni.ext.IExt):
    """Main extension for Vietnam Building Digital Twin."""

    MENU_PATH = "Window/Vietnam Digital Twin"

    def on_startup(self, ext_id):
        print("[vn.digitaltwin.building] Extension starting up")

        self._settings = carb.settings.get_settings()
        self._ext_id = ext_id

        # UI windows
        self._dashboard_window = None
        self._building_panel = None
        self._operations_panel = None
        self._planning_panel = None

        # Menu entries
        self._menu_entries = []
        self._register_menus()

        # Auto-show dashboard on startup if configured
        show_on_startup = self._settings.get("exts/vn.digitaltwin.building/show_on_startup")
        if show_on_startup:
            self._show_dashboard()

    def on_shutdown(self):
        print("[vn.digitaltwin.building] Extension shutting down")
        self._cleanup_windows()
        self._menu_entries.clear()

    # ── Menu Registration ──────────────────────────────────────────

    def _register_menus(self):
        editor_menu = omni.kit.ui.get_editor_menu()
        if editor_menu:
            self._menu_entries.append(
                editor_menu.add_item(
                    f"{self.MENU_PATH}/Dashboard",
                    self._on_menu_dashboard,
                    toggle=True,
                    value=True,
                )
            )
            self._menu_entries.append(
                editor_menu.add_item(
                    f"{self.MENU_PATH}/Building Inspector",
                    self._on_menu_building,
                    toggle=True,
                    value=False,
                )
            )
            self._menu_entries.append(
                editor_menu.add_item(
                    f"{self.MENU_PATH}/Operations Monitor",
                    self._on_menu_operations,
                    toggle=True,
                    value=False,
                )
            )
            self._menu_entries.append(
                editor_menu.add_item(
                    f"{self.MENU_PATH}/Planning Mode",
                    self._on_menu_planning,
                    toggle=True,
                    value=False,
                )
            )

    # ── Menu Callbacks ─────────────────────────────────────────────

    def _on_menu_dashboard(self, *args):
        self._show_dashboard()

    def _on_menu_building(self, *args):
        self._show_building_panel()

    def _on_menu_operations(self, *args):
        self._show_operations_panel()

    def _on_menu_planning(self, *args):
        self._show_planning_panel()

    # ── Window Management ──────────────────────────────────────────

    def _show_dashboard(self):
        if self._dashboard_window is None:
            self._dashboard_window = DashboardWindow(
                "Vietnam Digital Twin - Dashboard",
                width=480,
                height=720,
            )
        self._dashboard_window.visible = True

    def _show_building_panel(self):
        if self._building_panel is None:
            self._building_panel = BuildingPanel(
                "Building Inspector",
                width=400,
                height=600,
            )
        self._building_panel.visible = True

    def _show_operations_panel(self):
        if self._operations_panel is None:
            self._operations_panel = OperationsPanel(
                "Operations Monitor",
                width=400,
                height=600,
            )
        self._operations_panel.visible = True

    def _show_planning_panel(self):
        if self._planning_panel is None:
            self._planning_panel = PlanningPanel(
                "Planning Mode",
                width=400,
                height=600,
            )
        self._planning_panel.visible = True

    def _cleanup_windows(self):
        for win in [self._dashboard_window, self._building_panel,
                    self._operations_panel, self._planning_panel]:
            if win is not None:
                win.destroy()
        self._dashboard_window = None
        self._building_panel = None
        self._operations_panel = None
        self._planning_panel = None
