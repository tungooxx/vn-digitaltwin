"""
Dashboard Window - Main overview for Vietnam Building Digital Twin.

Shows:
- Province selector (6 Vietnam provinces with 3D twins)
- Building summary cards (count, area, occupancy)
- Live risk/environment indicators
- Quick-nav to building inspector, operations, planning
"""

import omni.ui as ui
import carb.settings

# Vietnam provinces with full 3D twin support
VN_PROVINCES = [
    {"id": "VN-HN", "name": "Ha Noi", "name_vi": "Ha Noi"},
    {"id": "VN-HCM", "name": "Ho Chi Minh City", "name_vi": "TP. Ho Chi Minh"},
    {"id": "VN-DN", "name": "Da Nang", "name_vi": "Da Nang"},
    {"id": "VN-QN", "name": "Quang Nam", "name_vi": "Quang Nam"},
    {"id": "VN-MD", "name": "Mekong Delta", "name_vi": "Dong bang song Cuu Long"},
    {"id": "VN-LC", "name": "Lao Cai", "name_vi": "Lao Cai"},
]

# Style constants
STYLE = {
    "Window": {"background_color": 0xFF1A1A2E},
    "Label::header": {"font_size": 20, "color": 0xFFE0E0FF},
    "Label::subheader": {"font_size": 16, "color": 0xFFB0B0D0},
    "Label::value": {"font_size": 24, "color": 0xFF00D4AA},
    "Label::value_warn": {"font_size": 24, "color": 0xFFFFAA00},
    "Label::value_danger": {"font_size": 24, "color": 0xFFFF4444},
    "Label::unit": {"font_size": 12, "color": 0xFF808090},
    "Rectangle::card": {"background_color": 0xFF252545, "border_radius": 8},
    "Rectangle::card_highlight": {"background_color": 0xFF303060, "border_radius": 8},
    "Rectangle::separator": {"background_color": 0xFF404060},
    "Button::primary": {"background_color": 0xFF0066CC, "border_radius": 6},
    "Button::secondary": {"background_color": 0xFF404060, "border_radius": 6},
}


