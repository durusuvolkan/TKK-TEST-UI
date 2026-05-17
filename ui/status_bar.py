"""
status_bar.py — Bağlantı sağlığı, paket sayacı ve PPS gösterge çubuğu.
"""
from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtGui import QFont
from PySide6.QtWidgets import QWidget, QHBoxLayout, QLabel, QFrame

from daco_ui.protocol.frames import StatusFrame
from theme.ui_utils import theme_manager

_LED_COLORS = {
    "dark":  {"on": "#48BB78", "off": "#FC8181"},
    "light": {"on": "#2F855A", "off": "#C53030"},
}


class StatusBarWidget(QWidget):
    """Alt durum çubuğu: bağlantı LED, port, paket sayısı, PPS, RAW frame."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("statusBar")
        self.setFixedHeight(32)

        self._connected = False

        layout = QHBoxLayout(self)
        layout.setContentsMargins(12, 0, 12, 0)
        layout.setSpacing(14)

        self._led = QLabel("●")
        self._led.setObjectName("statusLed")
        layout.addWidget(self._led)

        self._lbl_conn = QLabel("Bağlantı yok")
        self._lbl_conn.setObjectName("statusLabel")
        layout.addWidget(self._lbl_conn)

        layout.addWidget(self._make_sep())

        layout.addWidget(QLabel("Port:"))
        self._lbl_port = QLabel("—")
        self._lbl_port.setObjectName("statusLabel")
        layout.addWidget(self._lbl_port)

        layout.addWidget(self._make_sep())

        layout.addWidget(QLabel("Paket:"))
        self._lbl_packets = QLabel("0")
        self._lbl_packets.setObjectName("statusValue")
        layout.addWidget(self._lbl_packets)

        layout.addWidget(self._make_sep())

        layout.addWidget(QLabel("PPS:"))
        self._lbl_pps = QLabel("0.0")
        self._lbl_pps.setObjectName("statusValue")
        layout.addWidget(self._lbl_pps)

        layout.addWidget(self._make_sep())

        layout.addWidget(QLabel("RAW:"))
        self._lbl_raw = QLabel("[ B5 -- -- -- -- -- -- -- -- -- ]")
        self._lbl_raw.setObjectName("statusValue")
        self._lbl_raw.setFont(QFont("Consolas", 10, QFont.Bold))
        layout.addWidget(self._lbl_raw)

        layout.addStretch()

        self._lbl_error = QLabel("")
        self._lbl_error.setObjectName("errorLabel")
        layout.addWidget(self._lbl_error)

        self._apply_theme(theme_manager.current)
        theme_manager.connect(self._apply_theme)

    def _apply_theme(self, theme: str) -> None:
        raw_color = "#00FFCC" if theme == "dark" else "#3182CE"
        self._lbl_raw.setStyleSheet(f"color: {raw_color};")
        self._update_led_style(theme)

    def _update_led_style(self, theme: str | None = None) -> None:
        t = theme if theme is not None else theme_manager.current
        colors = _LED_COLORS.get(t, _LED_COLORS["dark"])
        color = colors["on"] if self._connected else colors["off"]
        self._led.setStyleSheet(f"color: {color}; font-size: 14px;")

    def set_connected(self, connected: bool, port: str = "") -> None:
        self._connected = connected
        self._lbl_conn.setText("Bağlı" if connected else "Bağlantı yok")
        self._lbl_port.setText(port if connected else "—")
        self._update_led_style()

    def update_stats(self, total: int, pps: float) -> None:
        self._lbl_packets.setText(f"{total:,}")
        self._lbl_pps.setText(f"{pps:.1f}")

    def update_raw_packet(self, frame: StatusFrame) -> None:
        raw_hex = " ".join(f"{b:02X}" for b in frame.raw) if frame.raw else "—"
        self._lbl_raw.setText(f"[ {raw_hex} ]")

    def show_error(self, msg: str) -> None:
        self._lbl_error.setText(f"⚠ {msg}")
        self._lbl_error.setStyleSheet("color: #E74C3C;")

    def clear_error(self) -> None:
        self._lbl_error.setText("")

    @staticmethod
    def _make_sep() -> QFrame:
        sep = QFrame()
        sep.setFrameShape(QFrame.VLine)
        sep.setObjectName("statusSep")
        return sep
