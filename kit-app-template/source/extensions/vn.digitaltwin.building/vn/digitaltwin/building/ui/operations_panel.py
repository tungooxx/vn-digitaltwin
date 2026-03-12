"""
Operations Monitor Panel - Real-time building operations view.

Shows:
- Energy consumption (real-time + daily/weekly trends)
- HVAC zone control (per-zone temperature, mode)
- Water usage and pressure
- Security camera feeds placeholder
- Alarm and incident log
"""

import omni.ui as ui
from datetime import datetime


class OperationsPanel(ui.Window):
    """Real-time operations monitoring panel."""

    def __init__(self, title: str, **kwargs):
        super().__init__(title, **kwargs)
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
                            "Operations Monitor",
                            style={"font_size": 20, "color": 0xFFE0E0FF},
                        )
                        ui.Spacer()
                        ui.Label(
                            "LIVE",
                            style={
                                "font_size": 12,
                                "color": 0xFF00FF88,
                                "background_color": 0xFF003322,
                            },
                            width=40,
                            alignment=ui.Alignment.CENTER,
                        )
                        ui.Spacer(width=12)

                    # ── Energy Section ──
                    self._build_section_header("Energy Consumption")
                    self._build_energy_section()

                    # ── HVAC Zones ──
                    self._build_section_header("HVAC Zone Control")
                    self._build_hvac_section()

                    # ── Water ──
                    self._build_section_header("Water Systems")
                    self._build_water_section()

                    # ── Incident Log ──
                    self._build_section_header("Recent Incidents")
                    self._build_incident_log()

                    ui.Spacer(height=12)

    def _build_section_header(self, title: str):
        with ui.HStack(height=30):
            ui.Spacer(width=12)
            ui.Rectangle(width=3, height=20, style={"background_color": 0xFF0066CC})
            ui.Spacer(width=8)
            ui.Label(title, style={"font_size": 15, "color": 0xFFB0B0D0})

    def _build_energy_section(self):
        with ui.VStack(spacing=4):
            # Current load
            with ui.HStack(height=60, spacing=8):
                ui.Spacer(width=12)
                self._metric_box("Current Load", "847", "kW", 0xFF00D4AA)
                self._metric_box("Peak Today", "1,230", "kW", 0xFFFFAA00)
                self._metric_box("Daily Total", "18.4", "MWh", 0xFF6688FF)
                self._metric_box("Solar Gen", "124", "kW", 0xFF44CC44)
                ui.Spacer(width=12)

            # Power distribution bar (simplified)
            with ui.HStack(height=30):
                ui.Spacer(width=16)
                ui.Label("Distribution:", width=90, style={"font_size": 12, "color": 0xFF808090})
                ui.Rectangle(
                    width=ui.Percent(40),
                    style={"background_color": 0xFF0066CC, "border_radius": 3},
                    tooltip="HVAC: 40%",
                )
                ui.Rectangle(
                    width=ui.Percent(25),
                    style={"background_color": 0xFF00AA66, "border_radius": 3},
                    tooltip="Lighting: 25%",
                )
                ui.Rectangle(
                    width=ui.Percent(20),
                    style={"background_color": 0xFFCC8800, "border_radius": 3},
                    tooltip="Equipment: 20%",
                )
                ui.Rectangle(
                    width=ui.Percent(15),
                    style={"background_color": 0xFF808090, "border_radius": 3},
                    tooltip="Other: 15%",
                )
                ui.Spacer(width=16)

    def _metric_box(self, label: str, value: str, unit: str, color: int):
        with ui.ZStack(width=ui.Fraction(1)):
            ui.Rectangle(style={"background_color": 0xFF252545, "border_radius": 6})
            with ui.VStack(spacing=2):
                ui.Spacer(height=4)
                with ui.HStack():
                    ui.Spacer(width=8)
                    ui.Label(label, style={"font_size": 10, "color": 0xFF808090})
                with ui.HStack():
                    ui.Spacer(width=8)
                    ui.Label(value, style={"font_size": 16, "color": color})
                    ui.Spacer(width=2)
                    ui.Label(unit, style={"font_size": 10, "color": 0xFF606070})
                ui.Spacer(height=4)

    def _build_hvac_section(self):
        zones = [
            ("Lobby (F1)", 24.5, 25.0, "Cooling", 0xFF00D4AA),
            ("Office (F2-F10)", 23.8, 24.0, "Cooling", 0xFF00D4AA),
            ("Residential (F11-F40)", 25.2, 25.0, "Cooling", 0xFFFFAA00),
            ("Penthouse (F41-F45)", 23.0, 23.0, "Auto", 0xFF00D4AA),
            ("Parking (B1-B3)", 28.1, 30.0, "Ventilation", 0xFF00D4AA),
        ]

        with ui.VStack(spacing=4):
            for name, current, setpoint, mode, color in zones:
                with ui.HStack(height=28):
                    ui.Spacer(width=16)
                    ui.Label(name, width=160, style={"font_size": 12, "color": 0xFFD0D0E0})
                    ui.Label(
                        f"{current}\u00b0C",
                        width=55,
                        style={"font_size": 12, "color": color},
                    )
                    ui.Label(
                        f"/ {setpoint}\u00b0C",
                        width=55,
                        style={"font_size": 11, "color": 0xFF606070},
                    )
                    ui.Label(
                        mode,
                        width=80,
                        style={"font_size": 11, "color": 0xFF6688FF},
                    )
                    ui.Spacer(width=12)

    def _build_water_section(self):
        with ui.VStack(spacing=4):
            with ui.HStack(height=60, spacing=8):
                ui.Spacer(width=12)
                self._metric_box("Usage Today", "245", "m\u00b3", 0xFF00D4AA)
                self._metric_box("Pressure", "4.2", "bar", 0xFF00D4AA)
                self._metric_box("Hot Water", "62", "\u00b0C", 0xFFFFAA00)
                self._metric_box("Recycled", "38", "m\u00b3", 0xFF44CC44)
                ui.Spacer(width=12)

    def _build_incident_log(self):
        incidents = [
            ("12:45", "HVAC zone F2 temp deviation +1.2\u00b0C", "warning"),
            ("11:30", "Elevator #3 taken offline for maintenance", "info"),
            ("09:15", "Water pressure drop in B2 - auto-resolved", "resolved"),
            ("08:00", "Morning shift handover completed", "info"),
            ("Yesterday", "Fire drill completed - all clear 4m12s", "resolved"),
        ]

        colors = {
            "warning": 0xFFFFAA00,
            "info": 0xFF6688FF,
            "resolved": 0xFF00D4AA,
            "critical": 0xFFFF4444,
        }

        with ui.VStack(spacing=4):
            for time, desc, severity in incidents:
                with ui.HStack(height=24):
                    ui.Spacer(width=16)
                    ui.Label(
                        time,
                        width=70,
                        style={"font_size": 11, "color": 0xFF808090},
                    )
                    ui.Rectangle(
                        width=6, height=6,
                        style={
                            "background_color": colors.get(severity, 0xFF808090),
                            "border_radius": 3,
                        },
                    )
                    ui.Spacer(width=6)
                    ui.Label(
                        desc,
                        style={"font_size": 12, "color": 0xFFD0D0E0},
                    )
                    ui.Spacer(width=12)

    def destroy(self):
        super().destroy()
