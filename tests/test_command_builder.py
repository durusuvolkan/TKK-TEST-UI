"""test_command_builder.py — Komut frame oluşturma testleri."""
import struct

import pytest

from daco_ui.protocol.checksum import verify_command_checksum
from daco_ui.protocol.commands import CommandBuilder
from daco_ui.protocol.constants import COMMAND_HEADER, COMMAND_FRAME_SIZE, Command, Mode
from daco_ui.protocol.frames import build_command_frame


class TestBuildCommandFrame:
    def test_length(self):
        frame = build_command_frame(Command.CALIBRATION_START)
        assert len(frame) == COMMAND_FRAME_SIZE

    def test_header(self):
        frame = build_command_frame(Command.SYSTEM_RESET)
        assert frame[0] == COMMAND_HEADER

    def test_command_byte(self):
        frame = build_command_frame(Command.CALIBRATION_START)
        assert frame[1] == Command.CALIBRATION_START

    def test_checksum_valid(self):
        frame = build_command_frame(Command.REFRESH_CONFIG_DATA)
        assert verify_command_checksum(frame)

    def test_payload_too_long(self):
        with pytest.raises(ValueError):
            build_command_frame(0x01, b"\x00" * 7)


class TestCommandBuilder:
    def _check(self, frame: bytes, expected_cmd: Command) -> None:
        assert len(frame) == COMMAND_FRAME_SIZE
        assert frame[0] == COMMAND_HEADER
        assert frame[1] == expected_cmd
        assert verify_command_checksum(frame)

    def test_calibration_start(self):
        self._check(CommandBuilder.calibration_start(), Command.CALIBRATION_START)

    def test_refresh_config(self):
        self._check(CommandBuilder.refresh_config(), Command.REFRESH_CONFIG_DATA)

    def test_system_reset(self):
        self._check(CommandBuilder.system_reset(), Command.SYSTEM_RESET)

    def test_boot_mode(self):
        self._check(CommandBuilder.boot_mode(), Command.BOOT_MODE)

    def test_set_mode_rs422(self):
        frame = CommandBuilder.set_mode(Mode.RS422)
        self._check(frame, Command.MODSEL_WRITE)
        val = struct.unpack_from(">H", frame, 2)[0]
        assert val == int(Mode.RS422)

    def test_set_mode_can(self):
        frame = CommandBuilder.set_mode(Mode.CAN)
        self._check(frame, Command.MODSEL_WRITE)
        val = struct.unpack_from(">H", frame, 2)[0]
        assert val == int(Mode.CAN)

    def test_xcalib_write(self):
        frame = CommandBuilder.write_xcalib(x_max=4000, x_min=100, x_mid=2048)
        self._check(frame, Command.XCALIB_WRITE)
        x_max, x_min, x_mid = struct.unpack_from(">HHH", frame, 2)
        assert x_max == 4000
        assert x_min == 100
        assert x_mid == 2048

    def test_ycalib_write(self):
        frame = CommandBuilder.write_ycalib(y_max=3900, y_min=150, y_mid=2000)
        self._check(frame, Command.YCALIB_WRITE)
        y_max, y_min, y_mid = struct.unpack_from(">HHH", frame, 2)
        assert y_max == 3900
        assert y_min == 150
        assert y_mid == 2000
