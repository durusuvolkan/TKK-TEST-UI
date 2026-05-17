"""TKK RS422 protokol sabitleri — STM/Inc/main.h ve mxconstants.h'ten türetildi."""
from __future__ import annotations

from enum import IntEnum

# ── Frame yapısı ──────────────────────────────────────────────────────────────
STATUS_HEADER: int = 0xB5
COMMAND_HEADER: int = 0xA5
STATUS_FRAME_SIZE: int = 10   # STM → PC
COMMAND_FRAME_SIZE: int = 9   # PC  → STM

# ── Komut kodları ─────────────────────────────────────────────────────────────
class Command(IntEnum):
    ACK                   = 0xFF
    REFRESH_CONFIG_DATA   = 0xBB
    SET_DEFAULT_CONFIG    = 0xCC
    CALIBRATION_START     = 0xDD

    MODSEL_WRITE          = 0x01
    XCALIB_WRITE          = 0x02
    YCALIB_WRITE          = 0x03
    DEBOUNCE_WRITE        = 0x04

    MODSEL_READ           = 0x81
    XCALIB_READ           = 0x82
    YCALIB_READ           = 0x83
    DEBOUNCE_READ         = 0x84

    DEFAULT_MODSEL_READ   = 0x71
    DEFAULT_XCALIB_READ   = 0x72
    DEFAULT_YCALIB_READ   = 0x73
    DEFAULT_DEBOUNCE_READ = 0x74

    BOOT_MODE             = 0xC5
    SYSTEM_RESET          = 0xD5

# ── Mod seçim kodları ─────────────────────────────────────────────────────────
class Mode(IntEnum):
    RS422 = 0
    USB   = 1
    CAN   = 2

# ── Eksen aralıkları ──────────────────────────────────────────────────────────
AXIS_FITTED_MIN: int = -2048
AXIS_FITTED_MAX: int =  2047
AXIS_FITTED_RANGE: float = 2048.0   # normalize için bölen

# ── Digital byte bit konumları (byte1) ───────────────────────────────────────
DIG1_SW4_DOWN_BIT = 2   # digital input 15
DIG1_SW4_UP_BIT   = 3   # digital input 13
DIG1_SW1_BIT      = 4   # digital input 1 (inverted)

# ── Digital byte bit konumları (byte2) ───────────────────────────────────────
DIG2_SW7_BIT = 0   # digital input 12 (inverted)
DIG2_SW6_BIT = 2   # digital input 10
DIG2_SW2_BIT = 4   # digital input 3

# ── Digital byte bit konumları (byte3) ───────────────────────────────────────
DIG3_SW5_RIGHT_BIT = 0   # digital input 8
DIG3_SW5_LEFT_BIT  = 1   # digital input 6
DIG3_SW5_DOWN_BIT  = 2   # digital input 4
DIG3_SW5_UP_BIT    = 3   # digital input 2
DIG3_SW3_RIGHT_BIT = 4   # digital input 11
DIG3_SW3_LEFT_BIT  = 5   # digital input 9
DIG3_SW3_DOWN_BIT  = 6   # digital input 7
DIG3_SW3_UP_BIT    = 7   # digital input 5
