"""
neomorphic_theme.py — Evrensel PySide6 Neomorfik Tema Modülü.

Herhangi bir PySide6 projesine eklenebilir. İki tema destekler: dark / light.

Kullanım:
    from neomorphic_theme import NeomorphicTheme

    app = QApplication(sys.argv)
    theme = NeomorphicTheme(app)
    theme.apply("dark")       # veya "light"
    theme.toggle()            # koyu ↔ açık geçiş

    # Tema değişikliğinde bildirim almak için:
    theme.on_change(lambda t: print(f"Tema: {t}"))

    # Custom-painted widgetlar için renk sözlükleri:
    colors = NeomorphicTheme.colors("dark")   # dict döndürür
    qss    = NeomorphicTheme.qss("light")     # QSS string döndürür
"""
from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QPalette
from PySide6.QtWidgets import QApplication


# ══════════════════════════════════════════════════════════════════════════════
# RENK PALETLERİ
# ══════════════════════════════════════════════════════════════════════════════

DARK_COLORS = {
    # Temel yüzeyler
    "base":           "#1E293B",
    "surface":        "#243447",
    "inset":          "#1A2332",
    # Neomorfik gölgeler
    "shadow_light":   "#2D3F56",
    "shadow_dark":    "#111827",
    # Kenarlar
    "border":         "#334155",
    "separator":      "#334155",
    # Metin
    "text_primary":   "#E2E8F0",
    "text_secondary": "#94A3B8",
    "text_disabled":  "#64748B",
    "text_placeholder": "#64748B",
    # Vurgu renkleri
    "accent":         "#63B3ED",
    "success":        "#48BB78",
    "danger":         "#FC8181",
    "warning":        "#F6AD55",
    "info":           "#4FD1C5",
    # Öğe durumları
    "hover":          "#243447",
    "active":         "#48BB78",
    "dim":            "#475569",
    "highlight":      "#63B3ED",
    "highlight_text": "#FFFFFF",
}

LIGHT_COLORS = {
    # Temel yüzeyler
    "base":           "#E0E5EC",
    "surface":        "#E4E9F0",
    "inset":          "#D8DDE4",
    # Neomorfik gölgeler
    "shadow_light":   "#FFFFFF",
    "shadow_dark":    "#A3B1C6",
    # Kenarlar
    "border":         "#C8CDD4",
    "separator":      "#C8CDD4",
    # Metin
    "text_primary":   "#2D3748",
    "text_secondary": "#5A6A7E",
    "text_disabled":  "#8895A7",
    "text_placeholder": "#8895A7",
    # Vurgu renkleri
    "accent":         "#3B6FB5",
    "success":        "#2F855A",
    "danger":         "#C53030",
    "warning":        "#C05621",
    "info":           "#2B6CB0",
    # Öğe durumları
    "hover":          "#E4E9F0",
    "active":         "#2F855A",
    "dim":            "#C8CDD4",
    "highlight":      "#3B6FB5",
    "highlight_text": "#FFFFFF",
}

# Custom-painted widget'lar için hazır renk sözlükleri (QColor nesneleri)
_WIDGET_DARK = {
    "bg":       QColor(DARK_COLORS["base"]),
    "panel":    QColor(DARK_COLORS["surface"]),
    "border":   QColor(DARK_COLORS["border"]),
    "text":     QColor(DARK_COLORS["text_primary"]),
    "label":    QColor(DARK_COLORS["text_secondary"]),
    "dim":      QColor(DARK_COLORS["dim"]),
    "accent":   QColor(DARK_COLORS["accent"]),
    "active":   QColor(DARK_COLORS["active"]),
    "success":  QColor(DARK_COLORS["success"]),
    "danger":   QColor(DARK_COLORS["danger"]),
    "warning":  QColor(DARK_COLORS["warning"]),
    "info":     QColor(DARK_COLORS["info"]),
}

