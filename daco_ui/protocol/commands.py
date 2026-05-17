"""Komut frame oluşturucu.

build_command_frame() ile birlikte kullanılır.
Tüm yüksek seviyeli komut fabrika metotları burada toplanır.
"""
from __future__ import annotations

import struct

from .constants import Command, Mode
from .frames import build_command_frame


class CommandBuilder:
    """Fabrika: STM'ye gönderilecek komut frame'leri oluşturur."""

    @staticmethod
    def ack() -> bytes:
        return build_command_frame(Command.ACK)

    @staticmethod
    def calibration_start() -> bytes:
        return build_command_frame(Command.CALIBRATION_START)

    @staticmethod
    def refresh_config() -> bytes:
        """Geçici konfigürasyonu flash'a yaz."""
        return build_command_frame(Command.REFRESH_CONFIG_DATA)

    @staticmethod
    def system_reset() -> bytes:
        return build_command_frame(Command.SYSTEM_RESET)

    @staticmethod
    def boot_mode() -> bytes:
        return build_command_frame(Command.BOOT_MODE)

    @staticmethod
    def set_mode(mode: Mode | int) -> bytes:
        """Mod seçimi yaz (RS422=0, USB=1, CAN=2)."""
        payload = struct.pack(">H", int(mode)) + b"\x00" * 4
        return build_command_frame(Command.MODSEL_WRITE, payload)

    @staticmethod
    def write_xcalib(x_max: int, x_min: int, x_mid: int) -> bytes:
        """X eksen kalibrasyon değerlerini yaz."""
        payload = struct.pack(">HHH", x_max, x_min, x_mid)
        return build_command_frame(Command.XCALIB_WRITE, payload)

    @staticmethod
    def write_ycalib(y_max: int, y_min: int, y_mid: int) -> bytes:
        """Y eksen kalibrasyon değerlerini yaz."""
        payload = struct.pack(">HHH", y_max, y_min, y_mid)
        return build_command_frame(Command.YCALIB_WRITE, payload)

    @staticmethod
    def read_xcalib() -> bytes:
        return build_command_frame(Command.XCALIB_READ)

    @staticmethod
    def read_ycalib() -> bytes:
        return build_command_frame(Command.YCALIB_READ)

    @staticmethod
    def read_default_xcalib() -> bytes:
        return build_command_frame(Command.DEFAULT_XCALIB_READ)

    @staticmethod
    def read_default_ycalib() -> bytes:
        return build_command_frame(Command.DEFAULT_YCALIB_READ)

    @staticmethod
    def read_modsel() -> bytes:
        return build_command_frame(Command.MODSEL_READ)

    @staticmethod
    def read_default_modsel() -> bytes:
        return build_command_frame(Command.DEFAULT_MODSEL_READ)
