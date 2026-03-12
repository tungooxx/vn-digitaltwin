"""
Planning Mode Panel - Urban planning and construction management.

Shows:
- Zoning overlay controls (residential, commercial, industrial, green)
- Construction phase timeline
- What-if scenario controls (new building, demolition, renovation)
- Impact analysis (traffic, shadow, wind, flood risk)
- Regulatory compliance checks (Vietnam building code)
"""

import omni.ui as ui


# Vietnam building regulation zones
VN_ZONE_TYPES = [
    {"code": "R1", "name": "Residential - Low Density", "color": 0xFF44AA44, "max_floors": 5},
    {"code": "R2", "name": "Residential - Medium Density", "color": 0xFF66CC44, "max_floors": 15},
    {"code": "R3", "name": "Residential - High Density", "color": 0xFF88EE44, "max_floors": 45},
    {"code": "C1", "name": "Commercial - Retail", "color": 0xFF4488CC, "max_floors": 10},
    {"code": "C2", "name": "Commercial - Office", "color": 0xFF2266AA, "max_floors": 40},
    {"code": "M1", "name": "Mixed-Use", "color": 0xFFCC8844, "max_floors": 35},
    {"code": "I1", "name": "Industrial - Light", "color": 0xFFAA6644, "max_floors": 4},
    {"code": "G1", "name": "Green Space / Park", "color": 0xFF22AA22, "max_floors": 0},
    {"code": "P1", "name": "Public / Government", "color": 0xFF8866CC, "max_floors": 20},
]

CONSTRUCTION_PHASES = [
    ("Site Preparation", 0, 10),
    ("Foundation", 10, 25),
    ("Structure", 25, 60),
    ("MEP Installation", 50, 75),
    ("Facade & Interior", 65, 90),
    ("Commissioning", 85, 100),
]


