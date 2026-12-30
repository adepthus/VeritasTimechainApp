# -*- coding: utf-8 -*-
"""Thin PyQt5 dialogs for Camera QR Scanning and Live Sealed Camera/Sensor Capture.

License: Apache-2.0 (see LICENSE and NOTICE).

Purity guarantees (matching `test_notary_widget.py` AST guards):
  - Zero crypto / hashing / raw `json.load`/`json.loads` imports.
  - All decoding, sealing, and verification delegate to `NotaryController`,
    `veritas_desktop.signing.airgap_qr`, and `veritas_desktop.notary.live_capture`.
"""
from __future__ import annotations

import os
from typing import Any, Dict, Optional

from qt_compat import (
    QCheckBox,
    QComboBox,
    QDialog,
    QFileDialog,
    QGridLayout,
    QHBoxLayout,
    QImage,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPixmap,
    QPushButton,
    QTextEdit,
    QTimer,
    QVBoxLayout,
    Qt,
    QtWidgets,
    create_font,
)

from veritas_desktop.notary.live_capture import ANALOG_HOLE_NOTICE
from veritas_desktop.signing.airgap_qr import CameraQRScanner

from .controller import NotaryController, PqcKeyInfo
from .workers import TaskWorker


class CameraQRScannerDialog(QDialog):
    """Skaner QR Air-Gap (`p{i}of{N}`) oraz pokwitowań/pinów Veritas z kamery lub obrazu."""

    def __init__(self, controller: NotaryController, parent=None) -> None:
        super().__init__(parent)
        self.controller = controller
        self.setWindowTitle("Veritas — Skaner QR (Kamera / Obraz Air-Gap)")
        self.resize(620, 520)

        self._scanner: Optional[CameraQRScanner] = None
        self._timer = QTimer(self)
        self._timer.timeout.connect(self._poll_camera_frame)
        self.scan_result: Optional[Dict[str, Any]] = None

        mono = create_font("Consolas", 9.5)
        layout = QVBoxLayout(self)
        layout.setSpacing(8)

        lbl_info = QLabel(
            "Obsługuje pojedyncze kody QR (receipt, pin sha256:, pubkey, veritas://) oraz "
            "wieloramkowe sekwencje Air-Gap PSBT (p1ofN ... pNofN). Zero połączeń sieciowych.",
            self,
        )
        lbl_info.setWordWrap(True)
        lbl_info.setStyleSheet(
            "color:#b3e5fc; background:#122636; border-left:3px solid #29b6f6; padding:6px 8px; font-size:11px;"
        )
        layout.addWidget(lbl_info)

        ctrl_row = QHBoxLayout()
        ctrl_row.addWidget(QLabel("Indeks kamery:", self))
        self.spin_camera = QtWidgets.QSpinBox(self)
        self.spin_camera.setRange(0, 8)
        ctrl_row.addWidget(self.spin_camera)

        self.btn_start_cam = QPushButton("Uruchom kamerę", self)
        self.btn_start_cam.clicked.connect(self._start_camera)
        self.btn_stop_cam = QPushButton("Zatrzymaj", self)
        self.btn_stop_cam.setEnabled(False)
        self.btn_stop_cam.clicked.connect(self._stop_camera)
        self.btn_from_image = QPushButton("Skanuj z pliku obrazu...", self)
        self.btn_from_image.clicked.connect(self._scan_from_image_file)

        ctrl_row.addWidget(self.btn_start_cam)
        ctrl_row.addWidget(self.btn_stop_cam)
        ctrl_row.addWidget(self.btn_from_image)
        ctrl_row.addStretch(1)
        layout.addLayout(ctrl_row)

        self.lbl_preview = QLabel("Podgląd kamery (nieaktywny)", self)
        self.lbl_preview.setAlignment(Qt.AlignCenter)
        self.lbl_preview.setMinimumHeight(220)
        self.lbl_preview.setStyleSheet(
            "background:#0d131a; color:#90a4ae; border:1px solid #37474f; border-radius:6px;"
        )
        layout.addWidget(self.lbl_preview)

        self.lbl_progress = QLabel("Stan: oczekiwanie na kod QR...", self)
        self.lbl_progress.setFont(mono)
        layout.addWidget(self.lbl_progress)

        self.txt_decoded = QTextEdit(self)
        self.txt_decoded.setReadOnly(True)
        self.txt_decoded.setFont(mono)
        self.txt_decoded.setMaximumHeight(110)
        self.txt_decoded.setPlaceholderText("Zdekodowana zawartość QR...")
        layout.addWidget(self.txt_decoded)

        bottom = QHBoxLayout()
        bottom.addStretch(1)
        self.btn_use = QPushButton("Zastosuj w Verify", self)
        self.btn_use.setEnabled(False)
        self.btn_use.clicked.connect(self.accept)
        btn_close = QPushButton("Anuluj", self)
        btn_close.clicked.connect(self.reject)
        bottom.addWidget(self.btn_use)
        bottom.addWidget(btn_close)
        layout.addLayout(bottom)

    def _start_camera(self) -> None:
        if not self.controller.qr_scanner_available():
            QMessageBox.warning(
                self,
                "Brak dekodera QR",
                "Skaner kamery wymaga opcjonalnych pakietów opencv-python (cv2) oraz numpy.",
            )
            return
        self._stop_camera()
        try:
            scanner = CameraQRScanner(camera_index=self.spin_camera.value())
            scanner.open()
            self._scanner = scanner
        except (RuntimeError, ValueError, OSError) as exc:
            QMessageBox.warning(self, "Błąd kamery", str(exc))
            return
        self.btn_start_cam.setEnabled(False)
        self.btn_stop_cam.setEnabled(True)
        self.lbl_progress.setText("Stan: skanowanie na żywo (pokaż kod QR do kamery)...")
        self._timer.start(80)

    def _stop_camera(self) -> None:
        self._timer.stop()
        if self._scanner is not None:
            self._scanner.close()
            self._scanner = None
        self.btn_start_cam.setEnabled(True)
        self.btn_stop_cam.setEnabled(False)

    def _poll_camera_frame(self) -> None:
        if self._scanner is None:
            return
        try:
            frame, status = self._scanner.step()
        except ValueError as exc:
            self.lbl_progress.setText(f"Odrzucono ramkę QR (fail-closed): {exc}")
            return
        except Exception as exc:
            self._stop_camera()
            self.lbl_progress.setText(f"Błąd odczytu kamery: {exc}")
            return

        if frame is not None and hasattr(frame, "shape") and len(frame.shape) >= 2:
            try:
                rgb = frame[:, :, ::-1].copy()
                h, w = int(rgb.shape[0]), int(rgb.shape[1])
                ch = int(rgb.shape[2]) if len(rgb.shape) == 3 else 1
                fmt = QImage.Format_RGB888 if ch == 3 else QImage.Format_Grayscale8
                qimg = QImage(rgb.data, w, h, w * ch, fmt).copy()
                pix = QPixmap.fromImage(qimg).scaled(
                    self.lbl_preview.width(),
                    self.lbl_preview.height(),
                    Qt.KeepAspectRatio,
                    Qt.SmoothTransformation,
                )
                self.lbl_preview.setPixmap(pix)
            except Exception:
                pass

        if status is not None:
            collected = status.get("collected", 0)
            total = status.get("total", 0)
            if status.get("complete"):
                self._stop_camera()
                self._apply_decoded_result(
                    {
                        "complete": True,
                        "collected": collected,
                        "total": total,
                        "payload": status.get("payload", ""),
                        "classified": status.get("classified"),
                    }
                )
            else:
                missing = status.get("missing") or []
                self.lbl_progress.setText(
                    f"Zebrano ramki Air-Gap: {collected}/{total} (brakuje: {missing[:8]})"
                )

    def _scan_from_image_file(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self,
            "Wybierz obraz z kodem QR",
            "",
            "Obrazy (*.png *.jpg *.jpeg *.bmp *.webp);;Wszystkie (*.*)",
        )
        if not path:
            return
        try:
            res = self.controller.scan_qr_image(path)
        except (OSError, ValueError, RuntimeError) as exc:
            QMessageBox.warning(self, "Błąd dekodowania QR", str(exc))
            return
        if not res.get("complete"):
            self.lbl_progress.setText(
                f"Niekompletna sekwencja p{{i}}of{{N}}: {res.get('collected')}/{res.get('total')}"
            )
            return
        self._apply_decoded_result(res)

    def _apply_decoded_result(self, res: Dict[str, Any]) -> None:
        self.scan_result = res
        classified = res.get("classified") or {}
        kind = classified.get("kind", "unknown")
        self.lbl_progress.setText(
            f"OK — zdekodowano QR ({res.get('collected', 1)}/{res.get('total', 1)}), typ: {kind}"
        )
        self.txt_decoded.setPlainText(str(res.get("payload") or ""))
        self.btn_use.setEnabled(True)

    def closeEvent(self, event) -> None:  # noqa: N802
        self._stop_camera()
        super().closeEvent(event)


