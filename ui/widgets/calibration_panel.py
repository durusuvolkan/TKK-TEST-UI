"""
calibration_panel.py — CAN tabanl�� adım-adım kalibrasyon paneli.

Wizard tarzı: her adımda kullanıcıya ne yapması gerektiğini gösterir,
adım numarası ve ilerleme çubuğu ile takip sağlar.
"""
from __future__ import annotations

from PySide6.QtCore import Qt, Slot
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QGridLayout,
    QLabel, QPushButton, QComboBox, QFrame, QGroupBox,
    QLineEdit, QProgressBar,
)

from daco_ui.can_io.can_worker import (
    CanWorker, list_can_interfaces, list_can_channels, CAN_AVAILABLE,
)
from daco_ui.services.calibration_service import CalibrationService, CalibState


# Adım tanımları: (durum, adım no, başlık, talimat)
_STEPS = [
    (CalibState.CAPTURE_MID,  1, "ORTA NOKTA",
     "Joystick'i serbest bırakın.\nOrta konumda sabit kaldığından emin olun."),
    (CalibState.CAPTURE_XMIN, 2, "X MİNİMUM",
     "Joystick'i tamamen SOL'a itin\nve basılı tutun."),
    (CalibState.CAPTURE_XMAX, 3, "X MAKSİMUM",
     "Joystick'i tamamen SAĞ'a itin\nve basılı tutun."),
    (CalibState.CAPTURE_YMIN, 4, "Y MİNİMUM",
     "Joystick'i tamamen AŞAĞI itin\nve basılı tutun."),
    (CalibState.CAPTURE_YMAX, 5, "Y MAKSİMUM",
     "Joystick'i tamamen YUKARI itin\nve basılı tutun."),
]

_TOTAL_STEPS = len(_STEPS)