class PlanningPanel(ui.Window):
    """Urban planning and construction management panel."""

    def __init__(self, title: str, **kwargs):
        super().__init__(title, **kwargs)

        self._show_zoning = True
        self._show_shadows = False
        self._show_wind = False
        self._show_flood = False
        self._scenario_active = False

        self.frame.set_build_fn(self._build_ui)

    def _build_ui(self):
        with self.frame:
            with ui.ScrollingFrame(
                style={"Window": {"background_color": 0xFF1A1A2E}}
            ):
                with ui.VStack(spacing=10, height=0):
                    ui.Spacer(height=8)

                    # Header
                    with ui.HStack(height=40):
                        ui.Spacer(width=12)
                        ui.Label(
                            "Planning Mode",
                            style={"font_size": 20, "color": 0xFFE0E0FF},
                        )
                        ui.Spacer()
                        ui.Button(
                            "Exit Planning",
                            width=100,
                            height=28,
                            style={"background_color": 0xFF663333, "border_radius": 4},
                            clicked_fn=self._on_exit_planning,
                        )
                        ui.Spacer(width=12)

                    # ── Zoning Overlay ──
                    self._build_section("Zoning Overlay")
                    self._build_zoning_controls()

                    # ── What-If Scenario ──
                    self._build_section("What-If Scenario")
                    self._build_scenario_controls()

                    # ── Impact Analysis ──
                    self._build_section("Impact Analysis Layers")
                    self._build_impact_controls()

                    # ── Construction Timeline ──
                    self._build_section("Construction Phase Timeline")
                    self._build_timeline()

                    # ── Compliance ──
                    self._build_section("Regulatory Compliance (QCVN)")
                    self._build_compliance_section()

                    ui.Spacer(height=12)

    def _build_section(self, title: str):
        with ui.HStack(height=30):
            ui.Spacer(width=12)
            ui.Rectangle(width=3, height=20, style={"background_color": 0xFF0066CC})
            ui.Spacer(width=8)
            ui.Label(title, style={"font_size": 15, "color": 0xFFB0B0D0})

    # ── Zoning ─────────────────────────────────────────────────────

    def _build_zoning_controls(self):
        with ui.VStack(spacing=4):
            with ui.HStack(height=28):
                ui.Spacer(width=16)
                ui.Label("Show Zoning:", width=100, style={"font_size": 13})
                self._zoning_cb = ui.CheckBox(width=24, height=24)
                self._zoning_cb.model.set_value(True)
                self._zoning_cb.model.add_value_changed_fn(self._on_zoning_toggle)
                ui.Spacer()

            for zone in VN_ZONE_TYPES:
                with ui.HStack(height=22):
                    ui.Spacer(width=20)
                    ui.Rectangle(
                        width=12, height=12,
                        style={"background_color": zone["color"], "border_radius": 2},
                    )
                    ui.Spacer(width=8)
                    ui.Label(
                        f"[{zone['code']}] {zone['name']}",
                        style={"font_size": 11, "color": 0xFFD0D0E0},
                        width=ui.Fraction(1),
                    )
                    max_f = zone["max_floors"]
                    ui.Label(
                        f"Max {max_f}F" if max_f > 0 else "N/A",
                        width=60,
                        style={"font_size": 11, "color": 0xFF808090},
                        alignment=ui.Alignment.RIGHT,
                    )
                    ui.Spacer(width=12)

    # ── What-If Scenario ───────────────────────────────────────────

    def _build_scenario_controls(self):
        with ui.VStack(spacing=6):
            with ui.HStack(height=32):
                ui.Spacer(width=16)
                ui.Label("Scenario:", width=80, style={"font_size": 13})
                self._scenario_combo = ui.ComboBox(
                    0,
                    "New Construction",
                    "Building Renovation",
                    "Demolition & Rebuild",
                    "Density Increase",
                    "Green Retrofit",
                    width=ui.Fraction(1),
                    height=28,
                )
                ui.Spacer(width=12)

            # New building parameters
            with ui.VStack(spacing=4):
                self._param_slider("Floors", 1, 50, 20)
                self._param_slider("Footprint (m\u00b2)", 100, 10000, 2000)
                self._param_slider("Setback (m)", 0, 30, 6)
                self._param_slider("Green Ratio (%)", 0, 100, 30)

            with ui.HStack(height=36, spacing=8):
                ui.Spacer(width=16)
                ui.Button(
                    "Apply Scenario",
                    height=30,
                    style={"background_color": 0xFF0066CC, "border_radius": 4},
                    clicked_fn=self._on_apply_scenario,
                )
                ui.Button(
                    "Reset",
                    height=30,
                    width=80,
                    style={"background_color": 0xFF404060, "border_radius": 4},
                    clicked_fn=self._on_reset_scenario,
                )
                ui.Spacer(width=12)

    def _param_slider(self, label: str, min_val: int, max_val: int, default: int):
        with ui.HStack(height=26):
            ui.Spacer(width=20)
            ui.Label(label, width=130, style={"font_size": 12, "color": 0xFF808090})
            slider = ui.IntSlider(min=min_val, max=max_val, width=ui.Fraction(1), height=22)
            slider.model.set_value(default)
            ui.Spacer(width=12)

    # ── Impact Analysis ────────────────────────────────────────────

    def _build_impact_controls(self):
        layers = [
            ("Shadow Analysis", "Compute sun shadow cast on surrounding buildings"),
            ("Wind Flow", "CFD-based wind pattern impact at street level"),
            ("Traffic Impact", "Vehicle & pedestrian flow changes"),
            ("Flood Risk", "Storm drainage and flood plain impact"),
            ("Noise Propagation", "Construction and operational noise levels"),
        ]
        with ui.VStack(spacing=4):
            for name, tooltip in layers:
                with ui.HStack(height=26):
                    ui.Spacer(width=16)
                    cb = ui.CheckBox(width=22, height=22)
                    ui.Spacer(width=6)
                    ui.Label(
                        name,
                        style={"font_size": 12, "color": 0xFFD0D0E0},
                        tooltip=tooltip,
                    )
                    ui.Spacer()
                    ui.Button(
                        "Run",
                        width=50,
                        height=22,
                        style={"background_color": 0xFF404060, "border_radius": 3},
                        clicked_fn=lambda n=name: self._on_run_analysis(n),
                    )
                    ui.Spacer(width=12)

    # ── Construction Timeline ──────────────────────────────────────

    def _build_timeline(self):
        with ui.VStack(spacing=4):
            for phase_name, start_pct, end_pct in CONSTRUCTION_PHASES:
                with ui.HStack(height=24):
                    ui.Spacer(width=16)
                    ui.Label(
                        phase_name,
                        width=140,
                        style={"font_size": 11, "color": 0xFFD0D0E0},
                    )
                    # Simple progress bar
                    with ui.ZStack(width=ui.Fraction(1), height=14):
                        ui.Rectangle(
                            style={"background_color": 0xFF303050, "border_radius": 3},
                        )
                        with ui.HStack():
                            ui.Spacer(width=ui.Percent(start_pct))
                            ui.Rectangle(
                                width=ui.Percent(end_pct - start_pct),
                                style={"background_color": 0xFF0066CC, "border_radius": 3},
                            )
                    ui.Spacer(width=8)
                    ui.Label(
                        f"{start_pct}-{end_pct}%",
                        width=55,
                        style={"font_size": 10, "color": 0xFF808090},
                    )
                    ui.Spacer(width=12)

    # ── Compliance ─────────────────────────────────────────────────

    def _build_compliance_section(self):
        checks = [
            ("QCVN 03:2022 - Building Height", "PASS", 0xFF00D4AA),
            ("QCVN 06:2022 - Fire Safety", "PASS", 0xFF00D4AA),
            ("QCVN 09:2017 - Energy Efficiency", "WARNING", 0xFFFFAA00),
            ("QCVN 02:2022 - Structural Design", "PASS", 0xFF00D4AA),
            ("TCVN 9386:2012 - Seismic Design", "PASS", 0xFF00D4AA),
            ("Setback Requirement (6m min)", "PASS", 0xFF00D4AA),
            ("Green Space Ratio (>20%)", "FAIL", 0xFFFF4444),
            ("Parking Ratio (1:50 m\u00b2)", "PASS", 0xFF00D4AA),
        ]

        with ui.VStack(spacing=4):
            for check_name, result, color in checks:
                with ui.HStack(height=24):
                    ui.Spacer(width=16)
                    ui.Label(
                        result,
                        width=60,
                        style={"font_size": 11, "color": color},
                    )
                    ui.Label(
                        check_name,
                        style={"font_size": 12, "color": 0xFFD0D0E0},
                    )
                    ui.Spacer(width=12)

    # ── Callbacks ──

    def _on_zoning_toggle(self, model):
        self._show_zoning = model.get_value_as_bool()
        print(f"[Planning] Zoning overlay: {'ON' if self._show_zoning else 'OFF'}")

    def _on_apply_scenario(self):
        print("[Planning] Applying what-if scenario...")
        self._scenario_active = True

    def _on_reset_scenario(self):
        print("[Planning] Resetting scenario")
        self._scenario_active = False

    def _on_run_analysis(self, analysis_name: str):
        print(f"[Planning] Running analysis: {analysis_name}")

    def _on_exit_planning(self):
        self.visible = False

    def destroy(self):
        super().destroy()