class LiveCaptureDialog(QDialog):
    """Przechwytywanie klatek z kamery lub telemetrii sensora w strumień `VERITAS-STREAM-V1`."""

    def __init__(
        self,
        controller: NotaryController,
        *,
        privkey_hex: Optional[str],
        pqc_privkey_hex: Optional[str] = None,
        pqc_key_info: Optional[PqcKeyInfo] = None,
        parent=None,
    ) -> None:
        super().__init__(parent)
        self.controller = controller
        self._privkey_hex = privkey_hex
        self._pqc_privkey_hex = pqc_privkey_hex
        self._pqc_key_info = pqc_key_info
        self._worker: Optional[TaskWorker] = None
        self.capture_result = None

        self.setWindowTitle("Veritas — Przechwytywanie Kamera / Sensor (VERITAS-STREAM-V1)")
        self.resize(650, 440)
        mono = create_font("Consolas", 9.5)

        layout = QVBoxLayout(self)
        layout.setSpacing(8)

        lbl_analog = QLabel(ANALOG_HOLE_NOTICE, self)
        lbl_analog.setWordWrap(True)
        lbl_analog.setStyleSheet(
            "color:#ffe082; background:#302712; border-left:3px solid #f9a825; padding:6px 8px; font-size:11px;"
        )
        layout.addWidget(lbl_analog)

        grid = QGridLayout()
        self.combo_mode = QComboBox(self)
        self.combo_mode.addItem("Kamera — seria klatek (VERITAS-STREAM-V1)", "camera_direct")
        self.combo_mode.addItem("Kamera — RAM Ring-Buffer 0-disk (Dashcam)", "camera_ring")
        self.combo_mode.addItem("Sensor zewnętrzny — plik JSONL", "sensor_jsonl")
        self.combo_mode.addItem("Sensor zewnętrzny — port Serial / COM", "sensor_serial")
        self.combo_mode.currentIndexChanged.connect(self._sync_mode_fields)

        self.edit_stream_id = QLineEdit("live-capture-01", self)
        self.edit_stream_id.setFont(mono)

        self.spin_camera_idx = QtWidgets.QSpinBox(self)
        self.spin_camera_idx.setRange(0, 8)

        self.spin_count = QtWidgets.QSpinBox(self)
        self.spin_count.setRange(1, 200)
        self.spin_count.setValue(5)

        self.spin_ring = QtWidgets.QSpinBox(self)
        self.spin_ring.setRange(1, 200)
        self.spin_ring.setValue(4)

        self.edit_sensor_src = QLineEdit(self)
        self.edit_sensor_src.setPlaceholderText("Ścieżka do *.jsonl lub nazwa portu COM (np. COM3 / /dev/ttyUSB0)...")
        self.btn_pick_sensor = QPushButton("Plik JSONL...", self)
        self.btn_pick_sensor.clicked.connect(self._pick_sensor_file)

        self.edit_anchor_block = QLineEdit(self)
        self.edit_anchor_block.setFont(mono)
        self.edit_anchor_block.setPlaceholderText("Opcjonalnie 64-hex hash bloku BTC/XBT (Time-Sandwich lower bound)")

        self.edit_out_path = QLineEdit(self)
        self.edit_out_path.setPlaceholderText("Ścieżka docelowa *.stream.json...")
        btn_pick_out = QPushButton("Zapisz jako...", self)
        btn_pick_out.clicked.connect(self._pick_out_file)

        self.edit_claim = QLineEdit(self)
        self.edit_claim.setPlaceholderText("Opcjonalny opis / ai_claim dla towarzyszącego bundle...")

        grid.addWidget(QLabel("Tryb źródła:", self), 0, 0)
        grid.addWidget(self.combo_mode, 0, 1, 1, 2)
        grid.addWidget(QLabel("stream_id:", self), 1, 0)
        grid.addWidget(self.edit_stream_id, 1, 1, 1, 2)
        grid.addWidget(QLabel("Indeks kamery:", self), 2, 0)
        grid.addWidget(self.spin_camera_idx, 2, 1, 1, 2)
        grid.addWidget(QLabel("Liczba klatek / próbek:", self), 3, 0)
        grid.addWidget(self.spin_count, 3, 1, 1, 2)
        grid.addWidget(QLabel("Rozmiar RAM ring-buffer:", self), 4, 0)
        grid.addWidget(self.spin_ring, 4, 1, 1, 2)
        grid.addWidget(QLabel("Źródło sensora:", self), 5, 0)
        grid.addWidget(self.edit_sensor_src, 5, 1)
        grid.addWidget(self.btn_pick_sensor, 5, 2)
        grid.addWidget(QLabel("Time-Sandwich block:", self), 6, 0)
        grid.addWidget(self.edit_anchor_block, 6, 1, 1, 2)
        grid.addWidget(QLabel("Plik *.stream.json:", self), 7, 0)
        grid.addWidget(self.edit_out_path, 7, 1)
        grid.addWidget(btn_pick_out, 7, 2)
        grid.addWidget(QLabel("ai_claim:", self), 8, 0)
        grid.addWidget(self.edit_claim, 8, 1, 1, 2)
        layout.addLayout(grid)

        opts = QHBoxLayout()
        self.chk_write_bundle = QCheckBox("Wygeneruj podpisany *.bundle.json", self)
        self.chk_write_bundle.setChecked(True)
        self.chk_use_pqc = QCheckBox("Podpis hybrydowy v2 (PQC)", self)
        self.chk_use_pqc.setChecked(bool(self._pqc_privkey_hex))
        self.chk_use_pqc.setEnabled(bool(self._pqc_privkey_hex))
        opts.addWidget(self.chk_write_bundle)
        opts.addWidget(self.chk_use_pqc)
        opts.addStretch(1)
        layout.addLayout(opts)

        self.lbl_status = QLabel("Gotowy.", self)
        self.lbl_status.setFont(mono)
        layout.addWidget(self.lbl_status)

        btns = QHBoxLayout()
        btns.addStretch(1)
        self.btn_run = QPushButton("Przechwyć i zapieczętuj (EOS)", self)
        self.btn_run.clicked.connect(self._start_capture)
        btn_cancel = QPushButton("Zamknij", self)
        btn_cancel.clicked.connect(self.reject)
        btns.addWidget(self.btn_run)
        btns.addWidget(btn_cancel)
        layout.addLayout(btns)

        self._sync_mode_fields()

    def _sync_mode_fields(self) -> None:
        mode = self.combo_mode.currentData()
        is_cam = mode in ("camera_direct", "camera_ring")
        self.spin_camera_idx.setEnabled(is_cam)
        self.spin_ring.setEnabled(mode == "camera_ring")
        self.edit_sensor_src.setEnabled(not is_cam)
        self.btn_pick_sensor.setEnabled(mode == "sensor_jsonl")

    def _pick_sensor_file(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self, "Wybierz plik telemetrii JSONL", "", "JSONL (*.jsonl *.txt);;Wszystkie (*.*)"
        )
        if path:
            self.edit_sensor_src.setText(path)

    def _pick_out_file(self) -> None:
        path, _ = QFileDialog.getSaveFileName(
            self, "Zapisz VERITAS-STREAM-V1", "", "Stream JSON (*.stream.json *.json)"
        )
        if path:
            self.edit_out_path.setText(path)

    def _start_capture(self) -> None:
        if not self._privkey_hex:
            QMessageBox.warning(
                self,
                "Brak klucza podpisującego",
                "VERITAS-STREAM-V1 wymaga aktywnego klucza BIP-340 (m/8374') w zakładce Keys.",
            )
            return
        out_path = self.edit_out_path.text().strip()
        if not out_path:
            self.lbl_status.setText("Wybierz ścieżkę wyjściową *.stream.json.")
            return
        mode = self.combo_mode.currentData()
        use_pqc = self.chk_use_pqc.isChecked() and bool(self._pqc_privkey_hex)
        common_kwargs: Dict[str, Any] = {
            "stream_id": self.edit_stream_id.text().strip() or "live-capture-01",
            "privkey_hex": self._privkey_hex,
            "pqc_privkey_hex": self._pqc_privkey_hex if use_pqc else None,
            "pqc_pubkey": (
                self._pqc_key_info.pqc_pubkey
                if (use_pqc and self._pqc_key_info is not None)
                else None
            ),
            "pqc_alg": (
                self._pqc_key_info.algorithm
                if (use_pqc and self._pqc_key_info is not None)
                else None
            ),
            "anchor_after_block_hash": self.edit_anchor_block.text().strip() or None,
            "also_write_bundle": self.chk_write_bundle.isChecked(),
            "ai_claim": self.edit_claim.text().strip(),
            "overwrite": os.path.exists(out_path),
        }

        if mode in ("camera_direct", "camera_ring"):
            fn = self.controller.seal_live_camera_capture
            kwargs = {
                "out_stream_path": out_path,
                "camera_index": self.spin_camera_idx.value(),
                "max_frames": self.spin_count.value(),
                "ring_buffer_size": self.spin_ring.value() if mode == "camera_ring" else None,
                **common_kwargs,
            }
        elif mode == "sensor_jsonl":
            src = self.edit_sensor_src.text().strip()
            if not src:
                self.lbl_status.setText("Wybierz plik telemetrii JSONL.")
                return
            fn = self.controller.seal_sensor_telemetry_file
            kwargs = {
                "sensor_jsonl_path": src,
                "out_stream_path": out_path,
                **common_kwargs,
            }
        else:
            port = self.edit_sensor_src.text().strip()
            if not port:
                self.lbl_status.setText("Podaj nazwę portu Serial / COM (np. COM3).")
                return
            fn = self.controller.seal_serial_sensor_capture
            kwargs = {
                "port": port,
                "out_stream_path": out_path,
                "max_samples": self.spin_count.value(),
                **common_kwargs,
            }

        self.btn_run.setEnabled(False)
        self.lbl_status.setText("Przechwytywanie i pieczętowanie strumienia (EOS)...")
        worker = TaskWorker(fn, kwargs=kwargs, pass_cancel_event=True, parent=self)
        self._worker = worker

        def _on_ok(res):
            self.capture_result = res
            self.btn_run.setEnabled(True)
            self.accept()

        def _on_err(err_type: str, msg: str):
            self.btn_run.setEnabled(True)
            self.lbl_status.setText(f"BŁĄD ({err_type}): {msg}")
            QMessageBox.warning(self, "Błąd przechwytywania", msg)

        worker.succeeded.connect(_on_ok)
        worker.failed.connect(_on_err)
        worker.start()

    def closeEvent(self, event) -> None:  # noqa: N802
        if self._worker is not None and self._worker.isRunning():
            self._worker.request_cancel()
            self._worker.wait(1500)
        super().closeEvent(event)
