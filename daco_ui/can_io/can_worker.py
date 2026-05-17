"""CanWorker — python-can tabanlı CAN haberleşme iş parçacığı.

Kalibrasyon komutlarını CAN bus üzerinden gönderir ve ACK bekler.
STM tarafında komut frame yapısı (8 bayt CAN payload):
    [cmd, d1, d2, d3, d4, d5, d6, checksum]

Header (0xA5) CAN'da gerekmez çünkü Arbitration ID zaten adresleme sağlar.
Checksum: command_checksum(payload[0:7])
"""
from __future__ import annotations

import time
import warnings
from typing import Optional

from PySide6.QtCore import QThread, Signal, QMutex, QMutexLocker

with warnings.catch_warnings():
    warnings.filterwarnings("ignore", message=".*uptime.*")
    try:
        import can
        CAN_AVAILABLE = True
    except ImportError:
        CAN_AVAILABLE = False

from ..protocol.checksum import command_checksum
from ..protocol.constants import Command


# CAN frame payload: 8 bayt [cmd, d1..d6, checksum]
CAN_PAYLOAD_SIZE = 8


def _build_can_payload(cmd: int, data: bytes = b"") -> bytes:
    """CAN payload oluşturur: cmd + 6 veri baytı + checksum."""
    d = (data + b"\x00" * 6)[:6]
    body = bytes([cmd]) + d
    cs = command_checksum(body)
    return body + bytes([cs])


def list_can_interfaces() -> list[str]:
    """Sistemdeki mevcut CAN arayüzlerini listeler."""
    if not CAN_AVAILABLE:
        return []
    interfaces = ["pcan", "kvaser", "ixxat", "vector", "socketcan", "virtual"]
    return interfaces


def list_can_channels(interface: str) -> list[str]:
    """Belirli bir arayüz için mevcut kanalları listeler."""
    if interface == "pcan":
        return ["PCAN_USBBUS1", "PCAN_USBBUS2", "PCAN_PCIBUS1"]
    elif interface == "kvaser":
        return ["0", "1"]
    elif interface == "ixxat":
        return ["0", "1"]
    elif interface == "vector":
        return ["0", "1"]
    elif interface == "socketcan":
        return ["can0", "can1", "vcan0"]
    elif interface == "virtual":
        return ["virtual"]
    return ["0"]


class CanWorker(QThread):
    """CAN bus üzerinden komut gönderme ve ACK alma iş parçacığı.

    Sinyaller:
        connected(bool)       — bağlantı durumu değişti
        ack_received(int)     — ACK alındı (komut kodu)
        data_received(bytes)  — STM'den veri mesajı alındı
        error_occurred(str)   — hata mesajı
    """

    connected      = Signal(bool)
    ack_received   = Signal(int)
    data_received  = Signal(bytes)
    error_occurred = Signal(str)

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._bus: Optional[object] = None
        self._running = False
        self._mutex = QMutex()

        # CAN parametreleri (bağlantı öncesinde set edilmeli)
        self._interface: str = "pcan"
        self._channel: str = "PCAN_USBBUS1"
        self._bitrate: int = 500000
        self._tx_id: int = 0x100
        self._rx_id: int = 0x101

    # ── Özellikler ────────────────────────────────────────────────────────

    @property
    def is_connected(self) -> bool:
        return self._bus is not None

    @property
    def tx_id(self) -> int:
        return self._tx_id

    @property
    def rx_id(self) -> int:
        return self._rx_id

    # ── Bağlantı ─────────────────────────────────────────────────────────

    def configure(self, interface: str, channel: str, bitrate: int,
                  tx_id: int = 0x100, rx_id: int = 0x101) -> None:
        """CAN parametrelerini ayarla."""
        self._interface = interface
        self._channel = channel
        self._bitrate = bitrate
        self._tx_id = tx_id
        self._rx_id = rx_id

    def connect_bus(self) -> bool:
        """CAN bus'a bağlan."""
        if not CAN_AVAILABLE:
            self.error_occurred.emit("python-can kütüphanesi kurulu değil")
            return False

        try:
            self._bus = can.interface.Bus(
                interface=self._interface,
                channel=self._channel,
                bitrate=self._bitrate,
            )
            self._running = True
            self.start()
            self.connected.emit(True)
            return True
        except Exception as e:
            self._bus = None
            self.error_occurred.emit(f"CAN bağlantı hatası: {e}")
            return False

    def disconnect_bus(self) -> None:
        """CAN bus bağlantısını kes."""
        self._running = False
        if self.isRunning():
            self.wait(2000)
        if self._bus:
            try:
                self._bus.shutdown()
            except Exception:
                pass
            self._bus = None
        self.connected.emit(False)

    # ── Komut gönderme ───────────────────────────────────────────────────

    def send_command(self, cmd: int, data: bytes = b"") -> bool:
        """CAN üzerinden komut gönder."""
        if not self._bus:
            self.error_occurred.emit("CAN bus bağlı değil")
            return False

        payload = _build_can_payload(cmd, data)
        try:
            msg = can.Message(
                arbitration_id=self._tx_id,
                data=payload,
                is_extended_id=False,
            )
            self._bus.send(msg, timeout=0.5)
            return True
        except Exception as e:
            self.error_occurred.emit(f"CAN gönderim hatası: {e}")
            return False

    def send_calibration_start(self) -> bool:
        return self.send_command(Command.CALIBRATION_START)

    def send_xcalib_write(self, x_max: int, x_min: int, x_mid: int) -> bool:
        import struct
        data = struct.pack(">HHH", x_max, x_min, x_mid)
        return self.send_command(Command.XCALIB_WRITE, data)

    def send_ycalib_write(self, y_max: int, y_min: int, y_mid: int) -> bool:
        import struct
        data = struct.pack(">HHH", y_max, y_min, y_mid)
        return self.send_command(Command.YCALIB_WRITE, data)

    def send_refresh_config(self) -> bool:
        return self.send_command(Command.REFRESH_CONFIG_DATA)

    # ── RX thread ────────────────────────────────────────────────────────

    def run(self) -> None:
        """CAN mesajlarını dinle."""
        while self._running and self._bus:
            try:
                msg = self._bus.recv(timeout=0.1)
                if msg is None:
                    continue
                if msg.arbitration_id == self._rx_id:
                    self._process_rx(msg.data)
            except Exception:
                if self._running:
                    time.sleep(0.01)

    def _process_rx(self, data: bytes) -> None:
        """Gelen CAN mesajını işle."""
        if len(data) < 1:
            return
        cmd_byte = data[0]
        if cmd_byte == Command.ACK:
            ack_for = data[1] if len(data) > 1 else 0
            self.ack_received.emit(ack_for)
        else:
            self.data_received.emit(bytes(data))
