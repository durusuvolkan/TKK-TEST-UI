"""
switch_widget.py — TKK Switch durum paneli.
SW3/SW5: 4-yön göstergesi | SW4: 2-yön | SW1/SW2/SW6/SW7: LED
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
    "bg":       QColor("#1E293B"),
    "panel":    QColor("#243447"),
    "border":   QColor("#334155"),
    "text":     QColor("#E2E8F0"),
    "dim":      QColor("#475569"),
    "accent":   QColor("#63B3ED"),
    "active":   QColor("#48BB78"),
    "label":    QColor("#94A3B8"),
}

_LIGHT = {
    "bg":       QColor("#E0E5EC"),
    "panel":    QColor("#E4E9F0"),
    "border":   QColor("#A3B1C6"),
    "text":     QColor("#2D3748"),
    "dim":      QColor("#C8CDD4"),
    "accent":   QColor("#3B6FB5"),
    "active":   QColor("#2F855A"),
    "label":    QColor("#5A6A7E"),
}

# Sabit boyutlar (piksel)
_TITLE_H    = 28
_DPAD_SIZE  = 190   # her d-pad bloğunun kare alanı
_BTN_W      = 58    # yön butonunun kısa kenarı
_BTN_L      = 50    # yön butonunun uzun kenarı
_BTN_R      = 8     # köşe yuvarlaklığı
_GAP        = 8     # merkez ile buton arası boşluk
_LED_R      = 14    # LED yarıçapı
_LED_ROW_H  = 60    # LED satır toplam yüksekliği
_SECTION_GAP = 12   # d-pad ile LED satırı arası


class SwitchWidget(QWidget):
    """TKK switch durumlarını görselleştirir."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.setMinimumSize(420, 320)

        self._sw1: bool = False
        self._sw2: bool = False
        self._sw3_up = self._sw3_down = self._sw3_left = self._sw3_right = False
        self._sw4_up = self._sw4_down = False
        self._sw5_up = self._sw5_down = self._sw5_left = self._sw5_right = False
        self._sw6: bool = False
        self._sw7: bool = False

        self._c: dict = _DARK if theme_manager.current == "dark" else _LIGHT
        theme_manager.connect(self._on_theme)

    def _on_theme(self, theme: str) -> None:
        self._c = _DARK if theme == "dark" else _LIGHT
        self.update()

    def update_frame(self, frame: StatusFrame) -> None:
        self._sw1 = frame.sw1
        self._sw2 = frame.sw2
        self._sw3_up    = frame.sw3_up
        self._sw3_down  = frame.sw3_down
        self._sw3_left  = frame.sw3_left
        self._sw3_right = frame.sw3_right
        self._sw4_up    = frame.sw4_up
        self._sw4_down  = frame.sw4_down
        self._sw5_up    = frame.sw5_up
        self._sw5_down  = frame.sw5_down
        self._sw5_left  = frame.sw5_left
        self._sw5_right = frame.sw5_right
        self._sw6 = frame.sw6
        self._sw7 = frame.sw7
        self.update()

    # ── Paint ─────────────────────────────────────────────────────────────

    def paintEvent(self, _event) -> None:  # noqa: N802
        with QPainter(self) as p:
            p.setRenderHint(QPainter.Antialiasing)
            c = self._c
            w, h = self.width(), self.height()
            p.fillRect(self.rect(), c["bg"])

            # ── Başlık ────────────────────────────────────────────────────
            p.setPen(c["accent"])
            p.setFont(QFont("Inter", 11, QFont.Bold))
            p.drawText(QRectF(0, 2, w, _TITLE_H), Qt.AlignCenter,
                        "DİJİTAL ANAHTARLAR")

            # ── D-pad alanı ───────────────────────────────────────────────
            # 3 sütuna böl: SW3 | SW4 | SW5
            dpad_top = _TITLE_H + 4
            col_w = w / 3.0

            # D-pad boyutunu widget genişliğine sığacak şekilde ölçekle
            max_dpad = min(col_w - 10, h * 0.58, _DPAD_SIZE)
            dpad_s = max(max_dpad, 105)

            cx0 = col_w * 0.5
            cx1 = col_w * 1.5
            cx2 = col_w * 2.5
            cy_dpad = dpad_top + dpad_s * 0.5

            self._draw_dpad4(p, cx0, cy_dpad, dpad_s, "SW3",
                             self._sw3_up, self._sw3_down,
                             self._sw3_left, self._sw3_right)
            self._draw_dpad2(p, cx1, cy_dpad, dpad_s, "SW4",
                             self._sw4_up, self._sw4_down)
            self._draw_dpad4(p, cx2, cy_dpad, dpad_s, "SW5",
                             self._sw5_up, self._sw5_down,
                             self._sw5_left, self._sw5_right)

            # ── LED satırı ────────────────────────────────────────────────
            led_cy = cy_dpad + dpad_s * 0.5 + _SECTION_GAP + 20 + _LED_R
            led_items = [
                ("SW1 / TRIG", self._sw1),
                ("SW2", self._sw2),
                ("SW6", self._sw6),
                ("SW7", self._sw7),
            ]
            led_col = w / len(led_items)
            for i, (name, val) in enumerate(led_items):
                lcx = led_col * i + led_col * 0.5
                self._draw_led(p, lcx, led_cy, name, val)

    # ── 4-yön D-pad ──────────────────────────────────────────────────────

    def _draw_dpad4(self, p: QPainter, cx, cy, size, label,
                    up, down, left, right) -> None:
        c = self._c
        half = size * 0.5
        # Buton boyutlarını size'a göre ölçekle
        bw = min(_BTN_W, size * 0.34)  # kısa kenar (genişlik)
        bl = min(_BTN_L, size * 0.30)  # uzun kenar (yükseklik)
        gap = _GAP

        # Arka plan kare panel
        p.setPen(QPen(c["border"], 1))
        p.setBrush(QBrush(c["panel"]))
        p.drawRoundedRect(
            QRectF(cx - half, cy - half, size, size), 10, 10)

        # Merkez nokta
        p.setPen(Qt.NoPen)
        p.setBrush(QBrush(c["border"]))
        p.drawEllipse(QPointF(cx, cy), 4, 4)

        # UP:    yatay dikdörtgen, merkezin üstünde
        self._draw_btn(p, cx - bw/2, cy - half + gap, bw, bl, up)
        # DOWN:  yatay dikdörtgen, merkezin altında
        self._draw_btn(p, cx - bw/2, cy + half - gap - bl, bw, bl, down)
        # LEFT:  dikey dikdörtgen, merkezin solunda
        self._draw_btn(p, cx - half + gap, cy - bw/2, bl, bw, left)
        # RIGHT: dikey dikdörtgen, merkezin sağında
        self._draw_btn(p, cx + half - gap - bl, cy - bw/2, bl, bw, right)

        # Etiket
        p.setPen(c["accent"])
        p.setFont(QFont("Inter", 10, QFont.Bold))
        p.drawText(QRectF(cx - half, cy + half + 4, size, 18),
                   Qt.AlignCenter, label)

    # ── 2-yön D-pad ──────────────────────────────────────────────────────

    def _draw_dpad2(self, p: QPainter, cx, cy, size, label,
                    up, down) -> None:
        c = self._c
        half = size * 0.5
        bw = min(_BTN_W, size * 0.34)
        bl = min(_BTN_L, size * 0.30)
        gap = _GAP

        # Arka plan dikdörtgen panel (dar)
        pw = bw + gap * 5
        p.setPen(QPen(c["border"], 1))
        p.setBrush(QBrush(c["panel"]))
        p.drawRoundedRect(
            QRectF(cx - pw/2, cy - half, pw, size), 10, 10)

        # Merkez nokta
        p.setPen(Qt.NoPen)
        p.setBrush(QBrush(c["border"]))
        p.drawEllipse(QPointF(cx, cy), 4, 4)

        # UP / DOWN
        self._draw_btn(p, cx - bw/2, cy - half + gap, bw, bl, up)
        self._draw_btn(p, cx - bw/2, cy + half - gap - bl, bw, bl, down)

        # Etiket
        p.setPen(c["accent"])
        p.setFont(QFont("Inter", 10, QFont.Bold))
        p.drawText(QRectF(cx - half, cy + half + 4, size, 18),
                   Qt.AlignCenter, label)

    # ── Tek buton ─────────────────────────────────────────────────────────

    def _draw_btn(self, p: QPainter, x, y, w, h, active: bool) -> None:
        c = self._c
        rect = QRectF(x, y, w, h)

        if active:
            p.setPen(QPen(c["active"], 2))
            fill = QColor(c["active"])
            fill.setAlpha(180)
            p.setBrush(QBrush(fill))
        else:
            p.setPen(QPen(c["border"], 1))
            p.setBrush(QBrush(c["dim"]))

        p.drawRoundedRect(rect, _BTN_R, _BTN_R)

    # ── LED göstergesi ────────────────────────────────────────────────────

    def _draw_led(self, p: QPainter, cx, cy, label: str, active: bool) -> None:
        c = self._c
        r = _LED_R

        if active:
            color = c["active"]
        else:
            color = c["dim"]

        # Glow
        if active:
            glow = QColor(color)
            glow.setAlpha(50)
            p.setPen(Qt.NoPen)
            p.setBrush(QBrush(glow))
            p.drawEllipse(QPointF(cx, cy), r + 6, r + 6)

        # Dış halka
        p.setPen(QPen(c["border"], 2))
        p.setBrush(QBrush(color))
        p.drawEllipse(QPointF(cx, cy), r, r)

        # İç parlak
        grad = QRadialGradient(cx - r * 0.25, cy - r * 0.25, r * 0.8)
        grad.setColorAt(0.0, color.lighter(170))
        grad.setColorAt(1.0, color)
        p.setPen(Qt.NoPen)
        p.setBrush(QBrush(grad))
        p.drawEllipse(QPointF(cx, cy), r * 0.7, r * 0.7)

        # Etiket
        p.setPen(c["text"] if active else c["label"])
        p.setFont(QFont("Inter", 8, QFont.Bold))
        p.drawText(QRectF(cx - 50, cy + r + 4, 100, 14),
                   Qt.AlignCenter, label)
