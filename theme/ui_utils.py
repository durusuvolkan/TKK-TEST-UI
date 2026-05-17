"""
ui_utils.py — FramelessWindow, TitleBar ve ThemeManager.
YALTES UI için koyu/açık tema yönetimi ve pencere yardımcıları.
"""
from __future__ import annotations

import os as _os
import sys as _sys
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QIcon, QMouseEvent, QColor, QPalette, QPixmap
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QFrame, QApplication,
)

ROOT_DIR = Path(__file__).resolve().parent.parent


# ══════════════════════════════════════════════════════════════════════════════
# ThemeManager — hafif singleton, QApplication bağımsız
# ══════════════════════════════════════════════════════════════════════════════

class ThemeManager:
    """
    Uygulamanın tema durumunu yöneten singleton.
    Qt Signals yerine basit callback listesi kullanır; bu sayede
    QApplication oluşturulmadan önce güvenle örneklenebilir.
    """
    _instance: "ThemeManager | None" = None

    def __new__(cls) -> "ThemeManager":
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self) -> None:
        if hasattr(self, "_initialized"):
            return
        self._theme: str = "dark"
        self._listeners: list = []
        self._initialized = True

    @property
    def current(self) -> str:
        """Aktif tema: "dark" veya "light"."""
        return self._theme

    def connect(self, callback) -> None:
        """Tema değişikliğine abone ol. callback(theme: str) çağrılır."""
        if callback not in self._listeners:
            self._listeners.append(callback)

    def disconnect(self, callback) -> None:
        """Aboneliği kaldır."""
        if callback in self._listeners:
            self._listeners.remove(callback)

    def set_theme(self, theme: str) -> None:
        """Temayı ayarla ve tüm dinleyicilere bildir."""
        if theme not in ("dark", "light") or theme == self._theme:
            return
        self._theme = theme
        for cb in list(self._listeners):
            try:
                cb(theme)
            except Exception:
                pass

    def toggle(self) -> None:
        """Koyu ↔ Açık tema arasında geçiş yap."""
        self.set_theme("light" if self._theme == "dark" else "dark")


# Modül düzeyinde tekil örnek
theme_manager = ThemeManager()


# ══════════════════════════════════════════════════════════════════════════════
# TitleBar inline stilleri (iki tema)
# ══════════════════════════════════════════════════════════════════════════════

_TITLEBAR_DARK = """
    QWidget#titleBar {
        background-color: #1E293B;
        border-bottom: 1px solid #334155;
    }
    QLabel#titleLabel {
        color: #63B3ED;
        font-weight: bold;
        font-size: 14px;
        padding-left: 8px;
        background-color: transparent;
    }
    QPushButton#titleBtn {
        background-color: transparent;
        color: #E2E8F0;
        font-size: 16px;
        border: none;
    }
    QPushButton#titleBtn:hover      { background-color: #243447; color: #E2E8F0; }
    QPushButton#closeTitleBtn:hover { background-color: #FC8181; color: #FFFFFF; }
"""

_TITLEBAR_LIGHT = """
    QWidget#titleBar {
        background-color: #E0E5EC;
        border-bottom: 1px solid #C8CDD4;
    }
    QLabel#titleLabel {
        color: #3B6FB5;
        font-weight: bold;
        font-size: 14px;
        padding-left: 8px;
        background-color: transparent;
    }
    QPushButton#titleBtn {
        background-color: transparent;
        color: #5A6A7E;
        font-size: 16px;
        border: none;
    }
    QPushButton#titleBtn:hover      { background-color: #D1D6DD; color: #2D3748; }
    QPushButton#closeTitleBtn:hover { background-color: #C05621; color: #FFFFFF; }
"""

_CONTAINER_DARK  = "QFrame#rootContainer { background-color: #1E293B; border: 1px solid #334155; border-radius: 0px; }"
_CONTAINER_LIGHT = "QFrame#rootContainer { background-color: #E0E5EC; border: 1px solid #C8CDD4; border-radius: 0px; }"


# ══════════════════════════════════════════════════════════════════════════════
# TitleBar
# ══════════════════════════════════════════════════════════════════════════════