class CalibrationPanel(QWidget):
    """CAN bağlantısı + adım-adım kalibrasyon wizard."""

    def __init__(self, can_worker: CanWorker, calib_svc: CalibrationService,
                 parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._can = can_worker
        self._svc = calib_svc
        self._setup_ui()
        self._connect_signals()
        self._update_state(CalibState.IDLE)
        self._update_can_status(False)

    def _setup_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(8, 8, 8, 8)
        root.setSpacing(6)

        # ═══ Başlık ═══
        title = QLabel("KALİBRASYON (CAN)")
        title.setAlignment(Qt.AlignCenter)
        title.setObjectName("sectionTitle")
        root.addWidget(title)

        root.addWidget(self._h_rule())

        # ═══ CAN Bağlantı ═══
        grp_can = QGroupBox("CAN Bağlantısı")
        can_grid = QGridLayout(grp_can)
        can_grid.setSpacing(4)

        can_grid.addWidget(QLabel("Arayüz:"), 0, 0)
        self._cmb_interface = QComboBox()
        self._cmb_interface.setObjectName("canCombo")
        self._cmb_interface.addItems(list_can_interfaces())
        self._cmb_interface.setCurrentText("pcan")
        self._cmb_interface.currentTextChanged.connect(self._on_interface_changed)
        can_grid.addWidget(self._cmb_interface, 0, 1)

        can_grid.addWidget(QLabel("Kanal:"), 1, 0)
        self._cmb_channel = QComboBox()
        self._cmb_channel.setObjectName("canCombo")
        self._on_interface_changed(self._cmb_interface.currentText())
        can_grid.addWidget(self._cmb_channel, 1, 1)

        can_grid.addWidget(QLabel("Bitrate:"), 2, 0)
        self._cmb_bitrate = QComboBox()
        self._cmb_bitrate.setObjectName("canCombo")
        self._cmb_bitrate.addItems(["125000", "250000", "500000", "1000000"])
        self._cmb_bitrate.setCurrentText("500000")
        can_grid.addWidget(self._cmb_bitrate, 2, 1)

        can_grid.addWidget(QLabel("TX ID:"), 3, 0)
        self._txt_tx_id = QLineEdit("0x100")
        self._txt_tx_id.setMaximumWidth(80)
        can_grid.addWidget(self._txt_tx_id, 3, 1)

        can_grid.addWidget(QLabel("RX ID:"), 4, 0)
        self._txt_rx_id = QLineEdit("0x101")
        self._txt_rx_id.setMaximumWidth(80)
        can_grid.addWidget(self._txt_rx_id, 4, 1)

        btn_can_row = QHBoxLayout()
        self._btn_can_connect = QPushButton("Bağlan")
        self._btn_can_connect.setObjectName("startBtn")
        self._btn_can_connect.clicked.connect(self._on_can_connect)
        btn_can_row.addWidget(self._btn_can_connect)

        self._lbl_can_status = QLabel("● Bağlı değil")
        self._lbl_can_status.setObjectName("statusLabel")
        btn_can_row.addWidget(self._lbl_can_status)
        btn_can_row.addStretch()
        can_grid.addLayout(btn_can_row, 5, 0, 1, 2)

        if not CAN_AVAILABLE:
            warn = QLabel("⚠ python-can kurulu değil:\npip install python-can")
            warn.setObjectName("errorLabel")
            warn.setWordWrap(True)
            can_grid.addWidget(warn, 6, 0, 1, 2)

        root.addWidget(grp_can)

        root.addWidget(self._h_rule())

        # ═══ Kalibrasyon Wizard ═══
        grp_wizard = QGroupBox("Kalibrasyon Adımları")
        wiz_lay = QVBoxLayout(grp_wizard)
        wiz_lay.setSpacing(6)

        # İlerleme çubuğu
        self._progress = QProgressBar()
        self._progress.setRange(0, _TOTAL_STEPS)
        self._progress.setValue(0)
        self._progress.setTextVisible(True)
        self._progress.setFormat("Adım %v / %m")
        wiz_lay.addWidget(self._progress)

        # Adım başlığı
        self._lbl_step_title = QLabel("—")
        self._lbl_step_title.setAlignment(Qt.AlignCenter)
        self._lbl_step_title.setObjectName("sectionTitle")
        wiz_lay.addWidget(self._lbl_step_title)

        # Talimat
        self._lbl_instruction = QLabel("Kalibrasyonu başlatmak için\n'Başlat' butonuna basın.")
        self._lbl_instruction.setAlignment(Qt.AlignCenter)
        self._lbl_instruction.setObjectName("calibStateLabel")
        self._lbl_instruction.setWordWrap(True)
        self._lbl_instruction.setMinimumHeight(50)
        wiz_lay.addWidget(self._lbl_instruction)

        # Canlı X/Y gösterge
        live_row = QHBoxLayout()
        live_row.setSpacing(12)

        self._lbl_x = QLabel("X: —")
        self._lbl_x.setObjectName("calibValue")
        self._lbl_x.setAlignment(Qt.AlignCenter)
        live_row.addWidget(self._lbl_x)

        self._lbl_y = QLabel("Y: —")
        self._lbl_y.setObjectName("calibValue")
        self._lbl_y.setAlignment(Qt.AlignCenter)
        live_row.addWidget(self._lbl_y)

        wiz_lay.addLayout(live_row)

        root.addWidget(grp_wizard)

        # ═══ Kaydedilen Değerler ═══
        grp_saved = QGroupBox("Kaydedilen Değerler")
        saved_grid = QGridLayout(grp_saved)
        saved_grid.setSpacing(4)

        # X satırı
        saved_grid.addWidget(QLabel(""), 0, 0)
        saved_grid.addWidget(self._col_header("Mid"), 0, 1)
        saved_grid.addWidget(self._col_header("Min"), 0, 2)
        saved_grid.addWidget(self._col_header("Max"), 0, 3)

        saved_grid.addWidget(QLabel("X:"), 1, 0)
        self._lbl_xmid = QLabel("—")
        self._lbl_xmid.setObjectName("calibValue")
        saved_grid.addWidget(self._lbl_xmid, 1, 1)
        self._lbl_xmin = QLabel("—")
        self._lbl_xmin.setObjectName("calibValue")
        saved_grid.addWidget(self._lbl_xmin, 1, 2)
        self._lbl_xmax = QLabel("—")
        self._lbl_xmax.setObjectName("calibValue")
        saved_grid.addWidget(self._lbl_xmax, 1, 3)

        saved_grid.addWidget(QLabel("Y:"), 2, 0)
        self._lbl_ymid = QLabel("—")
        self._lbl_ymid.setObjectName("calibValue")
        saved_grid.addWidget(self._lbl_ymid, 2, 1)
        self._lbl_ymin = QLabel("—")
        self._lbl_ymin.setObjectName("calibValue")
        saved_grid.addWidget(self._lbl_ymin, 2, 2)
        self._lbl_ymax = QLabel("—")
        self._lbl_ymax.setObjectName("calibValue")
        saved_grid.addWidget(self._lbl_ymax, 2, 3)

        # CAN'a gönderim durumu
        self._lbl_send_status = QLabel("")
        self._lbl_send_status.setAlignment(Qt.AlignCenter)
        self._lbl_send_status.setWordWrap(True)
        saved_grid.addWidget(self._lbl_send_status, 3, 0, 1, 4)

        root.addWidget(grp_saved)

        root.addStretch()

        # ═══ Kontrol Butonları ═══
        btn_row = QHBoxLayout()

        self._btn_start = QPushButton("Başlat")
        self._btn_start.setObjectName("startBtn")
        self._btn_start.clicked.connect(self._on_start)

        self._btn_next = QPushButton("Kaydet ve İleri →")
        self._btn_next.setObjectName("nextBtn")
        self._btn_next.setEnabled(False)
        self._btn_next.clicked.connect(self._on_next)

        self._btn_cancel = QPushButton("İptal")
        self._btn_cancel.setObjectName("cancelBtn")
        self._btn_cancel.setEnabled(False)
        self._btn_cancel.clicked.connect(self._svc.cancel)

        btn_row.addWidget(self._btn_start)
        btn_row.addWidget(self._btn_next)
        btn_row.addWidget(self._btn_cancel)
        root.addLayout(btn_row)

    def _connect_signals(self) -> None:
        self._svc.state_changed.connect(self._update_state)
        self._svc.live_xy.connect(self._on_live_xy)
        self._svc.calibration_done.connect(self._on_done)
        self._svc.calibration_error.connect(self._on_error)
        self._can.connected.connect(self._update_can_status)

    # ── CAN Bağlantı ─────────────────────────────────────────────────────

    @Slot(str)
    def _on_interface_changed(self, interface: str) -> None:
        self._cmb_channel.clear()
        self._cmb_channel.addItems(list_can_channels(interface))

    @Slot()
    def _on_can_connect(self) -> None:
        if self._can.is_connected:
            self._can.disconnect_bus()
        else:
            interface = self._cmb_interface.currentText()
            channel = self._cmb_channel.currentText()
            bitrate = int(self._cmb_bitrate.currentText())
            try:
                tx_id = int(self._txt_tx_id.text(), 0)
                rx_id = int(self._txt_rx_id.text(), 0)
            except ValueError:
                tx_id, rx_id = 0x100, 0x101
            self._can.configure(interface, channel, bitrate, tx_id, rx_id)
            self._can.connect_bus()

    @Slot(bool)
    def _update_can_status(self, connected: bool) -> None:
        if connected:
            self._lbl_can_status.setText("● Bağlı")
            self._lbl_can_status.setStyleSheet("color: #48BB78; font-weight: bold;")
            self._btn_can_connect.setText("Kes")
            self._btn_start.setEnabled(True)
            self._set_can_controls_enabled(False)
        else:
            self._lbl_can_status.setText("● Bağlı değil")
            self._lbl_can_status.setStyleSheet("color: #FC8181;")
            self._btn_can_connect.setText("Bağlan")
            self._btn_start.setEnabled(False)
            self._set_can_controls_enabled(True)

    def _set_can_controls_enabled(self, enabled: bool) -> None:
        self._cmb_interface.setEnabled(enabled)
        self._cmb_channel.setEnabled(enabled)
        self._cmb_bitrate.setEnabled(enabled)
        self._txt_tx_id.setEnabled(enabled)
        self._txt_rx_id.setEnabled(enabled)

    # ── Kalibrasyon Wizard ────────────────────────────────────────────────

    @Slot()
    def _on_start(self) -> None:
        self._clear_saved()
        self._lbl_send_status.setText("")
        self._svc.start()

    @Slot()
    def _on_next(self) -> None:
        s = self._svc.state
        if s == CalibState.CAPTURE_MID:
            self._lbl_xmid.setText(self._fmt_val(self._lbl_x.text()))
            self._lbl_ymid.setText(self._fmt_val(self._lbl_y.text()))
            self._svc.capture_mid()
        elif s == CalibState.CAPTURE_XMIN:
            self._lbl_xmin.setText(self._fmt_val(self._lbl_x.text()))
            self._svc.capture_xmin()
        elif s == CalibState.CAPTURE_XMAX:
            self._lbl_xmax.setText(self._fmt_val(self._lbl_x.text()))
            self._svc.capture_xmax()
            self._lbl_send_status.setText("→ X kalibrasyon CAN'a gönderildi")
            self._lbl_send_status.setStyleSheet("color: #48BB78;")
        elif s == CalibState.CAPTURE_YMIN:
            self._lbl_ymin.setText(self._fmt_val(self._lbl_y.text()))
            self._svc.capture_ymin()
        elif s == CalibState.CAPTURE_YMAX:
            self._lbl_ymax.setText(self._fmt_val(self._lbl_y.text()))
            self._svc.capture_ymax()
            self._lbl_send_status.setText("→ Y kalibrasyon CAN'a gönderildi\n→ Flash'a kaydedildi")
            self._lbl_send_status.setStyleSheet("color: #48BB78;")

    @Slot(object)
    def _update_state(self, state: CalibState) -> None:
        is_active = self._svc.is_active
        can_next = state in (
            CalibState.CAPTURE_MID, CalibState.CAPTURE_XMIN, CalibState.CAPTURE_XMAX,
            CalibState.CAPTURE_YMIN, CalibState.CAPTURE_YMAX,
        )

        # Progress ve adım bilgisi güncelle
        step_info = self._get_step_info(state)
        if step_info:
            step_no, title, instruction = step_info
            self._progress.setValue(step_no)
            self._lbl_step_title.setText(f"Adım {step_no}/{_TOTAL_STEPS}: {title}")
            self._lbl_instruction.setText(instruction)
        elif state == CalibState.IDLE:
            self._progress.setValue(0)
            self._lbl_step_title.setText("—")
            self._lbl_instruction.setText(
                "Kalibrasyonu başlatmak için\n'Başlat' butonuna basın.")
        elif state == CalibState.START_SENT:
            self._progress.setValue(0)
            self._lbl_step_title.setText("Bağlanıyor...")
            self._lbl_instruction.setText(
                "CAN üzerinden kalibrasyon komutu gönderildi.\nMCU yanıtı bekleniyor...")
        elif state == CalibState.DONE:
            self._progress.setValue(_TOTAL_STEPS)
            self._lbl_step_title.setText("TAMAMLANDI")
            self._lbl_instruction.setText(
                "Kalibrasyon başarıyla tamamlandı.\n"
                "Değerler MCU flash'ına kaydedildi.")
        elif state == CalibState.CANCELLED:
            self._progress.setValue(0)
            self._lbl_step_title.setText("İPTAL")
            self._lbl_instruction.setText("Kalibrasyon iptal edildi.")

        self._btn_start.setEnabled(not is_active and self._can.is_connected)
        self._btn_next.setEnabled(can_next)
        self._btn_cancel.setEnabled(is_active)

    @Slot(int, int)
    def _on_live_xy(self, x: int, y: int) -> None:
        self._lbl_x.setText(f"X: {x} (0x{x:04X})")
        self._lbl_y.setText(f"Y: {y} (0x{y:04X})")

    @Slot()
    def _on_done(self) -> None:
        pass  # _update_state zaten DONE durumunu gösteriyor

    @Slot(str)
    def _on_error(self, msg: str) -> None:
        self._lbl_step_title.setText("HATA")
        self._lbl_instruction.setText(f"⚠ {msg}")
        self._lbl_instruction.setStyleSheet("color: #FC8181;")

    # ── Yardımcılar ─���────────────────────────────────────────────────────

    def _get_step_info(self, state: CalibState):
        for s, no, title, instr in _STEPS:
            if s == state:
                return no, title, instr
        return None

    def _clear_saved(self) -> None:
        for attr in ("_lbl_xmid", "_lbl_xmin", "_lbl_xmax",
                     "_lbl_ymid", "_lbl_ymin", "_lbl_ymax"):
            getattr(self, attr).setText("—")
        self._lbl_x.setText("X: —")
        self._lbl_y.setText("Y: —")
        self._lbl_send_status.setText("")

    @staticmethod
    def _fmt_val(text: str) -> str:
        """Canlı değer etiketinden sadece sayısal kısmı al."""
        # "X: 1234 (0x04D2)" → "1234"
        parts = text.replace("X:", "").replace("Y:", "").strip().split()
        return parts[0] if parts else "—"

    @staticmethod
    def _col_header(text: str) -> QLabel:
        lbl = QLabel(text)
        lbl.setAlignment(Qt.AlignCenter)
        lbl.setStyleSheet("font-weight: bold; font-size: 11px;")
        return lbl

    @staticmethod
    def _h_rule() -> QFrame:
        f = QFrame()
        f.setFrameShape(QFrame.HLine)
        return f
