"""
analog_inputs_panel.py — X/Y eksen değerleri paneli.
Ham fitted değer, normalize değer ve bar göstergesi içerir.
"""
from __future__ import annotations

from PySide6.QtCore import Qt, QRectF
from PySide6.QtGui import QPainter, QColor, QFont, QBrush, QPen, QLinearGradient
from PySide6.QtWidgets import QWidget, QSizePolicy

from daco_ui.protocol.frames import StatusFrame
from theme.ui_utils import theme_manager

_DARK = {
    "bg":     QColor("#1E293B"),
    "panel":  QColor("#243447"),
    "border": QColor("#334155"),
    "text":   QColor("#E2E8F0"),
    "accent": QColor("#63B3ED"),
    "bar_x":  QColor("#63B3ED"),
    "bar_y":  QColor("#48BB78"),
    "bar_bg": QColor("#334155"),
    "label":  QColor("#94A3B8"),
    "value":  QColor("#4FD1C5"),
    "calib":  QColor("#F6AD55"),
}

_LIGHT = {
    "bg":     QColor("#E0E5EC"),
    "panel":  QColor("#E4E9F0"),
    "border": QColor("#A3B1C6"),
    "text":   QColor("#2D3748"),
    "accent": QColor("#3B6FB5"),
    "bar_x":  QColor("#3B6FB5"),
    "bar_y":  QColor("#2F855A"),
    "bar_bg": QColor("#C8CDD4"),
    "label":  QColor("#5A6A7E"),
    "value":  QColor("#3B6FB5"),
    "calib":  QColor("#C05621"),
}


class AnalogInputsPanel(QWidget):
    """X ve Y eksen analog değerlerini bar grafiği ile gösterir."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)
        self.setMinimumSize(180, 140)
        self.setMaximumHeight(180)

        self._x_val   = 0
        self._y_val   = 0
        self._x_norm  = 0.0
        self._y_norm  = 0.0
        self._calib   = False

        self._c = _DARK if theme_manager.current == "dark" else _LIGHT
        theme_manager.connect(self._on_theme)

    def _on_theme(self, theme: str) -> None:
        self._c = _DARK if theme == "dark" else _LIGHT
        self.update()

    def update_frame(self, frame: StatusFrame) -> None:
        self._x_val  = frame.x_adc
        self._y_val  = frame.y_adc
        self._x_norm = frame.x_norm
        self._y_norm = frame.y_norm
        self._calib  = frame.is_calibration_mode
        self.update()

    def paintEvent(self, _event) -> None:  # noqa: N802
        with QPainter(self) as p:
            p.setRenderHint(QPainter.Antialiasing)
            c = self._c
            w, h = self.width(), self.height()
            p.fillRect(self.rect(), c["bg"])

            # Başlık
            title = "KALİBRASYON — HAM ADC" if self._calib else "ANALOG GİRİŞLER"
            p.setPen(c["calib"] if self._calib else c["accent"])
            p.setFont(QFont("Inter", 11, QFont.Bold))
            p.drawText(QRectF(0, 4, w, 20), Qt.AlignCenter, title)

            # Bar + değer — X ve Y
            bar_h    = 28
            bar_gap  = 16
            pad_x    = 48
            bar_y1   = 32
            bar_y2   = bar_y1 + bar_h + bar_gap
            bar_w    = w - pad_x * 2

            for axis, norm, val, color, label, bar_y in [
                ("X", self._x_norm, self._x_val, c["bar_x"], "X", bar_y1),
                ("Y", self._y_norm, self._y_val, c["bar_y"], "Y", bar_y2),
            ]:
                # Etiket
                p.setPen(c["label"])
                p.setFont(QFont("Inter", 10, QFont.Bold))
                p.drawText(QRectF(0, bar_y + 6, pad_x - 4, bar_h - 12), Qt.AlignRight | Qt.AlignVCenter, label)

                # Bar arka planı
                bg_rect = QRectF(pad_x, bar_y, bar_w, bar_h)
                p.setPen(QPen(c["border"], 1))
                p.setBrush(QBrush(c["bar_bg"]))
                p.drawRoundedRect(bg_rect, 4, 4)

                # Merkez çizgisi
                mid_x = pad_x + bar_w / 2
                p.setPen(QPen(c["border"].darker(130), 1, Qt.DashLine))
                p.drawLine(int(mid_x), int(bar_y), int(mid_x), int(bar_y + bar_h))

                # Değer barı
                fill_w = abs(norm) * (bar_w / 2)
                if norm >= 0:
                    fill_rect = QRectF(mid_x, bar_y + 2, fill_w, bar_h - 4)
                else:
                    fill_rect = QRectF(mid_x - fill_w, bar_y + 2, fill_w, bar_h - 4)

                grad = QLinearGradient(fill_rect.topLeft(), fill_rect.topRight())
                grad.setColorAt(0, color.lighter(120))
                grad.setColorAt(1, color)
                p.setPen(Qt.NoPen)
                p.setBrush(QBrush(grad))
                p.drawRoundedRect(fill_rect, 3, 3)

                # Sayısal değer
                val_str = f"0x{val:04X} ({val})" if self._calib else f"{val:+5d} ({norm:+.2f})"
                p.setPen(c["value"])
                p.setFont(QFont("JetBrains Mono", 10, QFont.Bold))
                p.drawText(
                    QRectF(pad_x + bar_w + 4, bar_y, w - pad_x * 2 - bar_w, bar_h),
                    Qt.AlignLeft | Qt.AlignVCenter, val_str
                )