class TitleBar(QWidget):
    """Özel başlık çubuğu: ikon, başlık, simge durumuna küçült, kapat."""

    def __init__(self, title: str, parent=None) -> None:
        super().__init__(parent)
        self.setObjectName("titleBar")
        self.setFixedHeight(48)

        self._apply_style(theme_manager.current)
        theme_manager.connect(self._apply_style)

        self.layout = QHBoxLayout(self)
        self.layout.setContentsMargins(12, 0, 0, 0)
        self.layout.setSpacing(0)

        # ── İkon ──────────────────────────────────────────────────────────────
        self.icon_label = QLabel()
        icon_path = ROOT_DIR / "assets" / "app_joystick_icon.ico"
        if not icon_path.exists():
            icon_path = ROOT_DIR / "assets" / "app_joystick_icon.png"
        if icon_path.exists():
            pix = QPixmap(str(icon_path)).scaled(
                24, 24, Qt.KeepAspectRatio, Qt.SmoothTransformation
            )
            self.icon_label.setPixmap(pix)
        self.layout.addWidget(self.icon_label)

        # ── Başlık ─────────────────────────────────────────────────────────────
        self.title_label = QLabel(title)
        self.title_label.setObjectName("titleLabel")
        self.layout.addWidget(self.title_label)

        self.layout.addStretch()

        # ── Simge durumuna küçült ──────────────────────────────────────────────
        self.btn_min = QPushButton("—")
        self.btn_min.setObjectName("titleBtn")
        self.btn_min.setFixedSize(48, 48)
        self.btn_min.clicked.connect(lambda: self.window().showMinimized())

        # ── Kapat ─────────────────────────────────────────────────────────────
        self.btn_close = QPushButton("✕")
        self.btn_close.setObjectName("closeTitleBtn")
        self.btn_close.setFixedSize(48, 48)
        self.btn_close.clicked.connect(lambda: self.window().close())

        self.layout.addWidget(self.btn_min)
        self.layout.addWidget(self.btn_close)

    def _apply_style(self, theme: str) -> None:
        self.setStyleSheet(_TITLEBAR_DARK if theme == "dark" else _TITLEBAR_LIGHT)

    def mousePressEvent(self, event: QMouseEvent) -> None:
        if event.button() == Qt.LeftButton:
            self.window()._old_pos = event.globalPosition().toPoint()

    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        if hasattr(self.window(), "_old_pos"):
            delta = event.globalPosition().toPoint() - self.window()._old_pos
            self.window().move(
                self.window().x() + delta.x(),
                self.window().y() + delta.y(),
            )
            self.window()._old_pos = event.globalPosition().toPoint()


# ══════════════════════════════════════════════════════════════════════════════
# FramelessWindow
# ══════════════════════════════════════════════════════════════════════════════

class FramelessWindow(QWidget):
    """
    Çerçevesiz ana pencere. Sürükleme YALNIZCA TitleBar üzerinden çalışır.
    Tema değişikliklerinde kapsayıcı rengini otomatik günceller.
    """

    def __init__(self, content_widget: QWidget, title: str = "Window") -> None:
        super().__init__()
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.Window)
        self.setAttribute(Qt.WA_TranslucentBackground)

        icon_path = ROOT_DIR / "assets" / "app_joystick_icon.ico"
        if not icon_path.exists():
            icon_path = ROOT_DIR / "assets" / "app_joystick_icon.png"
        if icon_path.exists():
            self.setWindowIcon(QIcon(str(icon_path)))

        self.main_layout = QVBoxLayout(self)
        self.main_layout.setContentsMargins(1, 1, 1, 1)
        self.main_layout.setSpacing(0)

        self.container = QFrame()
        self.container.setObjectName("rootContainer")
        self._apply_container_style(theme_manager.current)
        theme_manager.connect(self._apply_container_style)

        self.container_layout = QVBoxLayout(self.container)
        self.container_layout.setContentsMargins(0, 0, 0, 0)
        self.container_layout.setSpacing(0)

        self.title_bar = TitleBar(title, self)
        self.container_layout.addWidget(self.title_bar)
        self.container_layout.addWidget(content_widget, 1)

        self.main_layout.addWidget(self.container)
        # NOT: mousePressEvent / mouseMoveEvent kasıtlı olarak tanımlanmadı.
        # Sürükleme yalnızca TitleBar üzerinden çalışır.

    def _apply_container_style(self, theme: str) -> None:
        self.container.setStyleSheet(
            _CONTAINER_DARK if theme == "dark" else _CONTAINER_LIGHT
        )


# ══════════════════════════════════════════════════════════════════════════════
# Palet yardımcıları
# ══════════════════════════════════════════════════════════════════════════════

