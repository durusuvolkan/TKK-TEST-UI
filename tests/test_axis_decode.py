"""test_axis_decode.py — Eksen çözümleme testleri."""
import pytest

from daco_ui.protocol.parser import _decode_axis_fitted, _decode_axis_raw


class TestFittedAxisDecode:
    """STM fitted mod encode/decode doğrulama.

    STM encode:
        frame[4] = (fitted >> 7) & 0x1F
        frame[5] = fitted & 0x7F

    C# decode (Python'a çevrilmiş):
        value = (high << 7) | low
        if value >= 0x0800: return (value & 0x07FF) - 2048
        else: return value
    """

    def _encode(self, val: int):
        """STM encode mantığını taklit eder."""
        v = val & 0x0FFF   # 12 bit
        high = (v >> 7) & 0x1F
        low  = v & 0x7F
        return high, low

    def test_zero(self):
        h, l = self._encode(0)
        assert _decode_axis_fitted(h, l) == 0

    def test_positive_max(self):
        h, l = self._encode(2047)
        assert _decode_axis_fitted(h, l) == 2047

    def test_negative_min(self):
        # -2048 = 0x800 in 12-bit two's complement
        h, l = self._encode(-2048)
        assert _decode_axis_fitted(h, l) == -2048

    def test_positive_mid(self):
        h, l = self._encode(512)
        assert _decode_axis_fitted(h, l) == 512

    def test_negative_mid(self):
        h, l = self._encode(-512)
        assert _decode_axis_fitted(h, l) == -512

    def test_range(self):
        for v in range(-2048, 2048, 64):
            h, l = self._encode(v)
            assert _decode_axis_fitted(h, l) == v, f"v={v}"


class TestRawAxisDecode:
    def test_full_range(self):
        assert _decode_axis_raw(0x00, 0x00) == 0
        assert _decode_axis_raw(0xFF, 0xFF) == 0xFFFF

    def test_midpoint(self):
        assert _decode_axis_raw(0x08, 0x00) == 0x0800
