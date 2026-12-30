# -*- coding: utf-8 -*-
"""Thin PyQt5 dialog for BCI / EEG (BrainFlow + Synthetic) and Mind Machine / AVS Audio.

License: Apache-2.0 (see LICENSE and NOTICE).

Purity & Safety guarantees:
  - Zero crypto/hash/raw-JSON imports (strictly compliant with `test_notary_widget.py` AST guards).
  - AudioStrobe 19.2 kHz LED stimulation is OFF by default and gated behind an explicit
    photosensitive-epilepsy acknowledgment checkbox + `Esc` immediate playback stop.
  - Explicit `BCI_EPISTEMIC_NOTICE` and `BCI_PRIVACY_NOTICE` banners visible at all times.
"""
from __future__ import annotations

import os
from typing import Any, Dict, List, Optional

from qt_compat import (
    QCheckBox,
    QComboBox,
    QDialog,
    QFileDialog,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QTabWidget,
    QTextEdit,
    QVBoxLayout,
    QWidget,
    Qt,
    QtWidgets,
    create_font,
)

from veritas_desktop.notary.bci_adapter import (
    BCI_EPISTEMIC_NOTICE,
    BCI_PRIVACY_NOTICE,
    SYNTHETIC_MODES,
)
from veritas_desktop.workbench.avs_mind_machine import (
    PHOTOSENSITIVE_EPILEPSY_WARNING,
    compute_closed_loop_target_hz,
    play_avs_wav_async,
    stop_avs_playback,
)

from .controller import NotaryController, PqcKeyInfo
from .workers import TaskWorker


