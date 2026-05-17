"""TKK RS422 checksum hesaplama.

STM → PC (durum frame) checksum:
    cs = ((0xFF - sum(bytes[1..8])) + 1) & 0x7F

PC → STM (komut frame) checksum:
    cs = ((0xFF - sum(bytes[1..8])) + 1) & 0xFF
    Doğrulama: sum(bytes[1..9]) == 0  (mod 256)
"""
from __future__ import annotations


def status_checksum(payload: bytes | bytearray) -> int:
    """bytes[1..8] verildiğinde byte[9] checksum'ı üretir."""
    total = sum(payload) & 0xFF
    return ((0xFF - total) + 1) & 0x7F


def command_checksum(payload: bytes | bytearray) -> int:
    """bytes[1..8] verildiğinde byte[8] checksum'ı üretir.

    STM doğrulaması: sum(bytes[1..9]) mod 256 == 0
    """
    total = sum(payload) & 0xFF
    return ((0xFF - total) + 1) & 0xFF


def verify_status_checksum(frame: bytes | bytearray) -> bool:
    """10 baytlık durum frame'i doğrular."""
    if len(frame) != 10:
        return False
    expected = status_checksum(frame[1:9])
    return frame[9] == expected


def verify_command_checksum(frame: bytes | bytearray) -> bool:
    """9 baytlık komut frame'i doğrular."""
    if len(frame) != 9:
        return False
    return (sum(frame[1:9]) & 0xFF) == 0
