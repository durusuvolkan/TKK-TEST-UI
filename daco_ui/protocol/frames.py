"""Durum frame veri modeli ve komut frame oluşturucu.

StatusFrame: STM'den gelen 10 baytlık frame'i temsil eder.
build_command_frame(): PC'den STM'ye gönderilecek 9 baytlık frame oluşturur.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import ClassVar

from .constants import (
    AXIS_FITTED_MAX, AXIS_FITTED_MIN, AXIS_FITTED_RANGE,
    COMMAND_HEADER,
    DIG1_SW1_BIT, DIG1_SW4_DOWN_BIT, DIG1_SW4_UP_BIT,
    DIG2_SW2_BIT, DIG2_SW6_BIT, DIG2_SW7_BIT,
    DIG3_SW3_DOWN_BIT, DIG3_SW3_LEFT_BIT, DIG3_SW3_RIGHT_BIT, DIG3_SW3_UP_BIT,
    DIG3_SW5_DOWN_BIT, DIG3_SW5_LEFT_BIT, DIG3_SW5_RIGHT_BIT, DIG3_SW5_UP_BIT,
    STATUS_HEADER,
)
from .checksum import command_checksum


@dataclass
class StatusFrame:
    """Çözümlenmiş STM → PC durum frame'i.

    Tüm switch değerleri bool'dur.
    Eksen değerleri fitted (normal) modda -2048..+2047 aralığındadır.
    Kalibrasyon modunda x_raw/y_raw ham ADC değerlerini içerir.
    """

    # ── Ham baytlar ────────────────────────────────────────────────────────
    raw: bytes = field(default=b"", repr=False)
    digital1: int = 0
    digital2: int = 0
    digital3: int = 0
    error_byte: int = 0
    checksum: int = 0
    checksum_valid: bool = True

    # ── Dijital anahtarlar ─────────────────────────────────────────────────
    sw1: bool = False          # Trigger (inverted)
    sw2: bool = False
    sw3_up: bool    = False
    sw3_down: bool  = False
    sw3_left: bool  = False
    sw3_right: bool = False
    sw4_up: bool    = False
    sw4_down: bool  = False
    sw5_up: bool    = False
    sw5_down: bool  = False
    sw5_left: bool  = False
    sw5_right: bool = False
    sw6: bool = False
    sw7: bool = False          # inverted

    # ── Eksen değerleri ────────────────────────────────────────────────────
    x_fitted: int = 0          # -2048..+2047 (normal mod)
    y_fitted: int = 0
    x_raw: int = 0             # ham ADC (kalibrasyon modu)
    y_raw: int = 0
    is_calibration_mode: bool = False

    # ── Normalize edilmiş değerler ─────────────────────────────────────────
    x_norm: float = 0.0        # -1.0..+1.0
    y_norm: float = 0.0

    # ── CSV başlık (sınıf sabiti) ──────────────────────────────────────────
    _CSV_HEADER: ClassVar[str] = (
        "header,digital1,digital2,digital3,"
        "sw1,sw2,sw3_up,sw3_down,sw3_left,sw3_right,"
        "sw4_up,sw4_down,sw5_up,sw5_down,sw5_left,sw5_right,sw6,sw7,"
        "x_fitted,y_fitted,x_norm,y_norm,checksum_valid"
    )

    # ── Uyumluluk özellikleri (eski widget'lar için) ───────────────────────
    @property
    def sync(self) -> int:
        return STATUS_HEADER

    @property
    def x_adc(self) -> int:
        return self.x_raw if self.is_calibration_mode else self.x_fitted

    @property
    def y_adc(self) -> int:
        return self.y_raw if self.is_calibration_mode else self.y_fitted

    @property
    def sw3(self) -> int:
        """SW3 yön kodu: 0=idle, 1=up, 2=down, 3=left, 4=right."""
        if self.sw3_up:    return 1
        if self.sw3_down:  return 2
        if self.sw3_left:  return 3
        if self.sw3_right: return 4
        return 0

    @property
    def sw4(self) -> int:
        """SW4 yön kodu: 0=idle, 1=up, 2=down."""
        if self.sw4_up:   return 1
        if self.sw4_down: return 2
        return 0

    @property
    def sw5(self) -> int:
        """SW5 yön kodu: 0=idle, 1=up, 2=down, 3=left, 4=right."""
        if self.sw5_up:    return 1
        if self.sw5_down:  return 2
        if self.sw5_left:  return 3
        if self.sw5_right: return 4
        return 0

    # ── CSV çıktısı ────────────────────────────────────────────────────────
    @classmethod
    def csv_header(cls) -> str:
        return cls._CSV_HEADER

    def to_csv_row(self) -> str:
        return (
            f"{STATUS_HEADER:#04x},{self.digital1},{self.digital2},{self.digital3},"
            f"{int(self.sw1)},{int(self.sw2)},"
            f"{int(self.sw3_up)},{int(self.sw3_down)},{int(self.sw3_left)},{int(self.sw3_right)},"
            f"{int(self.sw4_up)},{int(self.sw4_down)},"
            f"{int(self.sw5_up)},{int(self.sw5_down)},{int(self.sw5_left)},{int(self.sw5_right)},"
            f"{int(self.sw6)},{int(self.sw7)},"
            f"{self.x_fitted},{self.y_fitted},{self.x_norm:.4f},{self.y_norm:.4f},"
            f"{int(self.checksum_valid)}"
        )

    # ── Fabrika metodu ─────────────────────────────────────────────────────
    @classmethod
    def from_bytes(cls, data: bytes, calib_mode: bool = False) -> "StatusFrame":
        """10 baytlık ham frame'den StatusFrame oluşturur."""
        from .checksum import verify_status_checksum
        from .parser import _decode_axis_fitted, _decode_axis_raw

        d1, d2, d3 = data[1], data[2], data[3]
        h4, l5, h6, l7 = data[4], data[5], data[6], data[7]

        if calib_mode:
            xr = _decode_axis_raw(h4, l5)
            yr = _decode_axis_raw(h6, l7)
            xf = 0
            yf = 0
        else:
            xf = _decode_axis_fitted(h4, l5)
            yf = _decode_axis_fitted(h6, l7)
            xr = 0
            yr = 0

        axis_val = xr if calib_mode else xf
        axis_range = 0xFFFF if calib_mode else AXIS_FITTED_RANGE
        xn = max(-1.0, min(1.0, axis_val / axis_range)) if axis_range else 0.0

        axis_val_y = yr if calib_mode else yf
        yn = max(-1.0, min(1.0, axis_val_y / axis_range)) if axis_range else 0.0

        return cls(
            raw=data,
            digital1=d1,
            digital2=d2,
            digital3=d3,
            error_byte=data[8],
            checksum=data[9],
            checksum_valid=verify_status_checksum(data),
            sw1=not bool(d1 >> DIG1_SW1_BIT & 1),
            sw2=bool(d2 >> DIG2_SW2_BIT & 1),
            sw3_up=bool(d3 >> DIG3_SW3_UP_BIT & 1),
            sw3_down=bool(d3 >> DIG3_SW3_DOWN_BIT & 1),
            sw3_left=bool(d3 >> DIG3_SW3_LEFT_BIT & 1),
            sw3_right=bool(d3 >> DIG3_SW3_RIGHT_BIT & 1),
            sw4_up=bool(d1 >> DIG1_SW4_UP_BIT & 1),
            sw4_down=bool(d1 >> DIG1_SW4_DOWN_BIT & 1),
            sw5_up=bool(d3 >> DIG3_SW5_UP_BIT & 1),
            sw5_down=bool(d3 >> DIG3_SW5_DOWN_BIT & 1),
            sw5_left=bool(d3 >> DIG3_SW5_LEFT_BIT & 1),
            sw5_right=bool(d3 >> DIG3_SW5_RIGHT_BIT & 1),
            sw6=bool(d2 >> DIG2_SW6_BIT & 1),
            sw7=not bool(d2 >> DIG2_SW7_BIT & 1),
            x_fitted=xf,
            y_fitted=yf,
            x_raw=xr,
            y_raw=yr,
            is_calibration_mode=calib_mode,
            x_norm=xn,
            y_norm=yn,
        )


def build_command_frame(command: int, payload: bytes = b"") -> bytes:
    """9 baytlık komut frame'i oluşturur.

    Byte 0: 0xA5
    Byte 1: komut
    Bytes 2-7: payload (max 6 bayt, geri kalanı 0x00)
    Byte 8: checksum
    """
    if len(payload) > 6:
        raise ValueError("Payload 6 bayttan uzun olamaz")
    padded = bytes(payload) + b"\x00" * (6 - len(payload))
    body = bytes([command]) + padded          # 7 bayt (bytes 1-7)
    cs = command_checksum(body)
    return bytes([COMMAND_HEADER]) + body + bytes([cs])
