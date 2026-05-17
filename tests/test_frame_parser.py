"""test_frame_parser.py — Frame parser testleri."""
import pytest

from daco_ui.protocol.checksum import status_checksum
from daco_ui.protocol.constants import STATUS_HEADER, COMMAND_HEADER
from daco_ui.protocol.frames import StatusFrame
from daco_ui.protocol.parser import FrameParser


def _make_status_frame(
    d1: int = 0x00,
    d2: int = 0x00,
    d3: int = 0x00,
    x_high: int = 0x00,
    x_low: int = 0x00,
    y_high: int = 0x00,
    y_low: int = 0x00,
    error: int = 0x00,
) -> bytes:
    """Geçerli bir 10-bayt durum frame'i üretir."""
    body = bytes([STATUS_HEADER, d1, d2, d3, x_high, x_low, y_high, y_low, error])
    cs   = status_checksum(body[1:9])
    return body + bytes([cs])


class TestFrameParser:
    def test_single_frame(self):
        received = []
        parser = FrameParser(on_status=received.append)
        frame = _make_status_frame(d1=0x10, d2=0x04)
        parser.feed(frame)
        assert len(received) == 1
        assert received[0] == frame

    def test_multiple_frames(self):
        received = []
        parser = FrameParser(on_status=received.append)
        f1 = _make_status_frame(d1=0x01)
        f2 = _make_status_frame(d1=0x02)
        parser.feed(f1 + f2)
        assert len(received) == 2

    def test_garbage_before_header(self):
        received = []
        parser = FrameParser(on_status=received.append)
        garbage = bytes([0x00, 0xFF, 0x12, 0x34])
        frame   = _make_status_frame(d1=0x10)
        parser.feed(garbage + frame)
        assert len(received) == 1

    def test_checksum_invalid_dropped(self):
        errors = []
        parser = FrameParser(on_error=errors.append, validate_checksum=True)
        bad = bytearray(_make_status_frame())
        bad[9] ^= 0xFF   # checksum'ı boz
        parser.feed(bytes(bad))
        assert len(errors) == 1

    def test_checksum_disabled(self):
        received = []
        parser = FrameParser(on_status=received.append, validate_checksum=False)
        bad = bytearray(_make_status_frame())
        bad[9] ^= 0xFF
        parser.feed(bytes(bad))
        assert len(received) == 1   # kabul edilmeli

    def test_ack_frame_detected(self):
        acks = []
        parser = FrameParser(on_ack=acks.append)
        # 0xA5 0xFF + 7 bayt padding
        ack_frame = bytes([COMMAND_HEADER, 0xFF]) + bytes(7)
        parser.feed(ack_frame)
        assert len(acks) == 1

    def test_stream_resync(self):
        """Bozuk veri sonrasında parser yeniden senkronize olmalı."""
        received = []
        parser = FrameParser(on_status=received.append, validate_checksum=False)
        junk  = bytes([0x01, 0x02, 0x03, 0x04])
        frame = _make_status_frame(d1=0x07)
        parser.feed(junk + frame + junk + frame)
        assert len(received) == 2

    def test_reset_clears_state(self):
        received = []
        parser = FrameParser(on_status=received.append)
        # Yarım frame besle
        half = _make_status_frame()[:5]
        parser.feed(half)
        parser.reset()
        # Tam frame besle
        parser.feed(_make_status_frame(d1=0xAA))
        assert len(received) == 1


class TestStatusFrameFromBytes:
    def test_sw1_inverted(self):
        """SW1 bit4 byte1'de ters çevrilmiş."""
        # bit4 SET → SW1=False (inverted)
        d1 = 1 << 4
        frame = StatusFrame.from_bytes(_make_status_frame(d1=d1))
        assert frame.sw1 is False

        # bit4 CLEAR → SW1=True
        frame2 = StatusFrame.from_bytes(_make_status_frame(d1=0x00))
        assert frame2.sw1 is True

    def test_sw7_inverted(self):
        """SW7 bit0 byte2'de ters çevrilmiş."""
        d2_set = 0x01
        frame = StatusFrame.from_bytes(_make_status_frame(d2=d2_set))
        assert frame.sw7 is False

        frame2 = StatusFrame.from_bytes(_make_status_frame(d2=0x00))
        assert frame2.sw7 is True

    def test_sw4_up_down(self):
        d1_up   = 1 << 3
        d1_down = 1 << 2
        f_up   = StatusFrame.from_bytes(_make_status_frame(d1=d1_up))
        f_down = StatusFrame.from_bytes(_make_status_frame(d1=d1_down))
        assert f_up.sw4_up is True
        assert f_up.sw4_down is False
        assert f_down.sw4_down is True
        assert f_down.sw4_up is False

    def test_sw3_directions(self):
        d3 = (1 << 7) | (1 << 5)   # UP + LEFT
        frame = StatusFrame.from_bytes(_make_status_frame(d3=d3))
        assert frame.sw3_up   is True
        assert frame.sw3_left is True
        assert frame.sw3_down is False
        assert frame.sw3_right is False

    def test_checksum_validity_propagated(self):
        good  = _make_status_frame()
        bad   = bytearray(good); bad[9] ^= 0x01; bad = bytes(bad)
        assert StatusFrame.from_bytes(good).checksum_valid is True
        assert StatusFrame.from_bytes(bad).checksum_valid  is False

    def test_csv_roundtrip(self):
        frame = StatusFrame.from_bytes(_make_status_frame(d1=0x0C, d2=0x14, d3=0xF0))
        row   = frame.to_csv_row()
        cols  = row.split(",")
        hdr   = StatusFrame.csv_header().split(",")
        assert len(cols) == len(hdr)
