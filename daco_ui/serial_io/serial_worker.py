"""SerialWorker — QThread tabanlı seri port okuyucu.

UI thread'ini bloke etmeden pyserial üzerinden bayt akışı sağlar.
FrameParser'a baytları besler ve Qt sinyalleri üzerinden UI'yi günceller.
"""
from __future__ import annotations

import time
from typing import Optional

import serial
from PySide6.QtCore import QThread, Signal

from ..protocol.frames import StatusFrame
from ..protocol.parser import FrameParser
from ..serial_io.port_manager import list_ports


class SerialWorker(QThread):
    """Seri port okuma iş parçacığı.

    Sinyaller:
        frame_received(StatusFrame)   — yeni durum frame'i çözümlendi
        ack_received()                — STM'den ACK geldi
        connection_changed(bool)      — bağlantı kuruldu/kesildi
        error_occurred(str)           — hata mesajı
        parse_error(str)              — checksum/protokol hatası
        stats_updated(int, float)     — (toplam_paket, pps)
    """

    frame_received    = Signal(object)
    ack_received      = Signal()
    connection_changed = Signal(bool)
    error_occurred    = Signal(str)
    parse_error       = Signal(str)
    stats_updated     = Signal(int, float)

    _BAUD_DEFAULT   = 115200
    _READ_TIMEOUT   = 0.05    # saniye
    _STATS_INTERVAL = 1.0     # saniye

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._port: Optional[str] = None
        self._baud: int = self._BAUD_DEFAULT
        self._serial: Optional[serial.Serial] = None
        self._running: bool = False
        self._calib_mode: bool = False

        self._total_frames: int = 0
        self._frames_in_window: int = 0
        self._stats_ts: float = 0.0

        self._parser = FrameParser(
            on_status=self._on_raw_status,
            on_ack=self._on_raw_ack,
            on_error=self._on_parse_error,
            validate_checksum=True,
        )

    # ── Dışarıya açık API ─────────────────────────────────────────────────

    @staticmethod
    def available_ports() -> list[str]:
        return list_ports()

    def connect_port(self, port: str, baud: int = _BAUD_DEFAULT) -> None:
        """Portu aç ve okuma döngüsünü başlat."""
        self.disconnect_port()
        self._port = port
        self._baud = baud
        self._running = True
        self._calib_mode = False
        self._parser.reset()
        self.start()

    def disconnect_port(self) -> None:
        """Bağlantıyı kes ve thread'i durdur."""
        self._running = False
        if self._serial and self._serial.is_open:
            try:
                self._serial.close()
            except Exception:
                pass
        self.wait(2000)

    def set_calibration_mode(self, active: bool) -> None:
        """Kalibrasyon modunu ayarla (eksen decode davranışını değiştirir)."""
        self._calib_mode = active

    def write_frame(self, data: bytes) -> bool:
        """Komut frame'i gönder. Başarı durumunda True döner."""
        if self._serial and self._serial.is_open:
            try:
                self._serial.write(data)
                return True
            except serial.SerialException as e:
                self.error_occurred.emit(f"Yazma hatası: {e}")
        return False

    # ── QThread çalışma döngüsü ───────────────────────────────────────────

    def run(self) -> None:
        try:
            self._serial = serial.Serial(
                port=self._port,
                baudrate=self._baud,
                bytesize=serial.EIGHTBITS,
                parity=serial.PARITY_NONE,
                stopbits=serial.STOPBITS_ONE,
                timeout=self._READ_TIMEOUT,
            )
            self.connection_changed.emit(True)
            self._stats_ts = time.monotonic()
            self._total_frames = 0
            self._frames_in_window = 0

            while self._running:
                try:
                    data = self._serial.read(64)
                except serial.SerialException as e:
                    if self._running:
                        self.error_occurred.emit(f"Okuma hatası: {e}")
                    break

                if data:
                    self._parser.feed(data)

                now = time.monotonic()
                if now - self._stats_ts >= self._STATS_INTERVAL:
                    pps = self._frames_in_window / (now - self._stats_ts)
                    self.stats_updated.emit(self._total_frames, pps)
                    self._frames_in_window = 0
                    self._stats_ts = now

        except serial.SerialException as e:
            self.error_occurred.emit(f"Port açılamadı ({self._port}): {e}")
        finally:
            if self._serial and self._serial.is_open:
                self._serial.close()
            self.connection_changed.emit(False)

    # ── Parser geri çağrıları (iş parçacığında çalışır) ──────────────────

    def _on_raw_status(self, raw: bytes) -> None:
        frame = StatusFrame.from_bytes(raw, calib_mode=self._calib_mode)
        self._total_frames += 1
        self._frames_in_window += 1
        self.frame_received.emit(frame)

    def _on_raw_ack(self, raw: bytes) -> None:
        self.ack_received.emit()

    def _on_parse_error(self, msg: str) -> None:
        self.parse_error.emit(msg)