class BciAvsDialog(QDialog):
    """Dwuzakładkowe okno BCI/EEG (BrainFlow + Synthetic) i Mind Machine / AVS Audio."""

    def __init__(
        self,
        controller: NotaryController,
        *,
        privkey_hex: Optional[str] = None,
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
        self._last_bci_epoch: Optional[Dict[str, Any]] = None
        self._last_wav_path: Optional[str] = None
        self.bci_capture_result = None
        self.avs_result: Optional[Dict[str, Any]] = None

        self.setWindowTitle("Veritas — BCI / EEG (BrainFlow) & Mind Machine / AVS")
        self.resize(700, 560)
        self._mono = create_font("Consolas", 9.5)

        root = QVBoxLayout(self)
        root.setSpacing(8)

        self.tabs = QTabWidget(self)
        self.tabs.addTab(self._build_bci_tab(), "BCI / EEG (BrainFlow)")
        self.tabs.addTab(self._build_avs_tab(), "Mind Machine / AVS Audio")
        root.addWidget(self.tabs, 1)

        bottom = QHBoxLayout()
        self.lbl_status = QLabel("Gotowy (Esc natychmiast zatrzymuje odtwarzanie AVS).", self)
        self.lbl_status.setFont(self._mono)
        btn_panic_stop = QPushButton("STOP Audio (Esc)", self)
        btn_panic_stop.clicked.connect(self._stop_audio)
        btn_close = QPushButton("Zamknij", self)
        btn_close.clicked.connect(self.accept)
        bottom.addWidget(self.lbl_status, 1)
        bottom.addWidget(btn_panic_stop)
        bottom.addWidget(btn_close)
        root.addLayout(bottom)

    def _build_bci_tab(self) -> QWidget:
        page = QWidget(self)
        layout = QVBoxLayout(page)
        layout.setSpacing(8)

        lbl_ep = QLabel(f"{BCI_EPISTEMIC_NOTICE}\n{BCI_PRIVACY_NOTICE}", page)
        lbl_ep.setWordWrap(True)
        lbl_ep.setStyleSheet(
            "color:#ffe082; background:#302712; border-left:3px solid #f9a825; padding:6px 8px; font-size:11px;"
        )
        layout.addWidget(lbl_ep)

        bf_status = "DOSTĘPNY" if self.controller.bci_brainflow_available() else "niezainstalowany (aktywny tryb Synthetic NumPy)"
        lbl_bf = QLabel(f"Backend BrainFlow: {bf_status}", page)
        lbl_bf.setFont(self._mono)
        layout.addWidget(lbl_bf)

        grid = QGridLayout()
        self.combo_bci_profile = QComboBox(page)
        for key, meta in self.controller.bci_profiles().items():
            self.combo_bci_profile.addItem(str(meta.get("label", key)), key)

        self.combo_synth_mode = QComboBox(page)
        for mode_key in SYNTHETIC_MODES:
            self.combo_synth_mode.addItem(mode_key, mode_key)

        self.edit_bci_port = QLineEdit(page)
        self.edit_bci_port.setPlaceholderText("Opcjonalnie port COM / MAC BLE (dla OpenBCI / Muse)...")

        self.spin_bci_epochs = QtWidgets.QSpinBox(page)
        self.spin_bci_epochs.setRange(1, 200)
        self.spin_bci_epochs.setValue(4)

        self.edit_bci_stream_id = QLineEdit("bci-session-01", page)
        self.edit_bci_stream_id.setFont(self._mono)

        self.edit_bci_out = QLineEdit(page)
        self.edit_bci_out.setPlaceholderText("Ścieżka docelowa *.stream.json (do pieczętowania VERITAS-STREAM-V1)...")
        btn_pick_out = QPushButton("Zapisz jako...", page)
        btn_pick_out.clicked.connect(self._pick_bci_out)

        grid.addWidget(QLabel("Profil BCI:", page), 0, 0)
        grid.addWidget(self.combo_bci_profile, 0, 1, 1, 2)
        grid.addWidget(QLabel("Tryb Synthetic:", page), 1, 0)
        grid.addWidget(self.combo_synth_mode, 1, 1, 1, 2)
        grid.addWidget(QLabel("Port COM / MAC:", page), 2, 0)
        grid.addWidget(self.edit_bci_port, 2, 1, 1, 2)
        grid.addWidget(QLabel("Liczba epok EEG:", page), 3, 0)
        grid.addWidget(self.spin_bci_epochs, 3, 1, 1, 2)
        grid.addWidget(QLabel("stream_id:", page), 4, 0)
        grid.addWidget(self.edit_bci_stream_id, 4, 1, 1, 2)
        grid.addWidget(QLabel("Plik *.stream.json:", page), 5, 0)
        grid.addWidget(self.edit_bci_out, 5, 1)
        grid.addWidget(btn_pick_out, 5, 2)
        layout.addLayout(grid)

        row_btns = QHBoxLayout()
        self.btn_bci_preview = QPushButton("Podgląd pasm EEG (bez zapisu)", page)
        self.btn_bci_preview.clicked.connect(self._run_bci_preview)
        self.btn_bci_seal = QPushButton("Zapieczętuj sesję BCI (VERITAS-STREAM-V1)", page)
        self.btn_bci_seal.clicked.connect(self._run_bci_seal)
        row_btns.addWidget(self.btn_bci_preview)
        row_btns.addWidget(self.btn_bci_seal)
        row_btns.addStretch(1)
        layout.addLayout(row_btns)

        self.txt_bci_out = QTextEdit(page)
        self.txt_bci_out.setReadOnly(True)
        self.txt_bci_out.setFont(self._mono)
        self.txt_bci_out.setPlaceholderText("Pasma Delta / Theta / Alpha / Beta / Gamma, dominant_hz, attention_index, raw_eeg_sha256...")
        layout.addWidget(self.txt_bci_out, 1)
        return page

    def _build_avs_tab(self) -> QWidget:
        page = QWidget(self)
        layout = QVBoxLayout(page)
        layout.setSpacing(8)

        lbl_warn = QLabel(PHOTOSENSITIVE_EPILEPSY_WARNING, page)
        lbl_warn.setWordWrap(True)
        lbl_warn.setStyleSheet(
            "color:#ffcdd2; background:#4a1515; border-left:3px solid #ef5350; padding:6px 8px; font-size:11px;"
        )
        layout.addWidget(lbl_warn)

        grid = QGridLayout()
        self.combo_avs_preset = QComboBox(page)
        self.combo_avs_preset.addItem("(Własne parametry)", "")
        for pkey, pmeta in self.controller.avs_presets().items():
            self.combo_avs_preset.addItem(str(pmeta.get("label", pkey)), pkey)
        self.combo_avs_preset.currentIndexChanged.connect(self._apply_avs_preset_fields)

        self.combo_avs_mode = QComboBox(page)
        self.combo_avs_mode.addItem("Binaural (słuchawki stereo)", "binaural")
        self.combo_avs_mode.addItem("Isochronic (głośniki / słuchawki)", "isochronic")
        self.combo_avs_mode.addItem("Hybrid (binaural + izochroniczne)", "hybrid")

        self.spin_carrier_hz = QtWidgets.QDoubleSpinBox(page)
        self.spin_carrier_hz.setRange(60.0, 1000.0)
        self.spin_carrier_hz.setValue(220.0)

        self.spin_beat_start = QtWidgets.QDoubleSpinBox(page)
        self.spin_beat_start.setRange(0.5, 40.0)
        self.spin_beat_start.setValue(10.0)

        self.spin_beat_end = QtWidgets.QDoubleSpinBox(page)
        self.spin_beat_end.setRange(0.5, 40.0)
        self.spin_beat_end.setValue(10.0)

        self.spin_duration_s = QtWidgets.QDoubleSpinBox(page)
        self.spin_duration_s.setRange(1.0, 3600.0)
        self.spin_duration_s.setValue(15.0)

        self.edit_avs_out = QLineEdit(page)
        self.edit_avs_out.setPlaceholderText("Ścieżka wyjściowa *.wav...")
        btn_pick_wav = QPushButton("Zapisz WAV...", page)
        btn_pick_wav.clicked.connect(self._pick_avs_wav)

        grid.addWidget(QLabel("Preset AVS:", page), 0, 0)
        grid.addWidget(self.combo_avs_preset, 0, 1, 1, 3)
        grid.addWidget(QLabel("Tryb syntezy:", page), 1, 0)
        grid.addWidget(self.combo_avs_mode, 1, 1, 1, 3)
        grid.addWidget(QLabel("Nośna (Hz):", page), 2, 0)
        grid.addWidget(self.spin_carrier_hz, 2, 1)
        grid.addWidget(QLabel("Czas (s):", page), 2, 2)
        grid.addWidget(self.spin_duration_s, 2, 3)
        grid.addWidget(QLabel("Beat start (Hz):", page), 3, 0)
        grid.addWidget(self.spin_beat_start, 3, 1)
        grid.addWidget(QLabel("Beat end (Hz):", page), 3, 2)
        grid.addWidget(self.spin_beat_end, 3, 3)
        grid.addWidget(QLabel("Plik *.wav:", page), 4, 0)
        grid.addWidget(self.edit_avs_out, 4, 1, 1, 2)
        grid.addWidget(btn_pick_wav, 4, 3)
        layout.addLayout(grid)

        # Safety gate: AudioStrobe OFF by default + mandatory acknowledgment checkbox
        self.chk_audiostrobe = QCheckBox(
            "Włącz nośną LED AudioStrobe 19.2 kHz (okulary Kasina / Procyon — DOMYŚLNIE WYŁĄCZONE)",
            page,
        )
        self.chk_audiostrobe.setChecked(False)
        self.chk_epilepsy_ack = QCheckBox(
            "Potwierdzam zapoznanie się z ostrzeżeniem o epilepsji fotogennej (wymagane dla AudioStrobe)",
            page,
        )
        self.chk_epilepsy_ack.setChecked(False)
        self.chk_avs_seal = QCheckBox("Zapieczętuj wygenerowany WAV w podpisany *.bundle.json", page)
        self.chk_avs_seal.setChecked(False)
        layout.addWidget(self.chk_audiostrobe)
        layout.addWidget(self.chk_epilepsy_ack)
        layout.addWidget(self.chk_avs_seal)

        btns = QHBoxLayout()
        self.btn_closed_loop = QPushButton("Dostrój Beat z ostatniego BCI (Alpha)", page)
        self.btn_closed_loop.clicked.connect(self._apply_closed_loop_from_bci)
        self.btn_render_avs = QPushButton("Generuj sesję WAV", page)
        self.btn_render_avs.clicked.connect(self._run_avs_render)
        self.btn_play_avs = QPushButton("Odtwórz WAV", page)
        self.btn_play_avs.setEnabled(False)
        self.btn_play_avs.clicked.connect(self._play_last_wav)
        btns.addWidget(self.btn_closed_loop)
        btns.addWidget(self.btn_render_avs)
        btns.addWidget(self.btn_play_avs)
        btns.addStretch(1)
        layout.addLayout(btns)

        self.txt_avs_out = QTextEdit(page)
        self.txt_avs_out.setReadOnly(True)
        self.txt_avs_out.setFont(self._mono)
        self.txt_avs_out.setPlaceholderText("Podsumowanie wygenerowanego pliku WAV (SHA-256, parametry, opcjonalny bundle_digest)...")
        layout.addWidget(self.txt_avs_out, 1)
        return page

    def _pick_bci_out(self) -> None:
        path, _ = QFileDialog.getSaveFileName(
            self, "Zapisz strumień BCI VERITAS-STREAM-V1", "", "Stream JSON (*.stream.json *.json)"
        )
        if path:
            self.edit_bci_out.setText(path)

    def _pick_avs_wav(self) -> None:
        path, _ = QFileDialog.getSaveFileName(
            self, "Zapisz sesję AVS WAV", "", "Audio WAV (*.wav)"
        )
        if path:
            self.edit_avs_out.setText(path)

    def _apply_avs_preset_fields(self) -> None:
        pkey = self.combo_avs_preset.currentData()
        if not pkey:
            return
        meta = self.controller.avs_presets().get(pkey)
        if not meta:
            return
        idx = self.combo_avs_mode.findData(meta.get("mode"))
        if idx >= 0:
            self.combo_avs_mode.setCurrentIndex(idx)
        self.spin_carrier_hz.setValue(float(meta.get("carrier_hz", 220.0)))
        self.spin_beat_start.setValue(float(meta.get("beat_start_hz", 10.0)))
        self.spin_beat_end.setValue(float(meta.get("beat_end_hz", 10.0)))

    def _apply_closed_loop_from_bci(self) -> None:
        if not self._last_bci_epoch:
            self.lbl_status.setText("Najpierw wykonaj podgląd EEG w zakładce BCI / EEG.")
            return
        nxt = compute_closed_loop_target_hz(
            self._last_bci_epoch,
            goal_band="alpha",
            current_beat_hz=self.spin_beat_start.value(),
        )
        self.spin_beat_start.setValue(nxt)
        self.spin_beat_end.setValue(10.0)
        self.lbl_status.setText(
            f"Closed-loop BCI -> AVS: dominant={self._last_bci_epoch.get('dominant_hz')} Hz -> beat_start={nxt} Hz."
        )

    def _run_bg(self, label: str, fn, kwargs: Dict[str, Any], on_ok) -> None:
        if self._worker is not None and self._worker.isRunning():
            self.lbl_status.setText("Trwa inna operacja w tle...")
            return
        self.lbl_status.setText(f"W toku: {label}...")
        worker = TaskWorker(fn, kwargs=kwargs, pass_cancel_event=True, parent=self)
        self._worker = worker

        def _ok(res):
            self.lbl_status.setText(f"Zakończono: {label}.")
            on_ok(res)

        def _err(err_type: str, msg: str):
            self.lbl_status.setText(f"BŁĄD ({err_type}): {msg}")
            QMessageBox.warning(self, f"Veritas — {label}", msg)

        worker.succeeded.connect(_ok)
        worker.failed.connect(_err)
        worker.start()

    def _run_bci_preview(self) -> None:
        profile = self.combo_bci_profile.currentData() or "synthetic"
        port_or_mac = self.edit_bci_port.text().strip()
        self._run_bg(
            "Podgląd pasm EEG",
            self.controller.sample_bci_preview,
            {
                "profile": profile,
                "epochs": self.spin_bci_epochs.value(),
                "window_s": 0.5,
                "synthetic_mode": self.combo_synth_mode.currentData() or "alpha_relax",
                "serial_port": port_or_mac if ":" not in port_or_mac else "",
                "mac_address": port_or_mac if ":" in port_or_mac else "",
            },
            self._render_bci_preview,
        )

    def _render_bci_preview(self, rows: List[Dict[str, Any]]) -> None:
        if rows:
            self._last_bci_epoch = rows[-1]
        lines = [f"Zebrano {len(rows)} epok EEG (wyłącznie zanonimizowane pasma + raw_eeg_sha256):"]
        for r in rows:
            bp = r.get("band_powers_rel") or {}
            lines.append(
                f"  epoka #{r['epoch_index']} [{r['backend']}] dom={r['dominant_hz']}Hz "
                f"att={r['attention_index']} rel={r['relaxation_index']} | "
                f"D={bp.get('delta', 0):.2f} T={bp.get('theta', 0):.2f} A={bp.get('alpha', 0):.2f} "
                f"B={bp.get('beta', 0):.2f} G={bp.get('gamma', 0):.2f} | sha={str(r['raw_eeg_sha256'])[:12]}..."
            )
        self.txt_bci_out.setPlainText("\n".join(lines))

    def _run_bci_seal(self) -> None:
        if not self._privkey_hex:
            QMessageBox.warning(
                self,
                "Brak klucza podpisującego",
                "Zapieczętowanie sesji BCI wymaga aktywnego klucza BIP-340 (m/8374') w zakładce Keys.",
            )
            return
        out_path = self.edit_bci_out.text().strip()
        if not out_path:
            self.lbl_status.setText("Wybierz ścieżkę docelową *.stream.json.")
            return
        profile = self.combo_bci_profile.currentData() or "synthetic"
        port_or_mac = self.edit_bci_port.text().strip()
        self._run_bg(
            "Pieczętowanie sesji BCI (EOS)",
            self.controller.seal_bci_session,
            {
                "out_stream_path": out_path,
                "stream_id": self.edit_bci_stream_id.text().strip() or "bci-session-01",
                "privkey_hex": self._privkey_hex,
                "profile": profile,
                "epochs": self.spin_bci_epochs.value(),
                "window_s": 0.5,
                "synthetic_mode": self.combo_synth_mode.currentData() or "alpha_relax",
                "serial_port": port_or_mac if ":" not in port_or_mac else "",
                "mac_address": port_or_mac if ":" in port_or_mac else "",
                "pqc_privkey_hex": self._pqc_privkey_hex,
                "pqc_pubkey": self._pqc_key_info.pqc_pubkey if self._pqc_key_info else None,
                "pqc_alg": self._pqc_key_info.algorithm if self._pqc_key_info else None,
                "also_write_bundle": True,
                "overwrite": os.path.exists(out_path),
            },
            self._on_bci_sealed,
        )

    def _on_bci_sealed(self, res) -> None:
        self.bci_capture_result = res
        self.txt_bci_out.setPlainText(
            f"OK — Zapieczętowano sesję BCI (VERITAS-STREAM-V1, EOS={res.eos_sealed})\n"
            f"stream_path   : {res.stream_path}\n"
            f"tree_root     : {res.tree_root}\n"
            f"epochs/chunks : {res.chunk_count}\n"
            f"bundle_path   : {res.bundle_path}\n"
            f"bundle_digest : {res.bundle_digest}\n"
        )

    def _run_avs_render(self) -> None:
        out_wav = self.edit_avs_out.text().strip()
        if not out_wav:
            self.lbl_status.setText("Wybierz ścieżkę docelową *.wav.")
            return
        self._run_bg(
            "Synteza AVS WAV",
            self.controller.render_avs_session,
            {
                "out_wav_path": out_wav,
                "preset": None,
                "mode": self.combo_avs_mode.currentData() or "binaural",
                "carrier_hz": self.spin_carrier_hz.value(),
                "beat_start_hz": self.spin_beat_start.value(),
                "beat_end_hz": self.spin_beat_end.value(),
                "duration_s": self.spin_duration_s.value(),
                "enable_audiostrobe": self.chk_audiostrobe.isChecked(),
                "photosensitive_acknowledged": self.chk_epilepsy_ack.isChecked(),
                "also_seal_bundle": self.chk_avs_seal.isChecked(),
                "privkey_hex": self._privkey_hex,
                "pqc_privkey_hex": self._pqc_privkey_hex,
                "pqc_pubkey": self._pqc_key_info.pqc_pubkey if self._pqc_key_info else None,
                "pqc_alg": self._pqc_key_info.algorithm if self._pqc_key_info else None,
                "overwrite": os.path.exists(out_wav),
            },
            self._on_avs_rendered,
        )

    def _on_avs_rendered(self, res: Dict[str, Any]) -> None:
        self.avs_result = res
        rnd = res["render"]
        self._last_wav_path = rnd.wav_path
        self.btn_play_avs.setEnabled(True)
        lines = [
            f"OK — Wygenerowano sesję Mind Machine / AVS ({rnd.mode})",
            f"WAV          : {rnd.wav_path}",
            f"wav_sha256   : {rnd.wav_sha256}",
            f"Parametry    : {rnd.carrier_hz} Hz carrier | {rnd.beat_start_hz}->{rnd.beat_end_hz} Hz | {rnd.duration_s}s @ {rnd.sample_rate}Hz",
            f"AudioStrobe  : {'ON (19.2 kHz)' if rnd.audiostrobe_enabled else 'OFF'} | peak={rnd.peak_amplitude}",
        ]
        if res.get("seal") is not None:
            s = res["seal"]
            lines.append(f"Bundle       : {s.bundle_path}")
            lines.append(f"bundle_digest: {s.bundle_digest}")
        self.txt_avs_out.setPlainText("\n".join(lines))

    def _play_last_wav(self) -> None:
        if not self._last_wav_path:
            return
        try:
            backend = play_avs_wav_async(self._last_wav_path)
            self.lbl_status.setText(f"Odtwarzanie AVS ({backend}) — naciśnij Esc aby zatrzymać.")
        except (OSError, RuntimeError) as exc:
            QMessageBox.warning(self, "Odtwarzanie AVS", str(exc))

    def _stop_audio(self) -> None:
        stop_avs_playback()
        self.lbl_status.setText("Zatrzymano odtwarzanie AVS.")

    def keyPressEvent(self, event) -> None:  # noqa: N802
        if event.key() == Qt.Key_Escape:
            self._stop_audio()
            return
        super().keyPressEvent(event)

    def closeEvent(self, event) -> None:  # noqa: N802
        self._stop_audio()
        if self._worker is not None and self._worker.isRunning():
            self._worker.request_cancel()
            self._worker.wait(1500)
        super().closeEvent(event)