def _apply_dark_palette(app: QApplication) -> None:
    pal = QPalette()
    pal.setColor(QPalette.Window,          QColor("#1E293B"))
    pal.setColor(QPalette.WindowText,      QColor("#E2E8F0"))
    pal.setColor(QPalette.Base,            QColor("#243447"))
    pal.setColor(QPalette.AlternateBase,   QColor("#1A2332"))
    pal.setColor(QPalette.Text,            QColor("#E2E8F0"))
    pal.setColor(QPalette.BrightText,      QColor("#FFFFFF"))
    pal.setColor(QPalette.Button,          QColor("#1E293B"))
    pal.setColor(QPalette.ButtonText,      QColor("#E2E8F0"))
    pal.setColor(QPalette.Highlight,       QColor("#63B3ED"))
    pal.setColor(QPalette.HighlightedText, QColor("#FFFFFF"))
    pal.setColor(QPalette.Link,            QColor("#63B3ED"))
    pal.setColor(QPalette.ToolTipBase,     QColor("#243447"))
    pal.setColor(QPalette.ToolTipText,     QColor("#E2E8F0"))
    pal.setColor(QPalette.PlaceholderText, QColor("#64748B"))
    pal.setColor(QPalette.Disabled, QPalette.WindowText, QColor("#64748B"))
    pal.setColor(QPalette.Disabled, QPalette.Text,       QColor("#64748B"))
    pal.setColor(QPalette.Disabled, QPalette.ButtonText, QColor("#64748B"))
    app.setPalette(pal)


def _apply_light_palette(app: QApplication) -> None:
    """
    Neomorphic açık tema Fusion paleti.
    Base: #E0E5EC | Surface: #E4E9F0 | Inset: #D1D6DD
    Text: #2D3748 | Secondary: #5A6A7E | Accent: #3B6FB5
    """
    pal = QPalette()
    pal.setColor(QPalette.Window,          QColor("#E0E5EC"))
    pal.setColor(QPalette.WindowText,      QColor("#2D3748"))
    pal.setColor(QPalette.Base,            QColor("#E4E9F0"))
    pal.setColor(QPalette.AlternateBase,   QColor("#D8DDE4"))
    pal.setColor(QPalette.Text,            QColor("#2D3748"))
    pal.setColor(QPalette.BrightText,      QColor("#FFFFFF"))
    pal.setColor(QPalette.Button,          QColor("#E0E5EC"))
    pal.setColor(QPalette.ButtonText,      QColor("#2D3748"))
    pal.setColor(QPalette.Highlight,       QColor("#3B6FB5"))
    pal.setColor(QPalette.HighlightedText, QColor("#FFFFFF"))
    pal.setColor(QPalette.Link,            QColor("#3B6FB5"))
    pal.setColor(QPalette.ToolTipBase,     QColor("#E4E9F0"))
    pal.setColor(QPalette.ToolTipText,     QColor("#2D3748"))
    pal.setColor(QPalette.PlaceholderText, QColor("#8895A7"))
    pal.setColor(QPalette.Disabled, QPalette.WindowText, QColor("#8895A7"))
    pal.setColor(QPalette.Disabled, QPalette.Text,       QColor("#8895A7"))
    pal.setColor(QPalette.Disabled, QPalette.ButtonText, QColor("#8895A7"))
    app.setPalette(pal)


def apply_theme(app: QApplication) -> None:
    """İlk başlatmada Fusion + koyu palet uygular."""
    app.setStyle("Fusion")
    _apply_dark_palette(app)


def switch_theme(app: QApplication, theme: str, root_dir: Path) -> None:
    """
    Tema değişikliğinde paleti ve QSS'i günceller.
    main.py'de theme_manager.connect() ile bağlanır.
    """
    if theme == "light":
        _apply_light_palette(app)
        qss_path = root_dir / "assets" / "style_light.qss"
    else:
        _apply_dark_palette(app)
        qss_path = root_dir / "assets" / "style.qss"

    try:
        with open(qss_path, "r", encoding="utf-8") as f:
            app.setStyleSheet(f.read())
    except FileNotFoundError:
        app.setStyleSheet("")


# ══════════════════════════════════════════════════════════════════════════════
# Yardımcı
# ══════════════════════════════════════════════════════════════════════════════

def get_logs_dir() -> str:
    """Log klasörünün yolunu döndürür. Gerekirse oluşturur."""
    if getattr(_sys, "frozen", False):
        base = _os.path.dirname(_sys.executable)
    else:
        here = _os.path.dirname(_os.path.abspath(__file__))
        base = _os.path.dirname(here)
    logs = _os.path.join(base, "logs")
    _os.makedirs(logs, exist_ok=True)
    return logs