_WIDGET_LIGHT = {
    "bg":       QColor(LIGHT_COLORS["base"]),
    "panel":    QColor(LIGHT_COLORS["surface"]),
    "border":   QColor(LIGHT_COLORS["border"]),
    "text":     QColor(LIGHT_COLORS["text_primary"]),
    "label":    QColor(LIGHT_COLORS["text_secondary"]),
    "dim":      QColor(LIGHT_COLORS["dim"]),
    "accent":   QColor(LIGHT_COLORS["accent"]),
    "active":   QColor(LIGHT_COLORS["active"]),
    "success":  QColor(LIGHT_COLORS["success"]),
    "danger":   QColor(LIGHT_COLORS["danger"]),
    "warning":  QColor(LIGHT_COLORS["warning"]),
    "info":     QColor(LIGHT_COLORS["info"]),
}


# ══════════════════════════════════════════════════════════════════════════════
# QSS ŞABLONLARI
# ══════════════════════════════════════════════════════════════════════════════

_QSS_DARK = """
/* Neomorphic Dark Theme
   Base: {base} | Light: {shadow_light} | Dark: {shadow_dark}
*/

QWidget {{
    color: {text_primary};
    font-family: "Segoe UI", sans-serif;
    font-size: 13px;
    background-color: {base};
}}

/* ── Butonlar (raised) ──────────────────────────────────────────────────── */
QPushButton {{
    background-color: {base};
    border-top: 2px solid {shadow_light};
    border-left: 2px solid {shadow_light};
    border-bottom: 2px solid {shadow_dark};
    border-right: 2px solid {shadow_dark};
    border-radius: 10px;
    padding: 5px 14px;
    color: {text_primary};
    font-weight: 500;
}}

QPushButton:hover {{
    background-color: {surface};
}}

QPushButton:pressed {{
    background-color: {inset};
    border-top: 2px solid {shadow_dark};
    border-left: 2px solid {shadow_dark};
    border-bottom: 2px solid {shadow_light};
    border-right: 2px solid {shadow_light};
}}

QPushButton:disabled {{
    color: {text_disabled};
    background-color: {base};
}}

/* ── ComboBox ───────────────────────────────────────────────────────────── */
QComboBox {{
    background-color: {base};
    border-top: 2px solid {shadow_dark};
    border-left: 2px solid {shadow_dark};
    border-bottom: 2px solid {shadow_light};
    border-right: 2px solid {shadow_light};
    border-radius: 8px;
    padding: 4px 10px;
    color: {text_primary};
}}

QComboBox:focus {{
    border: 2px solid {accent};
}}

QComboBox::drop-down {{
    border: none;
    width: 20px;
}}

QComboBox QAbstractItemView {{
    background-color: {surface};
    border: 1px solid {border};
    selection-background-color: {accent};
    selection-color: {highlight_text};
    border-radius: 4px;
}}

/* ── LineEdit / SpinBox ─────────────────────────────────────────────────── */
QLineEdit, QSpinBox, QDoubleSpinBox {{
    background-color: {inset};
    border-top: 2px solid {shadow_dark};
    border-left: 2px solid {shadow_dark};
    border-bottom: 2px solid {shadow_light};
    border-right: 2px solid {shadow_light};
    border-radius: 8px;
    padding: 4px 8px;
    color: {text_primary};
}}

QLineEdit:focus, QSpinBox:focus, QDoubleSpinBox:focus {{
    border: 2px solid {accent};
}}

/* ── GroupBox (raised) ──────────────────────────────────────────────────── */
QGroupBox {{
    background-color: {base};
    border-top: 2px solid {shadow_light};
    border-left: 2px solid {shadow_light};
    border-bottom: 2px solid {shadow_dark};
    border-right: 2px solid {shadow_dark};
    border-radius: 12px;
    margin-top: 14px;
    padding: 8px;
    color: {text_secondary};
    font-size: 11px;
}}

QGroupBox::title {{
    subcontrol-origin: margin;
    left: 12px;
    color: {accent};
    font-weight: bold;
}}

/* ── Frame / Panel (raised) ─────────────────────────────────────────────── */
QFrame#panelFrame {{
    background-color: {base};
    border-top: 2px solid {shadow_light};
    border-left: 2px solid {shadow_light};
    border-bottom: 2px solid {shadow_dark};
    border-right: 2px solid {shadow_dark};
    border-radius: 12px;
}}

/* ── TabWidget ──────────────────────────────────────────────────────────── */
QTabWidget::pane {{
    background-color: {base};
    border-top: 2px solid {shadow_light};
    border-left: 2px solid {shadow_light};
    border-bottom: 2px solid {shadow_dark};
    border-right: 2px solid {shadow_dark};
    border-radius: 8px;
}}

QTabBar::tab {{
    background-color: {base};
    border: none;
    padding: 8px 16px;
    color: {text_secondary};
    border-top-left-radius: 8px;
    border-top-right-radius: 8px;
    margin-right: 2px;
}}

QTabBar::tab:selected {{
    background-color: {inset};
    color: {accent};
    font-weight: bold;
    border-top: 2px solid {shadow_dark};
    border-left: 2px solid {shadow_dark};
    border-right: 2px solid {shadow_light};
}}

QTabBar::tab:hover:!selected {{
    background-color: {surface};
    color: {text_primary};
}}

/* ── ScrollBar ──────────────────────────────────────────────────────────── */
QScrollBar:vertical {{
    background: {base};
    width: 10px;
    border-radius: 5px;
}}

QScrollBar::handle:vertical {{
    background: {dim};
    border-radius: 5px;
    min-height: 20px;
}}

QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
    height: 0;
}}

QScrollBar:horizontal {{
    background: {base};
    height: 10px;
    border-radius: 5px;
}}

QScrollBar::handle:horizontal {{
    background: {dim};
    border-radius: 5px;
    min-width: 20px;
}}

QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {{
    width: 0;
}}

/* ── Splitter ───────────────────────────────────────────────────────────── */
QSplitter::handle {{
    background-color: {border};
    width: 2px;
}}

/* ── Label ──────────────────────────────────────────────────────────────── */
QLabel {{
    background-color: transparent;
}}

/* ── Separator ──────────────────────────────────────────────────────────── */
QFrame[frameShape="4"], QFrame[frameShape="5"] {{
    color: {border};
}}

/* ── ProgressBar ────────────────────────────────────────────────────────── */
QProgressBar {{
    background-color: {inset};
    border-top: 2px solid {shadow_dark};
    border-left: 2px solid {shadow_dark};
    border-bottom: 2px solid {shadow_light};
    border-right: 2px solid {shadow_light};
    border-radius: 8px;
    text-align: center;
    color: {text_primary};
}}

QProgressBar::chunk {{
    background-color: {accent};
    border-radius: 6px;
}}

/* ── CheckBox / RadioButton ─────────────────────────────────────────────── */
QCheckBox, QRadioButton {{
    color: {text_primary};
    spacing: 8px;
}}

QCheckBox::indicator, QRadioButton::indicator {{
    width: 18px;
    height: 18px;
    border-top: 2px solid {shadow_dark};
    border-left: 2px solid {shadow_dark};
    border-bottom: 2px solid {shadow_light};
    border-right: 2px solid {shadow_light};
    border-radius: 4px;
    background-color: {base};
}}

QCheckBox::indicator:checked, QRadioButton::indicator:checked {{
    background-color: {accent};
    border-top: 2px solid {shadow_light};
    border-left: 2px solid {shadow_light};
    border-bottom: 2px solid {shadow_dark};
    border-right: 2px solid {shadow_dark};
}}

QRadioButton::indicator {{
    border-radius: 9px;
}}

/* ── Slider ─────────────────────────────────────────────────────────────── */
QSlider::groove:horizontal {{
    background-color: {inset};
    border-top: 2px solid {shadow_dark};
    border-left: 2px solid {shadow_dark};
    border-bottom: 2px solid {shadow_light};
    border-right: 2px solid {shadow_light};
    height: 8px;
    border-radius: 4px;
}}

QSlider::handle:horizontal {{
    background-color: {base};
    border-top: 2px solid {shadow_light};
    border-left: 2px solid {shadow_light};
    border-bottom: 2px solid {shadow_dark};
    border-right: 2px solid {shadow_dark};
    width: 18px;
    height: 18px;
    margin: -6px 0;
    border-radius: 9px;
}}

/* ── ToolTip ────────────────────────────────────────────────────────────── */
QToolTip {{
    background-color: {surface};
    color: {text_primary};
    border: 1px solid {border};
    border-radius: 6px;
    padding: 4px 8px;
}}
"""

