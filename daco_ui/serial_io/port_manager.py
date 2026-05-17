"""Kullanılabilir COM portlarını listeler."""
from __future__ import annotations

import serial.tools.list_ports


def list_ports() -> list[str]:
    """Sistemdeki seri portları döndürür. Örnek: ["COM3", "COM7"]."""
    return sorted(p.device for p in serial.tools.list_ports.comports())
