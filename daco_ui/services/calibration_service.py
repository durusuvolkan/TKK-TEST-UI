"""Kalibrasyon durum makinesi — CAN haberleşme üzerinden çalışır.

Adımlar:
  IDLE → START_SENT → CAPTURE_MID → CAPTURE_XMIN → CAPTURE_XMAX
       → CAPTURE_YMIN → CAPTURE_YMAX → DONE
"""
from __future__ import annotations

from enum import auto, Enum

from PySide6.QtCore import QObject, QTimer, Signal

from ..protocol.frames import StatusFrame
from ..can_io.can_worker import CanWorker


class CalibState(Enum):
    IDLE         = auto()
    START_SENT   = auto()
    CAPTURE_MID  = auto()
    CAPTURE_XMIN = auto()
    CAPTURE_XMAX = auto()
    CAPTURE_YMIN = auto()
    CAPTURE_YMAX = auto()
    DONE         = auto()
    CANCELLED    = auto()


class CalibrationService(QObject):
    """CAN üzerinden kalibrasyon akışını yönetir.

    Sinyaller:
        state_changed(CalibState)        — durum geçişi
        live_xy(int, int)                — canlı ham X/Y
        calibration_done()               — kalibrasyon başarıyla tamamlandı
        calibration_error(str)           — hata
    """

    state_changed     = Signal(object)
    live_xy           = Signal(int, int)
    calibration_done  = Signal()
    calibration_error = Signal(str)

    _ACK_TIMEOUT_MS = 3000

    def __init__(self, can_worker: CanWorker, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._can = can_worker
        self._state = CalibState.IDLE

        self._x_mid = 0
        self._y_mid = 0
        self._x_min = 0
        self._x_max = 0
        self._y_min = 0
        self._y_max = 0

        self._ack_timer = QTimer(self)
        self._ack_timer.setSingleShot(True)
        self._ack_timer.timeout.connect(self._on_ack_timeout)

        self._can.ack_received.connect(self._on_ack)
        self._can.error_occurred.connect(self._on_can_error)

    # ── Özellikler ────────────────────────────────────────────────────────

    @property
    def state(self) -> CalibState:
        return self._state

    @property
    def is_active(self) -> bool:
        return self._state not in (CalibState.IDLE, CalibState.DONE, CalibState.CANCELLED)

    # ── Dışarıya açık API ─────────────────────────────────────────────────

    def start(self) -> None:
        """Kalibrasyonu başlat — CAN üzerinden CALIBRATION_START gönderir."""
        if self._state != CalibState.IDLE:
            return
        if not self._can.is_connected:
            self.calibration_error.emit("CAN bus bağlı değil")
            return
        self._reset_values()
        self._set_state(CalibState.START_SENT)
        if self._can.send_calibration_start():
            self._ack_timer.start(self._ACK_TIMEOUT_MS)
        else:
            self._set_state(CalibState.IDLE)
            self.calibration_error.emit("Kalibrasyon başlatma komutu gönderilemedi")

    def capture_mid(self) -> None:
        """Mevcut X/Y değerini orta nokta olarak kaydet."""
        if self._state != CalibState.CAPTURE_MID:
            return
        self._set_state(CalibState.CAPTURE_XMIN)

    def capture_xmin(self) -> None:
        if self._state != CalibState.CAPTURE_XMIN:
            return
        self._set_state(CalibState.CAPTURE_XMAX)

    def capture_xmax(self) -> None:
        if self._state != CalibState.CAPTURE_XMAX:
            return
        if not self._can.send_xcalib_write(self._x_max, self._x_min, self._x_mid):
            self.calibration_error.emit("X kalibrasyon verisi gönderilemedi")
            return
        self._set_state(CalibState.CAPTURE_YMIN)

    def capture_ymin(self) -> None:
        if self._state != CalibState.CAPTURE_YMIN:
            return
        self._set_state(CalibState.CAPTURE_YMAX)

    def capture_ymax(self) -> None:
        if self._state != CalibState.CAPTURE_YMAX:
            return
        if not self._can.send_ycalib_write(self._y_max, self._y_min, self._y_mid):
            self.calibration_error.emit("Y kalibrasyon verisi gönderilemedi")
            return
        self._can.send_refresh_config()
        self._set_state(CalibState.DONE)
        self.calibration_done.emit()

    def cancel(self) -> None:
        """Kalibrasyonu iptal et."""
        if self._state in (CalibState.IDLE, CalibState.DONE, CalibState.CANCELLED):
            return
        self._ack_timer.stop()
        self._set_state(CalibState.CANCELLED)
        self._set_state(CalibState.IDLE)

    def on_frame(self, frame: StatusFrame) -> None:
        """Her yeni frame'de çağrılır (RS422 üzerinden gelen durum verisi)."""
        if not self.is_active:
            return

        x, y = frame.x_raw, frame.y_raw
        self.live_xy.emit(x, y)

        if self._state == CalibState.CAPTURE_MID:
            self._x_mid = x
            self._y_mid = y
        elif self._state == CalibState.CAPTURE_XMIN:
            self._x_min = min(self._x_min, x) if self._x_min != 0 else x
        elif self._state == CalibState.CAPTURE_XMAX:
            self._x_max = max(self._x_max, x)
        elif self._state == CalibState.CAPTURE_YMIN:
            self._y_min = min(self._y_min, y) if self._y_min != 0 else y
        elif self._state == CalibState.CAPTURE_YMAX:
            self._y_max = max(self._y_max, y)

    # ── İç yardımcılar ───────────────────────────────────────────────────

    def _set_state(self, s: CalibState) -> None:
        self._state = s
        self.state_changed.emit(s)

    def _reset_values(self) -> None:
        self._x_mid = self._y_mid = 0
        self._x_min = self._y_min = 0
        self._x_max = self._y_max = 0

    def _on_ack(self, cmd: int) -> None:
        from ..protocol.constants import Command
        if cmd == int(Command.CALIBRATION_START) and self._state == CalibState.START_SENT:
            self._ack_timer.stop()
            self._set_state(CalibState.CAPTURE_MID)

    def _on_ack_timeout(self) -> None:
        if self._state == CalibState.START_SENT:
            self._set_state(CalibState.IDLE)
            self.calibration_error.emit("CAN ACK zaman aşımı — cihaz yanıt vermedi")

    def _on_can_error(self, msg: str) -> None:
        if self.is_active:
            self.calibration_error.emit(f"CAN hatası: {msg}")