_QSS_LIGHT = """
/* Neomorphic Light Theme
   Base: {base} | Light: {shadow_light} | Dark: {shadow_dark}
*/

QWidget {{
    color: {text_primary};
    font-family: "Segoe UI", sans-serif;
    font-size: 13px;
    background-color: {base};
}}

/* ── Butonlar (raised) ──────────────────────────────────────────────────── */
QPushButton {{
    background-color: {base};
    border-top: 2px solid {shadow_light};
    border-left: 2px solid {shadow_light};
    border-bottom: 2px solid {shadow_dark};
    border-right: 2px solid {shadow_dark};
    border-radius: 10px;
    padding: 5px 14px;
    color: {text_primary};
    font-weight: 500;
}}

QPushButton:hover {{
    background-color: {surface};
}}

QPushButton:pressed {{
    background-color: {inset};
    border-top: 2px solid {shadow_dark};
    border-left: 2px solid {shadow_dark};
    border-bottom: 2px solid {shadow_light};
    border-right: 2px solid {shadow_light};
}}

QPushButton:disabled {{
    color: {text_disabled};
    background-color: {base};
}}

/* ── ComboBox ───────────────────────────────────────────────────────────── */
QComboBox {{
    background-color: {base};
    border-top: 2px solid {shadow_dark};
    border-left: 2px solid {shadow_dark};
    border-bottom: 2px solid {shadow_light};
    border-right: 2px solid {shadow_light};
    border-radius: 8px;
    padding: 4px 10px;
    color: {text_primary};
}}

QComboBox:focus {{
    border: 2px solid {accent};
}}

QComboBox::drop-down {{
    border: none;
    width: 20px;
}}

QComboBox QAbstractItemView {{
    background-color: {surface};
    border: 1px solid {border};
    selection-background-color: {accent};
    selection-color: {highlight_text};
    border-radius: 4px;
}}

/* ── LineEdit / SpinBox ─────────────────────────────────────────────────── */
QLineEdit, QSpinBox, QDoubleSpinBox {{
    background-color: {inset};
    border-top: 2px solid {shadow_dark};
    border-left: 2px solid {shadow_dark};
    border-bottom: 2px solid {shadow_light};
    border-right: 2px solid {shadow_light};
    border-radius: 8px;
    padding: 4px 8px;
    color: {text_primary};
}}

QLineEdit:focus, QSpinBox:focus, QDoubleSpinBox:focus {{
    border: 2px solid {accent};
}}

/* ── GroupBox (raised) ──────────────────────────────────────────────────── */
QGroupBox {{
    background-color: {base};
    border-top: 2px solid {shadow_light};
    border-left: 2px solid {shadow_light};
    border-bottom: 2px solid {shadow_dark};
    border-right: 2px solid {shadow_dark};
    border-radius: 12px;
    margin-top: 14px;
    padding: 8px;
    color: {text_secondary};
    font-size: 11px;
}}

QGroupBox::title {{
    subcontrol-origin: margin;
    left: 12px;
    color: {accent};
    font-weight: bold;
}}

/* ── Frame / Panel (raised) ─────────────────────────────────────────────── */
QFrame#panelFrame {{
    background-color: {base};
    border-top: 2px solid {shadow_light};
    border-left: 2px solid {shadow_light};
    border-bottom: 2px solid {shadow_dark};
    border-right: 2px solid {shadow_dark};
    border-radius: 12px;
}}

/* ── TabWidget ──────────────────────────────────────────────────────────── */
QTabWidget::pane {{
    background-color: {base};
    border-top: 2px solid {shadow_light};
    border-left: 2px solid {shadow_light};
    border-bottom: 2px solid {shadow_dark};
    border-right: 2px solid {shadow_dark};
    border-radius: 8px;
}}

QTabBar::tab {{
    background-color: {base};
    border: none;
    padding: 8px 16px;
    color: {text_secondary};
    border-top-left-radius: 8px;
    border-top-right-radius: 8px;
    margin-right: 2px;
}}

QTabBar::tab:selected {{
    background-color: {inset};
    color: {accent};
    font-weight: bold;
    border-top: 2px solid {shadow_dark};
    border-left: 2px solid {shadow_dark};
    border-right: 2px solid {shadow_light};
}}

QTabBar::tab:hover:!selected {{
    background-color: {surface};
    color: {text_primary};
}}

/* ── ScrollBar ──────────────────────────────────────────────────────────── */
QScrollBar:vertical {{
    background: {base};
    width: 10px;
    border-radius: 5px;
}}

QScrollBar::handle:vertical {{
    background: {dim};
    border-radius: 5px;
    min-height: 20px;
}}

QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
    height: 0;
}}

QScrollBar:horizontal {{
    background: {base};
    height: 10px;
    border-radius: 5px;
}}

QScrollBar::handle:horizontal {{
    background: {dim};
    border-radius: 5px;
    min-width: 20px;
}}

QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {{
    width: 0;
}}

/* ── Splitter ───────────────────────────────────────────────────────────── */
QSplitter::handle {{
    background-color: {border};
    width: 2px;
}}

/* ── Label ──────────────────────────────────────────────────────────────── */
QLabel {{
    background-color: transparent;
}}

/* ── Separator ──────────────────────────────────────────────────────────── */
QFrame[frameShape="4"], QFrame[frameShape="5"] {{
    color: {border};
}}

/* ── ProgressBar ────────────────────────────────────────────────────────── */
QProgressBar {{
    background-color: {inset};
    border-top: 2px solid {shadow_dark};
    border-left: 2px solid {shadow_dark};
    border-bottom: 2px solid {shadow_light};
    border-right: 2px solid {shadow_light};
    border-radius: 8px;
    text-align: center;
    color: {text_primary};
}}

QProgressBar::chunk {{
    background-color: {accent};
    border-radius: 6px;
}}

/* ── CheckBox / RadioButton ─────────────────────────────────────────────── */
QCheckBox, QRadioButton {{
    color: {text_primary};
    spacing: 8px;
}}

QCheckBox::indicator, QRadioButton::indicator {{
    width: 18px;
    height: 18px;
    border-top: 2px solid {shadow_dark};
    border-left: 2px solid {shadow_dark};
    border-bottom: 2px solid {shadow_light};
    border-right: 2px solid {shadow_light};
    border-radius: 4px;
    background-color: {base};
}}

QCheckBox::indicator:checked, QRadioButton::indicator:checked {{
    background-color: {accent};
    border-top: 2px solid {shadow_light};
    border-left: 2px solid {shadow_light};
    border-bottom: 2px solid {shadow_dark};
    border-right: 2px solid {shadow_dark};
}}

QRadioButton::indicator {{
    border-radius: 9px;
}}

/* ── Slider ─────────────────────────────────────────────────────────────── */
QSlider::groove:horizontal {{
    background-color: {inset};
    border-top: 2px solid {shadow_dark};
    border-left: 2px solid {shadow_dark};
    border-bottom: 2px solid {shadow_light};
    border-right: 2px solid {shadow_light};
    height: 8px;
    border-radius: 4px;
}}

QSlider::handle:horizontal {{
    background-color: {base};
    border-top: 2px solid {shadow_light};
    border-left: 2px solid {shadow_light};
    border-bottom: 2px solid {shadow_dark};
    border-right: 2px solid {shadow_dark};
    width: 18px;
    height: 18px;
    margin: -6px 0;
    border-radius: 9px;
}}

/* ── ToolTip ────────────────────────────────────────────────────────────── */
QToolTip {{
    background-color: {surface};
    color: {text_primary};
    border: 1px solid {border};
    border-radius: 6px;
    padding: 4px 8px;
}}
"""


