"""
joystick_widget.py — X/Y joystick görselleştirici.
Tema farkındalıklı: ThemeManager üzerinden koyu/açık renk setleri.
"""
from __future__ import annotations

from collections import deque

from PySide6.QtCore import Qt, QPointF, QRectF
from PySide6.QtGui import (
    QPainter, QPen, QColor, QBrush, QRadialGradient, QFont,
)
from PySide6.QtWidgets import QWidget, QSizePolicy

from daco_ui.protocol.frames import StatusFrame
from theme.ui_utils import theme_manager

_DARK = {
    "bg":     QColor("#1E293B"),
    "panel":  QColor("#243447"),
    "border": QColor("#334155"),
    "grid":   QColor("#2D3F56"),
    "accent": QColor("#63B3ED"),
    "dot":    QColor("#FC8181"),
    "dim":    QColor("#475569"),
    "pos_x":  QColor("#63B3ED"),
    "neg_x":  QColor("#FC8181"),
    "pos_y":  QColor("#48BB78"),
    "neg_y":  QColor("#F6AD55"),
    "hex":    QColor("#4FD1C5"),
}

_LIGHT = {
    "bg":     QColor("#E0E5EC"),
    "panel":  QColor("#E4E9F0"),
    "border": QColor("#A3B1C6"),
    "grid":   QColor("#C8CDD4"),
    "accent": QColor("#3B6FB5"),
    "dot":    QColor("#C05621"),
    "dim":    QColor("#5A6A7E"),
    "pos_x":  QColor("#3B6FB5"),
    "neg_x":  QColor("#C05621"),
    "pos_y":  QColor("#2F855A"),
    "neg_y":  QColor("#C05621"),
    "hex":    QColor("#3B6FB5"),
}


class JoystickWidget(QWidget):
    """Gerçek zamanlı X/Y joystick görselleştiricisi."""

    def __init__(self, trail_length: int = 50, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.setMinimumSize(200, 300)

        self._trail_len = trail_length
        self._trail: deque[QPointF] = deque(maxlen=trail_length)

        self._x_norm: float = 0.0
        self._y_norm: float = 0.0
        self._x_val:  int   = 0
        self._y_val:  int   = 0
        self._calib_mode: bool = False

        self._c: dict = _DARK if theme_manager.current == "dark" else _LIGHT
        theme_manager.connect(self._on_theme)

    def _on_theme(self, theme: str) -> None:
        self._c = _DARK if theme == "dark" else _LIGHT
        self.update()

    def update_frame(self, frame: StatusFrame) -> None:
        self._x_norm = frame.x_norm
        self._y_norm = frame.y_norm
        self._x_val  = frame.x_adc
        self._y_val  = frame.y_adc
        self._calib_mode = frame.is_calibration_mode
        self._trail.append(QPointF(frame.x_norm, frame.y_norm))
        self.update()

    _VAL_H   = 24
    _TITLE_H = 20
    _BYTE_H  = 20
    _GAP     = 6
    _PAD     = 10

    def paintEvent(self, _event) -> None:  # noqa: N802
        with QPainter(self) as p:
            p.setRenderHint(QPainter.Antialiasing)
            c = self._c
            w, h = self.width(), self.height()
            p.fillRect(self.rect(), c["bg"])

            bottom_h = (self._VAL_H + self._GAP +
                        self._TITLE_H + self._GAP +
                        self._BYTE_H + self._GAP + self._PAD)
            avail = h - self._PAD - bottom_h
            side  = min(w - self._PAD * 2, avail)
            side  = max(side, 60)
            cx    = w / 2
            cy    = self._PAD + side / 2
            r     = side / 2

            p.setPen(QPen(c["border"], 2))
            p.setBrush(QBrush(c["panel"]))
            p.drawEllipse(QPointF(cx, cy), r, r)

            p.setPen(QPen(c["grid"], 1, Qt.DashLine))
            p.drawLine(int(cx - r), int(cy), int(cx + r), int(cy))
            p.drawLine(int(cx), int(cy - r), int(cx), int(cy + r))
            p.setPen(QPen(c["grid"], 1))
            for frac in (0.33, 0.66):
                pr = r * frac
                p.drawEllipse(QPointF(cx, cy), pr, pr)

            trail_list = list(self._trail)
            n = len(trail_list)
            for i, pt in enumerate(trail_list[:-1]):
                alpha = int(180 * (i / max(n - 1, 1)))
                dot_r = 2 + 2 * (i / max(n - 1, 1))
                color = QColor(c["accent"])
                color.setAlpha(alpha)
                px, py = self._to_px(pt.x(), pt.y(), cx, cy, r)
                p.setPen(Qt.NoPen)
                p.setBrush(QBrush(color))
                p.drawEllipse(QPointF(px, py), dot_r, dot_r)

            px, py = self._to_px(self._x_norm, self._y_norm, cx, cy, r)
            grad   = QRadialGradient(px, py, 9)
            grad.setColorAt(0.0, c["dot"].lighter(130))
            grad.setColorAt(1.0, c["dot"])
            p.setPen(QPen(c["dot"].darker(150), 1))
            p.setBrush(QBrush(grad))
            p.drawEllipse(QPointF(px, py), 9, 9)

            p.setPen(QPen(c["dim"], 1))
            p.drawLine(int(cx) - 5, int(cy), int(cx) + 5, int(cy))
            p.drawLine(int(cx), int(cy) - 5, int(cx), int(cy) + 5)

            y0 = int(cy + r) + self._GAP
            p.setFont(QFont("JetBrains Mono", 12, QFont.Bold))

            x_color = c["pos_x"] if self._x_norm >= 0 else c["neg_x"]
            p.setPen(x_color)
            p.drawText(
                QRectF(0, y0, w / 2, self._VAL_H), Qt.AlignCenter,
                f"X: {self._x_val:+5d} ({self._x_norm:+.2f})"
            )

            y_color = c["pos_y"] if self._y_norm >= 0 else c["neg_y"]
            p.setPen(y_color)
            p.drawText(
                QRectF(w / 2, y0, w / 2, self._VAL_H), Qt.AlignCenter,
                f"Y: {self._y_val:+5d} ({self._y_norm:+.2f})"
            )

            y1 = y0 + self._VAL_H + self._GAP
            title = "KALİBRASYON MODU" if self._calib_mode else "JOYSTICK"
            p.setPen(c["accent"])
            p.setFont(QFont("Inter", 11, QFont.Bold))
            p.drawText(QRectF(0, y1, w, self._TITLE_H), Qt.AlignCenter, title)

            y2 = y1 + self._TITLE_H + self._GAP
            p.setPen(c["hex"])
            p.setFont(QFont("JetBrains Mono", 12, QFont.Bold))
            fmt = "0x{:04X}" if self._calib_mode else "{:+5d}"
            p.drawText(
                QRectF(0, y2, w, self._BYTE_H), Qt.AlignCenter,
                f"X: {fmt.format(self._x_val)}  Y: {fmt.format(self._y_val)}"
            )

    @staticmethod
    def _to_px(xn: float, yn: float, cx: float, cy: float, r: float):
        max_r = r - 9
        return cx + xn * max_r, cy - yn * max_r
