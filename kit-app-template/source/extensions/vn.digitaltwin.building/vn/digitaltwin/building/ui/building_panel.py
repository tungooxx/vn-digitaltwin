"""
Building Inspector Panel - Detailed view of a single building.

Shows:
- Building metadata (name, type, floors, year built, area)
- Floor selector with per-floor stats
- System status (HVAC, electrical, plumbing, fire safety)
- Sensor readings (temperature, humidity, CO2, noise)
- Maintenance schedule
"""

import omni.ui as ui


BUILDING_TYPES = [
    "Residential", "Commercial", "Industrial", "Mixed-Use",
    "Government", "Healthcare", "Education", "Cultural",
]

SYSTEM_STATUS = {
    "operational": {"color": 0xFF00D4AA, "icon": "[OK]"},
    "degraded": {"color": 0xFFFFAA00, "icon": "[!]"},
    "offline": {"color": 0xFFFF4444, "icon": "[X]"},
    "maintenance": {"color": 0xFF6688FF, "icon": "[M]"},
}


class BuildingPanel(ui.Window):
    """Detailed building inspector panel."""

    def __init__(self, title: str, **kwargs):
        super().__init__(title, **kwargs)

        self._selected_building = None
        self._selected_floor = 0

        self.frame.set_build_fn(self._build_ui)

    def _build_ui(self):
        with self.frame:
            with ui.ScrollingFrame(
                style={"Window": {"background_color": 0xFF1A1A2E}}
            ):
                with ui.VStack(spacing=10, height=0):
                    ui.Spacer(height=8)

                    # ── Building Header ──
                    with ui.HStack(height=50):
                        ui.Spacer(width=12)
                        with ui.VStack():
                            ui.Label(
                                "Building Inspector",
                                style={"font_size": 20, "color": 0xFFE0E0FF},
                            )
                            ui.Label(
                                "Select a building in the viewport or list",
                                style={"font_size": 12, "color": 0xFF808090},
                            )
                        ui.Spacer()

                    self._build_separator()

                    # ── Building Info ──
                    self._build_info_section()

                    self._build_separator()

                    # ── Floor Selector ──
                    self._build_floor_selector()

                    self._build_separator()

                    # ── Systems Status ──
                    self._build_systems_section()

                    self._build_separator()

                    # ── Sensor Readings ──
                    self._build_sensors_section()

                    self._build_separator()

                    # ── Maintenance ──
                    self._build_maintenance_section()

                    ui.Spacer(height=12)

    def _build_separator(self):
        with ui.HStack(height=1):
            ui.Spacer(width=12)
            ui.Rectangle(
                height=1,
                style={"background_color": 0xFF404060},
            )
            ui.Spacer(width=12)

    def _build_info_section(self):
        with ui.VStack(spacing=6):
            self._info_row("Name", "Vinhomes Central Park - Tower 1")
            self._info_row("Type", "Mixed-Use (Residential + Commercial)")
            self._info_row("Location", "Ho Chi Minh City, Binh Thanh District")
            self._info_row("Floors", "45 (3 basement)")
            self._info_row("Total Area", "68,500 m\u00b2")
            self._info_row("Year Built", "2016")
            self._info_row("Occupancy", "87%")

    def _info_row(self, label: str, value: str):
        with ui.HStack(height=22):
            ui.Spacer(width=16)
            ui.Label(
                label,
                width=120,
                style={"font_size": 13, "color": 0xFF808090},
            )
            ui.Label(
                value,
                width=ui.Fraction(1),
                style={"font_size": 13, "color": 0xFFD0D0E0},
            )
            ui.Spacer(width=12)

    def _build_floor_selector(self):
        with ui.VStack(spacing=6):
            with ui.HStack(height=26):
                ui.Spacer(width=12)
                ui.Label(
                    "Floor Selection",
                    style={"font_size": 15, "color": 0xFFB0B0D0},
                )
            with ui.HStack(height=32, spacing=4):
                ui.Spacer(width=12)
                ui.Label("Floor:", width=50)
                self._floor_slider = ui.IntSlider(
                    min=-3, max=45, step=1,
                    width=ui.Fraction(1),
                    height=28,
                )
                self._floor_slider.model.set_value(1)
                self._floor_slider.model.add_value_changed_fn(self._on_floor_changed)
                ui.Spacer(width=12)

            # Per-floor stats
            with ui.HStack(height=24, spacing=16):
                ui.Spacer(width=16)
                ui.Label("Area: 1,520 m\u00b2", style={"font_size": 12, "color": 0xFF808090})
                ui.Label("Units: 12", style={"font_size": 12, "color": 0xFF808090})
                ui.Label("Occupied: 10/12", style={"font_size": 12, "color": 0xFF00D4AA})

    def _build_systems_section(self):
        with ui.VStack(spacing=6):
            with ui.HStack(height=26):
                ui.Spacer(width=12)
                ui.Label(
                    "Building Systems",
                    style={"font_size": 15, "color": 0xFFB0B0D0},
                )

            self._system_row("HVAC", "operational", "24.5\u00b0C setpoint")
            self._system_row("Electrical", "operational", "Load: 72%")
            self._system_row("Plumbing", "degraded", "Pressure low in B2")
            self._system_row("Fire Safety", "operational", "All sensors OK")
            self._system_row("Elevators", "maintenance", "Car #3 servicing")
            self._system_row("Security", "operational", "All zones armed")

    def _system_row(self, name: str, status: str, detail: str):
        st = SYSTEM_STATUS.get(status, SYSTEM_STATUS["operational"])
        with ui.HStack(height=26):
            ui.Spacer(width=16)
            ui.Label(st["icon"], width=30, style={"color": st["color"], "font_size": 12})
            ui.Label(name, width=100, style={"font_size": 13, "color": 0xFFD0D0E0})
            ui.Label(
                status.capitalize(),
                width=90,
                style={"font_size": 12, "color": st["color"]},
            )
            ui.Label(detail, style={"font_size": 12, "color": 0xFF808090})
            ui.Spacer(width=12)

    def _build_sensors_section(self):
        with ui.VStack(spacing=6):
            with ui.HStack(height=26):
                ui.Spacer(width=12)
                ui.Label(
                    "Sensor Readings (Floor 1)",
                    style={"font_size": 15, "color": 0xFFB0B0D0},
                )

            self._sensor_row("Temperature", "25.3", "\u00b0C", 0xFF00D4AA)
            self._sensor_row("Humidity", "68", "%", 0xFFFFAA00)
            self._sensor_row("CO2", "420", "ppm", 0xFF00D4AA)
            self._sensor_row("Noise Level", "42", "dB", 0xFF00D4AA)
            self._sensor_row("Light", "350", "lux", 0xFF00D4AA)
            self._sensor_row("PM2.5", "18", "\u00b5g/m\u00b3", 0xFF00D4AA)

    def _sensor_row(self, name: str, value: str, unit: str, color: int):
        with ui.HStack(height=24):
            ui.Spacer(width=16)
            ui.Label(name, width=120, style={"font_size": 13, "color": 0xFF808090})
            ui.Label(value, width=60, style={"font_size": 14, "color": color})
            ui.Label(unit, style={"font_size": 12, "color": 0xFF606070})
            ui.Spacer(width=12)

    def _build_maintenance_section(self):
        with ui.VStack(spacing=6):
            with ui.HStack(height=26):
                ui.Spacer(width=12)
                ui.Label(
                    "Upcoming Maintenance",
                    style={"font_size": 15, "color": 0xFFB0B0D0},
                )

            self._maintenance_row("HVAC Filter Replace", "2026-03-15", "Scheduled")
            self._maintenance_row("Elevator #3 Service", "2026-03-12", "In Progress")
            self._maintenance_row("Fire Alarm Test", "2026-03-20", "Scheduled")
            self._maintenance_row("Generator Inspection", "2026-04-01", "Planned")

    def _maintenance_row(self, task: str, date: str, status: str):
        color = {
            "Scheduled": 0xFF6688FF,
            "In Progress": 0xFFFFAA00,
            "Planned": 0xFF808090,
        }.get(status, 0xFF808090)

        with ui.HStack(height=24):
            ui.Spacer(width=16)
            ui.Label(task, width=ui.Fraction(2), style={"font_size": 12, "color": 0xFFD0D0E0})
            ui.Label(date, width=90, style={"font_size": 12, "color": 0xFF808090})
            ui.Label(status, width=80, style={"font_size": 12, "color": color})
            ui.Spacer(width=12)

    # ── Callbacks ──

    def _on_floor_changed(self, model):
        floor = model.get_value_as_int()
        self._selected_floor = floor
        print(f"[BuildingPanel] Floor selected: {floor}")

    def set_building(self, building_data: dict):
        """Called externally to update the panel with new building data."""
        self._selected_building = building_data
        self.frame.rebuild()

    def destroy(self):
        super().destroy()
