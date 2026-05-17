"""
graph_widget.py — Gerçek zamanlı X/Y zaman serisi grafiği (pyqtgraph)
UI_AGENT: Antialiased, kaydırmalı pencere, iki eğri (X kırmızı, Y mavi).
"""
from __future__ import annotations

import numpy as np
import pyqtgraph as pg

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor
from PySide6.QtWidgets import QWidget, QVBoxLayout, QLabel

from core.data_models import YaltesFrame


class GraphWidget(QWidget):
    """
    pyqtgraph tabanlı X/Y değeri zaman serisi.
    - Son `window` örnek gösterilir (kaydırmalı pencere).
    - X eğrisi: kırmızı (#E74C3C)
    - Y eğrisi: mavi (#3498DB)
    - ADC normalize değerleri (-1..+1) gösterilir.
    """

    def __init__(self, window: int = 200, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._window = window

        self._x_data: np.ndarray = np.zeros(window, dtype=np.float32)
        self._y_data: np.ndarray = np.zeros(window, dtype=np.float32)

        self._setup_ui()

    # ── UI kurulumu ────────────────────────────────────────────────────────

    def _setup_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(4)

        # Başlık
        title = QLabel("X / Y EKSENİ — ZAMAN SERİSİ")
        title.setObjectName("sectionTitle")
        title.setAlignment(Qt.AlignCenter)
        layout.addWidget(title)

        # pyqtgraph ayarları
        pg.setConfigOptions(antialias=True, background="#1A1A1A", foreground="#E0E0E0")

        self._plot = pg.PlotWidget()
        self._plot.setBackground("#1A1A1A")
        self._plot.showGrid(x=True, y=True, alpha=0.25)
        self._plot.setLabel("left",   "Normalize Değer", units="")
        self._plot.setLabel("bottom", "Örnek",           units="")
        self._plot.setYRange(-1.1, 1.1)
        self._plot.setMouseEnabled(x=False, y=False)

        # Eksen renkleri
        for ax in ("left", "bottom"):
            self._plot.getAxis(ax).setTextPen(pg.mkPen("#888888"))
            self._plot.getAxis(ax).setPen(pg.mkPen("#2A2A2A"))

        # Sıfır çizgisi
        self._plot.addLine(y=0, pen=pg.mkPen("#333333", width=1, style=Qt.DashLine))

        # Eğriler
        self._curve_x = self._plot.plot(
            pen=pg.mkPen("#E74C3C", width=2),
            name="X Ekseni",
        )
        self._curve_y = self._plot.plot(
            pen=pg.mkPen("#3498DB", width=2),
            name="Y Ekseni",
        )

        # Legend
        legend = self._plot.addLegend(offset=(10, 10))
        legend.setLabelTextColor("#E0E0E0")

        layout.addWidget(self._plot)

    # ── Dış API ────────────────────────────────────────────────────────────

    def update_frame(self, frame: YaltesFrame) -> None:
        """Yeni frame ile grafik verisini güncelle."""
        # Kaydırmalı tampon: en sona ekle, başı at
        self._x_data = np.roll(self._x_data, -1)
        self._y_data = np.roll(self._y_data, -1)
        self._x_data[-1] = frame.x_norm
        self._y_data[-1] = frame.y_norm

        x_axis = np.arange(self._window)
        self._curve_x.setData(x_axis, self._x_data)
        self._curve_y.setData(x_axis, self._y_data)

    def clear_data(self) -> None:
        """Grafik verisini sıfırla."""
        self._x_data[:] = 0
        self._y_data[:] = 0
        x_axis = np.arange(self._window)
        self._curve_x.setData(x_axis, self._x_data)
        self._curve_y.setData(x_axis, self._y_data)