class DashboardWindow(ui.Window):
    """Main dashboard window for the Vietnam Digital Twin."""

    def __init__(self, title: str, **kwargs):
        super().__init__(title, **kwargs)

        self._settings = carb.settings.get_settings()
        self._selected_province_idx = 0

        # Live data (updated from vn.digitaltwin.data service)
        self._building_count = 0
        self._total_area_sqm = 0
        self._avg_occupancy = 0.0
        self._active_alerts = 0
        self._energy_kwh = 0.0
        self._temperature_c = 0.0
        self._humidity_pct = 0.0
        self._aqi = 0

        self.frame.set_build_fn(self._build_ui)

    def _build_ui(self):
        with self.frame:
            with ui.ScrollingFrame(style=STYLE):
                with ui.VStack(spacing=12, height=0):
                    ui.Spacer(height=4)

                    # ── Header ──
                    with ui.HStack(height=40):
                        ui.Spacer(width=12)
                        ui.Label(
                            "Vietnam Digital Twin",
                            name="header",
                            width=0,
                        )
                        ui.Spacer()
                        ui.Button(
                            "Refresh",
                            name="secondary",
                            width=80,
                            height=30,
                            clicked_fn=self._on_refresh,
                        )
                        ui.Spacer(width=12)

                    # ── Province Selector ──
                    self._build_province_selector()

                    # ── Summary Cards ──
                    self._build_summary_cards()

                    # ── Environment Strip ──
                    self._build_environment_strip()

                    # ── Quick Actions ──
                    self._build_quick_actions()

                    # ── Building List ──
                    self._build_building_list()

                    ui.Spacer(height=12)

    # ── Province Selector ──────────────────────────────────────────

    def _build_province_selector(self):
        with ui.HStack(height=36, spacing=4):
            ui.Spacer(width=12)
            ui.Label("Province:", name="subheader", width=80)
            self._province_combo = ui.ComboBox(
                self._selected_province_idx,
                *[p["name"] for p in VN_PROVINCES],
                width=ui.Fraction(1),
                height=30,
            )
            self._province_combo.model.add_item_changed_fn(self._on_province_changed)
            ui.Spacer(width=12)

    # ── Summary Cards ──────────────────────────────────────────────

    def _build_summary_cards(self):
        with ui.HStack(height=100, spacing=8):
            ui.Spacer(width=12)
            self._build_card("Buildings", "--", "count", 0xFF00D4AA)
            self._build_card("Total Area", "--", "m\u00b2", 0xFF00D4AA)
            self._build_card("Occupancy", "--", "%", 0xFFFFAA00)
            self._build_card("Alerts", "--", "active", 0xFFFF4444)
            ui.Spacer(width=12)

    def _build_card(self, label: str, value: str, unit: str, color: int):
        with ui.ZStack(width=ui.Fraction(1)):
            ui.Rectangle(name="card")
            with ui.VStack(spacing=4):
                ui.Spacer(height=8)
                with ui.HStack():
                    ui.Spacer(width=12)
                    ui.Label(label, name="unit", width=0)
                ui.Spacer(height=2)
                with ui.HStack():
                    ui.Spacer(width=12)
                    ui.Label(
                        value,
                        name="value",
                        width=0,
                        style={"color": color},
                    )
                with ui.HStack():
                    ui.Spacer(width=12)
                    ui.Label(unit, name="unit", width=0)
                ui.Spacer(height=8)

    # ── Environment Strip ──────────────────────────────────────────

    def _build_environment_strip(self):
        with ui.HStack(height=50, spacing=8):
            ui.Spacer(width=12)
            self._build_env_pill("Temp", "--", "\u00b0C")
            self._build_env_pill("Humidity", "--", "%")
            self._build_env_pill("AQI", "--", "")
            self._build_env_pill("Energy", "--", "kWh")
            ui.Spacer(width=12)

    def _build_env_pill(self, label: str, value: str, unit: str):
        with ui.ZStack(width=ui.Fraction(1)):
            ui.Rectangle(name="card")
            with ui.VStack(spacing=2):
                ui.Spacer(height=4)
                with ui.HStack():
                    ui.Spacer(width=8)
                    ui.Label(label, name="unit", width=0)
                with ui.HStack():
                    ui.Spacer(width=8)
                    ui.Label(f"{value} {unit}", name="subheader", width=0)
                ui.Spacer(height=4)

    # ── Quick Actions ──────────────────────────────────────────────

    def _build_quick_actions(self):
        with ui.HStack(height=40, spacing=8):
            ui.Spacer(width=12)
            ui.Button(
                "Load Building Scene",
                name="primary",
                width=ui.Fraction(1),
                height=36,
                clicked_fn=self._on_load_scene,
            )
            ui.Button(
                "Run Simulation",
                name="secondary",
                width=ui.Fraction(1),
                height=36,
                clicked_fn=self._on_run_simulation,
            )
            ui.Button(
                "Export Report",
                name="secondary",
                width=ui.Fraction(1),
                height=36,
                clicked_fn=self._on_export_report,
            )
            ui.Spacer(width=12)

    # ── Building List ──────────────────────────────────────────────

    def _build_building_list(self):
        with ui.VStack(spacing=4):
            with ui.HStack(height=30):
                ui.Spacer(width=12)
                ui.Label("Buildings in Province", name="subheader", width=0)

            # Placeholder rows - will be populated from data service
            for i in range(5):
                self._build_building_row(
                    f"Building {i + 1}",
                    f"Zone {chr(65 + i % 3)}",
                    ["Normal", "Warning", "Normal", "Critical", "Normal"][i],
                )

    def _build_building_row(self, name: str, zone: str, status: str):
        status_color = {
            "Normal": 0xFF00D4AA,
            "Warning": 0xFFFFAA00,
            "Critical": 0xFFFF4444,
        }.get(status, 0xFF808090)

        with ui.ZStack(height=40):
            ui.Rectangle(name="card")
            with ui.HStack(spacing=8):
                ui.Spacer(width=12)
                ui.Label(name, width=ui.Fraction(2))
                ui.Label(zone, name="unit", width=ui.Fraction(1))
                ui.Label(
                    status,
                    width=80,
                    style={"color": status_color},
                    alignment=ui.Alignment.RIGHT,
                )
                ui.Button(
                    "View",
                    name="secondary",
                    width=60,
                    height=28,
                    clicked_fn=lambda n=name: self._on_view_building(n),
                )
                ui.Spacer(width=12)

    # ── Callbacks ──────────────────────────────────────────────────

    def _on_province_changed(self, model, item):
        idx = model.get_item_value_model().get_value_as_int()
        self._selected_province_idx = idx
        province = VN_PROVINCES[idx]
        print(f"[Dashboard] Province changed to: {province['name']} ({province['id']})")
        self._refresh_data()

    def _on_refresh(self):
        print("[Dashboard] Refreshing data...")
        self._refresh_data()

    def _on_load_scene(self):
        province = VN_PROVINCES[self._selected_province_idx]
        print(f"[Dashboard] Loading building scene for {province['id']}...")
        # Delegate to USD utils to load the province scene
        try:
            from vn.digitaltwin.usd_utils import scene_builder
            scene_builder.load_province_scene(province["id"])
        except ImportError:
            print("[Dashboard] USD utils not available yet")

    def _on_run_simulation(self):
        print("[Dashboard] Starting simulation...")

    def _on_export_report(self):
        print("[Dashboard] Exporting report...")

    def _on_view_building(self, building_name: str):
        print(f"[Dashboard] Viewing building: {building_name}")

    def _refresh_data(self):
        """Fetch latest data from the data service."""
        try:
            from vn.digitaltwin.data import data_service
            province = VN_PROVINCES[self._selected_province_idx]
            data_service.request_province_data(province["id"])
        except ImportError:
            print("[Dashboard] Data service not available yet")

    def destroy(self):
        super().destroy()
