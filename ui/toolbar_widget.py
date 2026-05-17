"""
toolbar_widget.py — Port seçimi, bağlan/kes, kaydet kontrolleri.
"""
from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import (
    QWidget, QHBoxLayout, QLabel, QPushButton,
    QComboBox, QFrame,
)

from daco_ui.serial_io.port_manager import list_ports

_ROOT_DIR = Path(__file__).resolve().parent.parent


class ToolbarWidget(QWidget):
    """Üst araç çubuğu: logo | boşluk | port, baud, bağlan, kaydet, tema."""

    connect_requested    = Signal(str, int)
    disconnect_requested = Signal()
    record_toggled       = Signal(bool)

    _BAUD_OPTIONS = ["9600", "19200", "38400", "57600", "115200"]

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("toolbarWidget")
        self.setFixedHeight(60)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(14, 6, 14, 6)
        layout.setSpacing(12)

        # ── LOGO (en sol) ───────────────────────────────────────────────────
        logo_path = _ROOT_DIR / "assets" / "emgeLogo.png"
        if logo_path.exists():
            logo_lbl = QLabel()
            pix = QPixmap(str(logo_path)).scaledToHeight(42, Qt.SmoothTransformation)
            logo_lbl.setPixmap(pix)
            logo_lbl.setMinimumWidth(pix.width())
            layout.addWidget(logo_lbl)

        # Boşluk — kontrolleri sağa iter
        layout.addStretch()

        # ── PORT ────────────────────────────────────────────────────────────
        lbl_port = QLabel("PORT:")
        lbl_port.setObjectName("toolbarLabel")
        layout.addWidget(lbl_port)

        self._port_combo = QComboBox()
        self._port_combo.setObjectName("portCombo")
        self._port_combo.setMinimumWidth(110)
        self._refresh_ports()
        layout.addWidget(self._port_combo)

        btn_refresh = QPushButton("↺")
        btn_refresh.setObjectName("iconBtn")
        btn_refresh.setFixedSize(36, 36)
        btn_refresh.setToolTip("Portları Yenile")
        btn_refresh.clicked.connect(self._refresh_ports)
        layout.addWidget(btn_refresh)

        # ── BAUD ────────────────────────────────────────────────────────────
        lbl_baud = QLabel("BAUD:")
        lbl_baud.setObjectName("toolbarLabel")
        layout.addWidget(lbl_baud)

        self._baud_combo = QComboBox()
        self._baud_combo.setObjectName("baudCombo")
        self._baud_combo.addItems(self._BAUD_OPTIONS)
        self._baud_combo.setCurrentText("115200")
        self._baud_combo.setMinimumWidth(85)
        layout.addWidget(self._baud_combo)

        layout.addWidget(self._sep())

        # ── BAĞLAN ──────────────────────────────────────────────────────────
        self._btn_connect = QPushButton("BAĞLAN")
        self._btn_connect.setObjectName("connectBtn")
        self._btn_connect.setCheckable(True)
        self._btn_connect.setMinimumWidth(130)
        self._btn_connect.clicked.connect(self._on_connect_clicked)
        layout.addWidget(self._btn_connect)

        # ── KAYDET ──────────────────────────────────────────────────────────
        self._btn_record = QPushButton("● KAYDET")
        self._btn_record.setObjectName("recordBtn")
        self._btn_record.setCheckable(True)
        self._btn_record.setEnabled(False)
        self._btn_record.setMinimumWidth(110)
        self._btn_record.clicked.connect(self._on_record_clicked)
        layout.addWidget(self._btn_record)

        layout.addWidget(self._sep())

        # ── TEMA GEÇİŞİ ─────────────────────────────────────────────────────
        self._btn_theme = QPushButton("☀")
        self._btn_theme.setObjectName("themeBtn")
        self._btn_theme.setFixedSize(54, 48)
        self._btn_theme.setToolTip("Açık / Koyu Tema Geçişi")
        self._btn_theme.setStyleSheet("font-size: 24px;")
        self._btn_theme.clicked.connect(self._on_theme_toggle)
        layout.addWidget(self._btn_theme)

        # Otomatik port yenileme (3 saniyede bir, bağlı değilken)
        self._port_timer = QTimer(self)
        self._port_timer.setInterval(3000)
        self._port_timer.timeout.connect(self._refresh_ports)
        self._port_timer.start()

    # ── Slotlar ───────────────────────────────────────────────────────────

    def _on_connect_clicked(self) -> None:
        if self._btn_connect.isChecked():
            self._btn_connect.setText("BAĞLANTIYI KES")
            port = self._port_combo.currentText().strip()
            baud = int(self._baud_combo.currentText())
            if port and not port.startswith("—"):
                self.connect_requested.emit(port, baud)
            else:
                self._btn_connect.setChecked(False)
                self._btn_connect.setText("BAĞLAN")
        else:
            self._btn_connect.setText("BAĞLAN")
            self.disconnect_requested.emit()

    def _on_record_clicked(self) -> None:
        self.record_toggled.emit(self._btn_record.isChecked())

    def _on_theme_toggle(self) -> None:
        from theme.ui_utils import theme_manager
        theme_manager.toggle()
        self._btn_theme.setText("🌙" if theme_manager.current == "light" else "☀")

    def _refresh_ports(self) -> None:
        current = self._port_combo.currentText()
        ports   = list_ports()
        self._port_combo.blockSignals(True)
        self._port_combo.clear()
        self._port_combo.addItems(ports if ports else ["— Port bulunamadı —"])
        idx = self._port_combo.findText(current)
        if idx >= 0:
            self._port_combo.setCurrentIndex(idx)
        self._port_combo.blockSignals(False)

    # ── Dış API ───────────────────────────────────────────────────────────

    def set_connected(self, connected: bool) -> None:
        self._btn_connect.blockSignals(True)
        self._btn_connect.setChecked(connected)
        self._btn_connect.setText("BAĞLANTIYI KES" if connected else "BAĞLAN")
        if connected:
            self._port_timer.stop()
        else:
            self._btn_record.setEnabled(False)
            self._btn_record.setChecked(False)
            self._btn_record.setText("● KAYDET")
            self._port_timer.start()
        self._btn_connect.blockSignals(False)

    def set_data_flowing(self, flowing: bool) -> None:
        if self._btn_connect.isChecked() and flowing:
            self._btn_record.setEnabled(True)
        else:
            self._btn_record.setEnabled(False)
            if not flowing and self._btn_record.isChecked():
                self._btn_record.setChecked(False)
                self._btn_record.setText("● KAYDET")
                self.record_toggled.emit(False)

    def set_recording(self, recording: bool) -> None:
        self._btn_record.blockSignals(True)
        self._btn_record.setChecked(recording)
        self._btn_record.setText("■ DURDUR" if recording else "● KAYDET")
        self._btn_record.blockSignals(False)

    @staticmethod
    def _sep() -> QFrame:
        line = QFrame()
        line.setFrameShape(QFrame.VLine)
        line.setObjectName("separator")
        return line
