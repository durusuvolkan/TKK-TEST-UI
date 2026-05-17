"""
main_window.py — Ana pencere koordinatörü.
Tüm alt widget'ları birleştirir, servis katmanıyla bağlar.
"""
from __future__ import annotations

import csv
import json
import time
from pathlib import Path

from PySide6.QtCore import Qt, QTimer, Slot
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QFrame,
    QSizePolicy, QSplitter, QApplication,
)

from daco_ui.protocol.frames import StatusFrame
from daco_ui.serial_io.serial_worker import SerialWorker
from daco_ui.can_io.can_worker import CanWorker
from daco_ui.services.calibration_service import CalibrationService

from ui.toolbar_widget import ToolbarWidget
from ui.joystick_widget import JoystickWidget
from ui.switch_widget import SwitchWidget
from ui.status_bar import StatusBarWidget
from ui.widgets.digital_inputs_panel import DigitalInputsPanel
from ui.widgets.analog_inputs_panel import AnalogInputsPanel
from ui.widgets.calibration_panel import CalibrationPanel

_CFG_PATH = Path(__file__).parent.parent / "config.json"


def _load_config() -> dict:
    try:
        with open(_CFG_PATH, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}


class MainWindow(QWidget):
    """Merkezi dashboard widget'ı. FramelessWindow tarafından sarılır."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._cfg          = _load_config()
        self._connected    = False
        self._recording    = False
        self._csv_file     = None
        self._csv_writer   = None
        self._current_port = ""
        self._data_flowing = False
        self._last_frame_ts = 0.0

        # ── Servisler ─────────────────────────────────────────────────────
        self._worker     = SerialWorker(self)
        self._can_worker = CanWorker(self)
        self._cal_svc    = CalibrationService(self._can_worker, self)

        # Kalibrasyon başlayınca worker'ı kalibrasyon moduna al
        self._cal_svc.state_changed.connect(self._on_calib_state)

        # ── Veri akışı kontrol timer'ı ────────────────────────────────────
        self._flow_timer = QTimer(self)
        self._flow_timer.setInterval(2000)
        self._flow_timer.timeout.connect(self._check_data_flow)

        self._setup_ui()
        self._connect_signals()

    # ── UI kurulumu ────────────────────────────────────────────────────────

    def _setup_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        cfg_d = self._cfg.get("display", {})
        trail_len = cfg_d.get("joystick_trail_length", 50)

        # Toolbar
        self._toolbar = ToolbarWidget(self)
        root.addWidget(self._toolbar)
        root.addWidget(self._h_rule())

        # ── İçerik alanı ──────────────────────────────────────────────────
        splitter = QSplitter(Qt.Horizontal)
        splitter.setChildrenCollapsible(False)

        # Sol panel: Joystick + Analog (joystick genişletildi)
        left = QWidget()
        left_lay = QVBoxLayout(left)
        left_lay.setContentsMargins(4, 4, 4, 4)
        left_lay.setSpacing(6)

        self._joystick = JoystickWidget(trail_length=trail_len)
        left_lay.addWidget(self._joystick, 5)

        self._analog = AnalogInputsPanel()
        left_lay.addWidget(self._analog, 1)

        splitter.addWidget(left)

        # Orta panel: Switch göstergeleri + Dijital Girişler
        mid = QWidget()
        mid_lay = QVBoxLayout(mid)
        mid_lay.setContentsMargins(4, 2, 4, 2)
        mid_lay.setSpacing(2)
        self._switches = SwitchWidget()
        mid_lay.addWidget(self._switches, 3)

        self._digital = DigitalInputsPanel()
        mid_lay.addWidget(self._digital, 2)

        splitter.addWidget(mid)

        # Sağ panel: Kalibrasyon (CAN)
        self._calib_panel = CalibrationPanel(self._can_worker, self._cal_svc)
        splitter.addWidget(self._calib_panel)

        splitter.setStretchFactor(0, 4)
        splitter.setStretchFactor(1, 3)
        splitter.setStretchFactor(2, 3)

        root.addWidget(splitter, 1)
        root.addWidget(self._h_rule())

        # Status bar
        self._status_bar = StatusBarWidget(self)
        root.addWidget(self._status_bar)

        QApplication.instance().aboutToQuit.connect(self._cleanup)

    # ── Sinyal bağlantıları ────────────────────────────────────────────────

    def _connect_signals(self) -> None:
        self._toolbar.connect_requested.connect(self._on_connect)
        self._toolbar.disconnect_requested.connect(self._on_disconnect)
        self._toolbar.record_toggled.connect(self._on_record_toggle)

        self._worker.frame_received.connect(self._on_frame)
        self._worker.connection_changed.connect(self._on_connection_changed)
        self._worker.error_occurred.connect(self._on_error)
        self._worker.parse_error.connect(self._on_parse_error)
        self._worker.stats_updated.connect(self._on_stats)

    # ── Slotlar ────────────────────────────────────────────────────────────

    @Slot(str, int)
    def _on_connect(self, port: str, baud: int) -> None:
        self._current_port = port
        self._worker.connect_port(port, baud)
        self._status_bar.clear_error()

    @Slot()
    def _on_disconnect(self) -> None:
        self._worker.disconnect_port()
        self._stop_recording()

    @Slot(object)
    def _on_frame(self, frame: StatusFrame) -> None:
        self._joystick.update_frame(frame)
        self._switches.update_frame(frame)
        self._analog.update_frame(frame)
        self._digital.update_frame(frame)
        self._status_bar.update_raw_packet(frame)
        self._cal_svc.on_frame(frame)

        self._last_frame_ts = time.monotonic()
        if not self._data_flowing:
            self._data_flowing = True
            self._toolbar.set_data_flowing(True)

        if self._recording and self._csv_writer:
            self._csv_writer.writerow(frame.to_csv_row().split(","))

    @Slot(bool)
    def _on_connection_changed(self, connected: bool) -> None:
        self._connected = connected
        self._toolbar.set_connected(connected)
        self._status_bar.set_connected(connected, self._current_port)
        if connected:
            self._data_flowing = False
            self._last_frame_ts = time.monotonic()
            self._flow_timer.start()
        else:
            self._flow_timer.stop()
            self._data_flowing = False
            self._toolbar.set_data_flowing(False)
            self._stop_recording()
            self._toolbar.set_recording(False)

    @Slot()
    def _check_data_flow(self) -> None:
        if not self._connected:
            return
        elapsed = time.monotonic() - self._last_frame_ts
        if elapsed >= 2.0 and self._data_flowing:
            self._data_flowing = False
            self._toolbar.set_data_flowing(False)
            self._status_bar.show_error("Veri akışı durdu (>2s)")
        elif elapsed < 2.0 and not self._data_flowing:
            self._data_flowing = True
            self._toolbar.set_data_flowing(True)
            self._status_bar.clear_error()

    @Slot(str)
    def _on_error(self, msg: str) -> None:
        self._status_bar.show_error(msg)

    @Slot(str)
    def _on_parse_error(self, msg: str) -> None:
        self._status_bar.show_error(f"[Parser] {msg}")

    @Slot(int, float)
    def _on_stats(self, total: int, pps: float) -> None:
        self._status_bar.update_stats(total, pps)

    @Slot(bool)
    def _on_record_toggle(self, start: bool) -> None:
        if start:
            self._start_recording()
        else:
            self._stop_recording()
        self._toolbar.set_recording(self._recording)

    @Slot(object)
    def _on_calib_state(self, state) -> None:
        from daco_ui.services.calibration_service import CalibState
        is_calib = state in (
            CalibState.START_SENT, CalibState.CAPTURE_MID,
            CalibState.CAPTURE_XMIN, CalibState.CAPTURE_XMAX,
            CalibState.CAPTURE_YMIN, CalibState.CAPTURE_YMAX,
        )
        self._worker.set_calibration_mode(is_calib)

    # ── Kayıt ──────────────────────────────────────────────────────────────

    def _start_recording(self) -> None:
        cfg_rec  = self._cfg.get("recording", {})
        out_dir  = Path(cfg_rec.get("output_dir", "recordings"))
        out_dir.mkdir(parents=True, exist_ok=True)
        ts       = time.strftime("%Y%m%d_%H%M%S")
        file_path = out_dir / f"daco_{ts}.csv"
        try:
            self._csv_file   = open(file_path, "w", newline="", encoding="utf-8")
            self._csv_writer = csv.writer(self._csv_file)
            self._csv_writer.writerow(StatusFrame.csv_header().split(","))
            self._recording  = True
        except OSError:
            self._status_bar.show_error("Kayıt başlatılamadı")

    def _stop_recording(self) -> None:
        self._recording = False
        if self._csv_file:
            try:
                self._csv_file.close()
            except Exception:
                pass
        self._csv_file   = None
        self._csv_writer = None

    # ── Kapatma ────────────────────────────────────────────────────────────

    @Slot()
    def _cleanup(self) -> None:
        self._can_worker.disconnect_bus()
        self._worker.disconnect_port()
        self._worker.wait(1000)
        self._stop_recording()

    # ── Yardımcılar ────────────────────────────────────────────────────────

    @staticmethod
    def _h_rule() -> QFrame:
        line = QFrame()
        line.setFrameShape(QFrame.HLine)
        line.setObjectName("hRule")
        return line
