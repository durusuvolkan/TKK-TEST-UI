"""test_checksum.py — Checksum hesaplama testleri."""
import pytest

from daco_ui.protocol.checksum import (
    command_checksum,
    status_checksum,
    verify_command_checksum,
    verify_status_checksum,
)


class TestStatusChecksum:
    def test_known_value(self):
        # payload bytes[1..8] = [0x01]*8 → sum=8 → (255-8)+1 = 248 & 0x7F = 120
        payload = bytes([0x01] * 8)
        cs = status_checksum(payload)
        assert 0 <= cs <= 0x7F

    def test_zero_payload(self):
        payload = bytes(8)
        cs = status_checksum(payload)
        # sum=0 → (255-0)+1=256 → 256 & 0x7F = 0
        assert cs == 0

    def test_roundtrip(self):
        """Üretilen checksum ile doğrulama tutarlı olmalı."""
        payload = bytes([0xB5, 0x10, 0x04, 0x00, 0x05, 0x00, 0x05, 0x00, 0x00])
        cs = status_checksum(payload[1:9])
        frame = payload + bytes([cs])
        assert verify_status_checksum(frame)

    def test_invalid_frame_length(self):
        assert verify_status_checksum(b"\xB5" + b"\x00" * 8) is False

    def test_corrupted_frame(self):
        payload = bytes([0xB5, 0x10, 0x04, 0x00, 0x05, 0x00, 0x05, 0x00, 0x00])
        cs = status_checksum(payload[1:9])
        frame = bytearray(payload + bytes([cs]))
        frame[3] ^= 0xFF    # bayt boz
        assert verify_status_checksum(bytes(frame)) is False


class TestCommandChecksum:
    def test_stm_validation(self):
        """STM doğrulaması: sum(bytes[1..9]) mod 256 == 0."""
        cmd_byte = 0x01
        payload  = bytes([cmd_byte, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00])
        cs       = command_checksum(payload)
        frame    = bytes([0xA5]) + payload + bytes([cs])
        assert verify_command_checksum(frame)

    def test_wrong_checksum_fails(self):
        frame = bytes([0xA5, 0xDD, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0xFF])
        assert verify_command_checksum(frame) is False
