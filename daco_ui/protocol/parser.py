"""Durum frame akış ayrıştırıcısı.

Bayt bayt beslenebilen durum bilgili parser.
Senkronizasyon kaybında otomatik yeniden senkronize eder.
"""
from __future__ import annotations

from collections import deque
from typing import Callable, Optional

from .constants import (
    COMMAND_HEADER, COMMAND_FRAME_SIZE,
    STATUS_HEADER, STATUS_FRAME_SIZE,
)
from .checksum import verify_status_checksum


def _decode_axis_fitted(high: int, low: int) -> int:
    """Fitted 12-bit signed değer çöz: -2048..+2047.

    STM kodu (fitted mod):
      frame[4] = (fitted >> 7) & 0x1F
      frame[5] = fitted & 0x7F
    C# decode:
      anReg = high << 7 | low
      if anReg >= 0x0800: xData = (anReg & 0x07FF) - 2048
      else:               xData = anReg
    """
    value = (high << 7) | low
    if value >= 0x0800:
        return (value & 0x07FF) - 2048
    return value


def _decode_axis_raw(high: int, low: int) -> int:
    """Ham kalibrasyon değerini çöz: 16-bit unsigned."""
    return (high << 8) | low


class FrameParser:
    """Byte akışından durum frame'lerini ayıklar.

    Kullanım::

        parser = FrameParser(on_status=my_callback, on_error=err_callback)
        parser.feed(data_bytes)

    Geri çağrılar:
        on_status(raw_bytes: bytes)  — geçerli durum frame'i
        on_ack(raw_bytes: bytes)     — ACK frame'i (0xA5 0xFF)
        on_error(msg: str)           — checksum hatası veya eşitleme kaybı
    """

    def __init__(
        self,
        on_status: Optional[Callable[[bytes], None]] = None,
        on_ack: Optional[Callable[[bytes], None]] = None,
        on_error: Optional[Callable[[str], None]] = None,
        validate_checksum: bool = True,
    ) -> None:
        self._on_status = on_status
        self._on_ack = on_ack
        self._on_error = on_error
        self._validate_cs = validate_checksum

        self._buf: deque[int] = deque()
        self._state: str = "HUNT"   # HUNT | STATUS | COMMAND
        self._frame_buf: bytearray = bytearray()
        self._expected_len: int = 0

    # ── Dışarıya açık API ─────────────────────────────────────────────────

    def feed(self, data: bytes | bytearray) -> None:
        """Yeni gelen baytları ayrıştır."""
        for byte in data:
            self._process_byte(byte)

    def reset(self) -> None:
        """Ayrıştırıcıyı sıfırla (bağlantı kesildiğinde)."""
        self._buf.clear()
        self._frame_buf.clear()
        self._state = "HUNT"

    # ── İç ayrıştırma makinesi ────────────────────────────────────────────

    def _process_byte(self, b: int) -> None:
        if self._state == "HUNT":
            self._hunt(b)
        elif self._state in ("STATUS", "COMMAND"):
            self._accumulate(b)

    def _hunt(self, b: int) -> None:
        """Header baytı ara."""
        if b == STATUS_HEADER:
            self._frame_buf = bytearray([b])
            self._expected_len = STATUS_FRAME_SIZE
            self._state = "STATUS"
        elif b == COMMAND_HEADER:
            self._frame_buf = bytearray([b])
            self._expected_len = COMMAND_FRAME_SIZE
            self._state = "COMMAND"
        # Diğer baytlar görmezden gelinir (eşitleme kaybı)

    def _accumulate(self, b: int) -> None:
        """Frame tamponunu doldur."""
        self._frame_buf.append(b)
        if len(self._frame_buf) == self._expected_len:
            self._dispatch(bytes(self._frame_buf), self._state)
            self._state = "HUNT"
            self._frame_buf.clear()

    def _dispatch(self, frame: bytes, kind: str) -> None:
        if kind == "STATUS":
            if self._validate_cs and not verify_status_checksum(frame):
                if self._on_error:
                    cs_got = frame[9]
                    from .checksum import status_checksum
                    cs_exp = status_checksum(frame[1:9])
                    self._on_error(
                        f"Checksum hatası: beklenen 0x{cs_exp:02X}, alınan 0x{cs_got:02X}"
                    )
                return
            if self._on_status:
                self._on_status(frame)
        elif kind == "COMMAND":
            # 0xA5 0xFF ... → ACK frame'i
            if frame[1] == 0xFF and self._on_ack:
                self._on_ack(frame)
