"""
digital_inputs_panel.py — Aktif dijital giriş LED göstergesi.

SwitchWidget'taki LED tasarımıyla aynı görünüm:
glow + dış halka + iç radial gradient + etiket.
"""
from __future__ import annotations

from PySide6.QtCore import Qt, QRectF, QPointF
from PySide6.QtGui import (
    QPainter, QColor, QFont, QBrush, QPen, QRadialGradient,
)
from PySide6.QtWidgets import QWidget, QSizePolicy

from daco_ui.protocol.frames import StatusFrame
from theme.ui_utils import theme_manager

_DARK = {
    "bg":      QColor("#1E293B"),
    "border":  QColor("#334155"),
    "on":      QColor("#48BB78"),
    "off":     QColor("#334155"),
    "text_on": QColor("#E2E8F0"),
    "text_off": QColor("#64748B"),
    "title":   QColor("#63B3ED"),
}

_LIGHT = {
    "bg":      QColor("#E0E5EC"),
    "border":  QColor("#A3B1C6"),
    "on":      QColor("#2F855A"),
    "off":     QColor("#C8CDD4"),
    "text_on": QColor("#2D3748"),
    "text_off": QColor("#8895A7"),
    "title":   QColor("#3B6FB5"),
}

# Bit tanımları: sadece aktif kullanılan bitler (byte_idx 1-3, bit, etiket)
_BIT_DEFS = [
    (1, 4, "SW1"),  (2, 4, "SW2"),  (1, 3, "SW4↑"), (1, 2, "SW4↓"),
    (2, 2, "SW6"),  (2, 0, "SW7"),  (3, 7, "SW3↑"), (3, 6, "SW3↓"),
    (3, 5, "SW3←"), (3, 4, "SW3→"), (3, 3, "SW5↑"), (3, 2, "SW5↓"),
    (3, 1, "SW5←"), (3, 0, "SW5→"),
]

_COLS = 4
_TITLE_H = 22


class DigitalInputsPanel(QWidget):
    """Aktif dijital giriş durumlarını LED göstergesi olarak çizer."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.setMinimumSize(180, 140)

        self._d1 = 0
        self._d2 = 0
        self._d3 = 0

        self._c = _DARK if theme_manager.current == "dark" else _LIGHT
        theme_manager.connect(self._on_theme)

    def _on_theme(self, theme: str) -> None:
        self._c = _DARK if theme == "dark" else _LIGHT
        self.update()

    def update_frame(self, frame: StatusFrame) -> None:
        self._d1 = frame.digital1
        self._d2 = frame.digital2
        self._d3 = frame.digital3
        self.update()

    def _bit_value(self, byte_idx: int, bit: int) -> bool:
        b = [0, self._d1, self._d2, self._d3][byte_idx]
        return bool(b >> bit & 1)

    def paintEvent(self, _event) -> None:  # noqa: N802
        with QPainter(self) as p:
            p.setRenderHint(QPainter.Antialiasing)
            c = self._c
            w, h = self.width(), self.height()
            p.fillRect(self.rect(), c["bg"])

            # Başlık
            p.setPen(c["title"])
            p.setFont(QFont("Inter", 10, QFont.Bold))
            p.drawText(QRectF(0, 2, w, _TITLE_H), Qt.AlignCenter, "DİJİTAL GİRİŞLER")

            # Grid hesapla
            rows = (len(_BIT_DEFS) + _COLS - 1) // _COLS
            pad_x = 6
            pad_y = 4
            area_w = w - pad_x * 2
            area_h = h - _TITLE_H - pad_y
            cell_w = area_w / _COLS
            cell_h = area_h / rows

            # LED yarıçapını hücreye sığacak şekilde hesapla
            led_r = min(cell_w, cell_h) * 0.28
            label_h = 12

            for idx, (byte_idx, bit, label) in enumerate(_BIT_DEFS):
                row = idx // _COLS
                col = idx % _COLS
                cx = pad_x + col * cell_w + cell_w / 2
                cy = _TITLE_H + pad_y + row * cell_h + (cell_h - label_h) / 2

                val = self._bit_value(byte_idx, bit)
                color = c["on"] if val else c["off"]

                # Glow (aktifken)
                if val:
                    glow = QColor(color)
                    glow.setAlpha(50)
                    p.setPen(Qt.NoPen)
                    p.setBrush(QBrush(glow))
                    p.drawEllipse(QPointF(cx, cy), led_r + 5, led_r + 5)

                # Dış halka
                p.setPen(QPen(c["border"], 2))
                p.setBrush(QBrush(color))
                p.drawEllipse(QPointF(cx, cy), led_r, led_r)

                # İç parlak gradient
                grad = QRadialGradient(cx - led_r * 0.25, cy - led_r * 0.25, led_r * 0.8)
                grad.setColorAt(0.0, color.lighter(170))
                grad.setColorAt(1.0, color)
                p.setPen(Qt.NoPen)
                p.setBrush(QBrush(grad))
                p.drawEllipse(QPointF(cx, cy), led_r * 0.7, led_r * 0.7)

                # Etiket
                txt_color = c["text_on"] if val else c["text_off"]
                p.setPen(txt_color)
                p.setFont(QFont("Inter", 9, QFont.Bold))
                p.drawText(
                    QRectF(cx - cell_w / 2, cy + led_r + 3, cell_w, label_h),
                    Qt.AlignCenter, label
                )