# ══════════════════════════════════════════════════════════════════════════════
# ANA SINIF
# ══════════════════════════════════════════════════════════════════════════════

class NeomorphicTheme:
    """
    PySide6 uygulamaları için neomorfik tema yöneticisi.

    Örnek kullanım:
        app = QApplication(sys.argv)
        theme = NeomorphicTheme(app)
        theme.apply("dark")
        theme.on_change(my_callback)
        theme.toggle()
    """

    def __init__(self, app: QApplication | None = None) -> None:
        self._app = app
        self._current: str = "dark"
        self._listeners: list = []

    @property
    def current(self) -> str:
        return self._current

    def apply(self, theme: str = "dark") -> None:
        if theme not in ("dark", "light"):
            return
        self._current = theme
        if self._app:
            self._app.setStyle("Fusion")
            self._apply_palette(theme)
            self._app.setStyleSheet(self.qss(theme))
        for cb in list(self._listeners):
            try:
                cb(theme)
            except Exception:
                pass

    def toggle(self) -> None:
        self.apply("light" if self._current == "dark" else "dark")

    def on_change(self, callback) -> None:
        if callback not in self._listeners:
            self._listeners.append(callback)

    def off_change(self, callback) -> None:
        if callback in self._listeners:
            self._listeners.remove(callback)

    # ── Statik yardımcılar ────────────────────────────────────────────────

    @staticmethod
    def palette(theme: str) -> dict[str, str]:
        """Tema renk paletini string dict olarak döndürür."""
        return dict(DARK_COLORS if theme == "dark" else LIGHT_COLORS)

    @staticmethod
    def colors(theme: str) -> dict[str, QColor]:
        """Custom-painted widget'lar için QColor sözlüğü döndürür."""
        return dict(_WIDGET_DARK if theme == "dark" else _WIDGET_LIGHT)

    @staticmethod
    def qss(theme: str) -> str:
        """Hazır QSS string döndürür."""
        palette = DARK_COLORS if theme == "dark" else LIGHT_COLORS
        template = _QSS_DARK if theme == "dark" else _QSS_LIGHT
        return template.format(**palette)

    @staticmethod
    def color(theme: str, key: str) -> QColor:
        """Tek bir renk anahtarını QColor olarak döndürür."""
        src = DARK_COLORS if theme == "dark" else LIGHT_COLORS
        return QColor(src.get(key, "#FF00FF"))

    # ── Palet uygulama ────────────────────────────────────────────────────

    def _apply_palette(self, theme: str) -> None:
        if not self._app:
            return
        c = DARK_COLORS if theme == "dark" else LIGHT_COLORS
        pal = QPalette()
        pal.setColor(QPalette.Window,          QColor(c["base"]))
        pal.setColor(QPalette.WindowText,      QColor(c["text_primary"]))
        pal.setColor(QPalette.Base,            QColor(c["surface"]))
        pal.setColor(QPalette.AlternateBase,   QColor(c["inset"]))
        pal.setColor(QPalette.Text,            QColor(c["text_primary"]))
        pal.setColor(QPalette.BrightText,      QColor("#FFFFFF"))
        pal.setColor(QPalette.Button,          QColor(c["base"]))
        pal.setColor(QPalette.ButtonText,      QColor(c["text_primary"]))
        pal.setColor(QPalette.Highlight,       QColor(c["highlight"]))
        pal.setColor(QPalette.HighlightedText, QColor(c["highlight_text"]))
        pal.setColor(QPalette.Link,            QColor(c["accent"]))
        pal.setColor(QPalette.ToolTipBase,     QColor(c["surface"]))
        pal.setColor(QPalette.ToolTipText,     QColor(c["text_primary"]))
        pal.setColor(QPalette.PlaceholderText, QColor(c["text_placeholder"]))
        pal.setColor(QPalette.Disabled, QPalette.WindowText, QColor(c["text_disabled"]))
        pal.setColor(QPalette.Disabled, QPalette.Text,       QColor(c["text_disabled"]))
        pal.setColor(QPalette.Disabled, QPalette.ButtonText, QColor(c["text_disabled"]))
        self._app.setPalette(pal)


# ══════════════════════════════════════════════════════════════════════════════
# BAĞIMSIZ FONKSİYONLAR (app nesnesi olmadan kullanım için)
# ══════════════════════════════════════════════════════════════════════════════

def get_qss(theme: str) -> str:
    """QSS string üretir — dosyaya yazmak veya doğrudan uygulamak için."""
    return NeomorphicTheme.qss(theme)


def get_colors(theme: str) -> dict[str, QColor]:
    """QPainter ile çizim yapan widget'lar için QColor sözlüğü."""
    return NeomorphicTheme.colors(theme)


def get_palette(theme: str) -> dict[str, str]:
    """Renk hex değerlerini string olarak döndürür."""
    return NeomorphicTheme.palette(theme)
