"""
DACO UI — TKK Test Yazılımı
Giriş noktası: PySide6 uygulamasını başlatır.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent

# Proje kökünü import yoluna ekle (editable install yokken)
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from PySide6.QtCore import Qt
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QApplication

from theme.ui_utils import (
    FramelessWindow, apply_theme, switch_theme, theme_manager,
)
from ui.main_window import MainWindow


def main() -> int:
    QApplication.setHighDpiScaleFactorRoundingPolicy(
        Qt.HighDpiScaleFactorRoundingPolicy.PassThrough
    )
    app = QApplication(sys.argv)
    app.setApplicationName("TKK TEST YAZILIMI")
    app.setOrganizationName("TKK")

    icon_path = ROOT_DIR / "assets" / "app_joystick_icon.ico"
    if not icon_path.exists():
        icon_path = ROOT_DIR / "assets" / "app_joystick_icon.png"
    if icon_path.exists():
        app.setWindowIcon(QIcon(str(icon_path)))

    # Fusion + koyu palet başlangıçta
    apply_theme(app)

    # Koyu tema QSS yükle
    qss_path = ROOT_DIR / "assets" / "style.qss"
    try:
        app.setStyleSheet(qss_path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        pass

    # Tema değişiminde palet + QSS güncelle
    theme_manager.connect(lambda t: switch_theme(app, t, ROOT_DIR))

    content = MainWindow()
    window  = FramelessWindow(content, title="TKK TEST YAZILIMI")
    window.resize(1280, 820)
    window.show()

    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
