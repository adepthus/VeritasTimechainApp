# -*- coding: utf-8 -*-
"""Veritas Notary Widget — compact Dropzone + 5-tab fail-closed GUI over `veritas-lite>=1.2.2`.

License: Apache-2.0 (see LICENSE and NOTICE).

UI Principles:
  - Thin presentation layer only: every hash, signature, JSON load, Merkle batch,
    CHECK-V1 audit, and chain verification runs inside `NotaryController` on a
    background `TaskWorker` (`QThread`), never blocking the UI event loop.
  - Epistemically honest wording: integrity & provenance only — never semantic
    truth or regulatory certification.
  - Strict two-axis `EpistemicMassCard` (no scalar truth/trust bars).
"""
from __future__ import annotations

import os
import sys
from pathlib import Path
from typing import Callable, List, Optional

from qt_compat import (
    QApplication,
    QCheckBox,
    QComboBox,
    QFileDialog,
    QGridLayout,
    QGroupBox,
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
    pyqtSignal,
)

from .controller import (
    BatchResult,
    ChainAuditResult,
    KEY_DOMAIN_NOTE,
    KeyInfo,
    NotaryController,
    PqcKeyInfo,
    RFC3161_DISCLAIMER,
    Rfc3161Result,
    SealResult,
    VerifyResult,
)
from .epistemic_card import EpistemicMassCard
from .workers import TaskWorker

_APP_STYLESHEET = """
QWidget#NotaryWidget {
    background-color: #0e131b;
    color: #e6edf3;
    font-family: "Segoe UI", sans-serif;
    font-size: 12px;
}
QWidget#NotaryWidget QLabel,
QWidget#NotaryWidget QCheckBox,
QWidget#NotaryWidget QRadioButton {
    color: #e6edf3;
    background: transparent;
}
QGroupBox {
    border: 1px solid #263245;
    border-radius: 6px;
    margin-top: 10px;
    padding: 8px;
    font-weight: bold;
    color: #b0c4de;
}
QGroupBox::title {
    subcontrol-origin: margin;
    left: 10px;
    padding: 0 4px;
}
QLineEdit, QTextEdit, QComboBox, QSpinBox, QListWidget, QTableWidget {
    background-color: #161d28;
    color: #e6edf3;
    border: 1px solid #2d3b52;
    border-radius: 4px;
    padding: 4px 6px;
}
QPushButton {
    background-color: #1e2a3b;
    color: #e6edf3;
    border: 1px solid #354a68;
    border-radius: 4px;
    padding: 5px 12px;
}
QPushButton:hover { background-color: #273850; }
QPushButton:disabled { color: #6b7a90; background-color: #151b24; }
QPushButton#PrimaryBtn {
    background-color: #1b5e20;
    border: 1px solid #2e7d32;
    font-weight: bold;
}
QPushButton#PrimaryBtn:hover { background-color: #25732b; }
QPushButton#DangerBtn {
    background-color: #6d1b1b;
    border: 1px solid #b71c1c;
}
QTabWidget::pane {
    border: 1px solid #263245;
    border-radius: 4px;
    background-color: #101620;
}
QTabBar::tab {
    background: #161e2b;
    color: #9fb2c9;
    padding: 6px 14px;
    border: 1px solid #263245;
    border-bottom: none;
    border-top-left-radius: 4px;
    border-top-right-radius: 4px;
    margin-right: 2px;
}
QTabBar::tab:selected {
    background: #1f2b3d;
    color: #ffffff;
    font-weight: bold;
}
"""


class DropZoneFrame(QtWidgets.QFrame):
    """Drag-and-drop receiver for files and directories."""

    paths_dropped = pyqtSignal(list)

    def __init__(self, prompt: str, *, accept_dirs: bool = True, parent=None) -> None:
        super().__init__(parent)
        self._accept_dirs = accept_dirs
        self.setAcceptDrops(True)
        self.setObjectName("DropZoneFrame")
        self.setStyleSheet(
            "QFrame#DropZoneFrame { "
            "background:#141c28; border:2px dashed #3a5070; border-radius:8px; "
            "}"
        )
        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 14, 14, 14)
        self.lbl_prompt = QLabel(prompt, self)
        self.lbl_prompt.setAlignment(Qt.AlignCenter)
        self.lbl_prompt.setWordWrap(True)
        self.lbl_prompt.setStyleSheet("color:#b8c7db; font-size:12px;")
        layout.addWidget(self.lbl_prompt)

    def dragEnterEvent(self, event) -> None:  # noqa: N802
        if event.mimeData() and event.mimeData().hasUrls():
            event.acceptProposedAction()
        else:
            event.ignore()

    def dropEvent(self, event) -> None:  # noqa: N802
        if not event.mimeData() or not event.mimeData().hasUrls():
            event.ignore()
            return
        paths: List[str] = []
        for url in event.mimeData().urls():
            local = url.toLocalFile()
            if not local:
                continue
            p = Path(local)
            if p.is_file() or (self._accept_dirs and p.is_dir()):
                paths.append(str(p))
        if paths:
            self.paths_dropped.emit(paths)
            event.acceptProposedAction()
        else:
            event.ignore()


class NotaryWidget(QWidget):
    """Compact Notary Dropzone + expanded 5-tab Veritas Notary workbench."""

    TAB_SEAL = 0
    TAB_VERIFY = 1
    TAB_BATCH = 2
    TAB_CHAINS = 3
    TAB_KEYS = 4

    def __init__(
        self,
        *,
        controller: Optional[NotaryController] = None,
        compact: bool = False,
        parent=None,
    ) -> None:
        super().__init__(parent)
        self.setObjectName("NotaryWidget")
        self.controller = controller or NotaryController()
        self._active_key_info: Optional[KeyInfo] = None
        self._active_privkey_hex: Optional[str] = None
        self._active_pqc_key_info: Optional[PqcKeyInfo] = None
        self._active_pqc_privkey_hex: Optional[str] = None
        self._active_worker: Optional[TaskWorker] = None
        self._compact_mode: bool = False
        self._mono = create_font("Consolas", 9.0)

        self.setWindowTitle(f"Veritas Notary — veritas-lite v{self.controller.engine_version}")
        self.setStyleSheet(_APP_STYLESHEET)

        self._build_ui()
        self.set_compact_mode(compact)

    # ── UI Construction ───────────────────────────────────────────────────────
    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(10, 10, 10, 10)
        root.setSpacing(8)

        # Header bar
        header = QHBoxLayout()
        title_box = QVBoxLayout()
        lbl_title = QLabel(f"Veritas Notary  (veritas-lite v{self.controller.engine_version})", self)
        lbl_title.setFont(create_font("Segoe UI", 12.0, bold=True))
        lbl_sub = QLabel(
            "Dowód integralności i pochodzenia (fail-closed) — nie stanowi oceny prawdy semantycznej ani certyfikatu zgodności.",
            self,
        )
        lbl_sub.setStyleSheet("color:#8ea3bd; font-size:11px;")
        title_box.addWidget(lbl_title)
        title_box.addWidget(lbl_sub)
        header.addLayout(title_box, 1)

        self.lbl_active_key_badge = QLabel("Klucz podpisujący: brak (tryb niepodpisany)", self)
        self.lbl_active_key_badge.setFont(self._mono)
        self.lbl_active_key_badge.setStyleSheet(
            "padding:4px 8px; border-radius:4px; background:#2b2314; color:#ffd180; border:1px solid #8d6e63;"
        )
        header.addWidget(self.lbl_active_key_badge)

        self.btn_toggle_compact = QPushButton("Tryb kompaktowy", self)
        self.btn_toggle_compact.clicked.connect(lambda: self.set_compact_mode(not self._compact_mode))
        header.addWidget(self.btn_toggle_compact)
        root.addLayout(header)

        # Compact "Notary Dropzone" panel
        self.compact_panel = QtWidgets.QFrame(self)
        self.compact_panel.setObjectName("CompactPanel")
        compact_layout = QVBoxLayout(self.compact_panel)
        compact_layout.setContentsMargins(0, 4, 0, 4)
        self.compact_dropzone = DropZoneFrame(
            "Notary Dropzone\n\n"
            "Upuść tutaj:\n"
            "• plik lub katalog → przejście do zakładki Seal\n"
            "• *.bundle.json → przejście do fail-closed Verify\n"
            "• *.jsonl → przejście do audytu Chains",
            accept_dirs=True,
            parent=self.compact_panel,
        )
        self.compact_dropzone.setMinimumHeight(140)
        self.compact_dropzone.paths_dropped.connect(self._handle_compact_drop)
        compact_layout.addWidget(self.compact_dropzone)

        quick_row = QHBoxLayout()
        btn_q_seal = QPushButton("Otwórz Seal", self.compact_panel)
        btn_q_seal.clicked.connect(lambda: self._open_tab(self.TAB_SEAL))
        btn_q_verify = QPushButton("Otwórz Verify", self.compact_panel)
        btn_q_verify.clicked.connect(lambda: self._open_tab(self.TAB_VERIFY))
        btn_q_batch = QPushButton("Batch & Anchor", self.compact_panel)
        btn_q_batch.clicked.connect(lambda: self._open_tab(self.TAB_BATCH))
        btn_q_chains = QPushButton("Chains", self.compact_panel)
        btn_q_chains.clicked.connect(lambda: self._open_tab(self.TAB_CHAINS))
        btn_q_keys = QPushButton("Keys", self.compact_panel)
        btn_q_keys.clicked.connect(lambda: self._open_tab(self.TAB_KEYS))
        for btn in (btn_q_seal, btn_q_verify, btn_q_batch, btn_q_chains, btn_q_keys):
            quick_row.addWidget(btn)
        compact_layout.addLayout(quick_row)
        root.addWidget(self.compact_panel)

        # Full 5-tab interface
        self.tabs = QTabWidget(self)
        self.tabs.addTab(self._build_seal_tab(), "Seal")
        self.tabs.addTab(self._build_verify_tab(), "Verify")
        self.tabs.addTab(self._build_batch_tab(), "Batch & Anchor")
        self.tabs.addTab(self._build_chains_tab(), "Chains")
        self.tabs.addTab(self._build_keys_tab(), "Keys")
        root.addWidget(self.tabs, 1)

        # Status & cancellation bar
        status_bar = QHBoxLayout()
        self.lbl_status = QLabel("Gotowy.", self)
        self.lbl_status.setStyleSheet("color:#a7bbd2;")
        self.btn_cancel_task = QPushButton("Anuluj operację", self)
        self.btn_cancel_task.setObjectName("DangerBtn")
        self.btn_cancel_task.setVisible(False)
        self.btn_cancel_task.clicked.connect(self._cancel_active_task)
        status_bar.addWidget(self.lbl_status, 1)
        status_bar.addWidget(self.btn_cancel_task)
        root.addLayout(status_bar)

    def _build_seal_tab(self) -> QWidget:
        page = QWidget(self)
        layout = QVBoxLayout(page)
        layout.setSpacing(8)

        self.seal_dropzone = DropZoneFrame(
            "Upuść pojedynczy plik lub cały katalog (zostanie zamrożony jako veritas_manifest_v1)",
            accept_dirs=True,
            parent=page,
        )
        self.seal_dropzone.setMaximumHeight(68)
        self.seal_dropzone.paths_dropped.connect(self._on_seal_drop)
        layout.addWidget(self.seal_dropzone)

        form = QGridLayout()
        self.edit_seal_target = QLineEdit(page)
        self.edit_seal_target.setPlaceholderText("Ścieżka do pliku lub katalogu...")
        btn_pick_file = QPushButton("Plik...", page)
        btn_pick_file.clicked.connect(self._pick_seal_file)
        btn_pick_dir = QPushButton("Katalog...", page)
        btn_pick_dir.clicked.connect(self._pick_seal_dir)

        self.edit_seal_out_dir = QLineEdit(page)
        self.edit_seal_out_dir.setPlaceholderText("Katalog wyjściowy (domyślnie katalog źródłowy)...")
        btn_pick_out = QPushButton("Wybierz...", page)
        btn_pick_out.clicked.connect(self._pick_seal_out_dir)

        self.edit_seal_claim = QLineEdit(page)
        self.edit_seal_claim.setPlaceholderText("ai_claim — opcjonalna deklaracja autora (objęta podpisem veritas/bundle-sig/v1)")

        form.addWidget(QLabel("Cel (plik/katalog):", page), 0, 0)
        form.addWidget(self.edit_seal_target, 0, 1)
        form.addWidget(btn_pick_file, 0, 2)
        form.addWidget(btn_pick_dir, 0, 3)
        form.addWidget(QLabel("Katalog wyjściowy:", page), 1, 0)
        form.addWidget(self.edit_seal_out_dir, 1, 1, 1, 2)
        form.addWidget(btn_pick_out, 1, 3)
        form.addWidget(QLabel("ai_claim:", page), 2, 0)
        form.addWidget(self.edit_seal_claim, 2, 1, 1, 3)
        layout.addLayout(form)

        opts_row = QHBoxLayout()
        self.chk_seal_receipt = QCheckBox("Eksportuj jednostronicowy Human Receipt (.md)", page)
        self.chk_seal_receipt.setChecked(True)
        self.chk_seal_hybrid_pqc = QCheckBox("Podpis hybrydowy v2 (BIP-340 + PQC)", page)
        self.chk_seal_hybrid_pqc.setChecked(False)
        self.btn_seal_live_capture = QPushButton("Kamera / Sensor (Stream v1)...", page)
        self.btn_seal_live_capture.clicked.connect(self._open_live_capture_dialog)
        self.btn_seal_bci_avs = QPushButton("BCI / Mind Machine...", page)
        self.btn_seal_bci_avs.clicked.connect(self._open_bci_avs_dialog)
        self.btn_seal_capability = QPushButton("Podpis Wykonalny...", page)
        self.btn_seal_capability.clicked.connect(self._open_capability_dialog)
        self.btn_seal_domain_pack = QPushButton("Model Domenowy...", page)
        self.btn_seal_domain_pack.clicked.connect(self._open_domain_pack_dialog)
        self.btn_run_seal = QPushButton("Zapieczętuj (Seal)", page)
        self.btn_run_seal.setObjectName("PrimaryBtn")
        self.btn_run_seal.clicked.connect(lambda: self._start_seal(overwrite=False))
        opts_row.addWidget(self.chk_seal_receipt)
        opts_row.addWidget(self.chk_seal_hybrid_pqc)
        opts_row.addStretch(1)
        opts_row.addWidget(self.btn_seal_live_capture)
        opts_row.addWidget(self.btn_seal_bci_avs)
        opts_row.addWidget(self.btn_seal_capability)
        opts_row.addWidget(self.btn_seal_domain_pack)
        opts_row.addWidget(self.btn_run_seal)
        layout.addLayout(opts_row)

        self.seal_mass_card = EpistemicMassCard(page)
        layout.addWidget(self.seal_mass_card)

        self.txt_seal_output = QTextEdit(page)
        self.txt_seal_output.setReadOnly(True)
        self.txt_seal_output.setFont(self._mono)
        self.txt_seal_output.setPlaceholderText("Podsumowanie pieczęci (manifest, bundle_digest, seal_id, Human Receipt Markdown)...")
        layout.addWidget(self.txt_seal_output, 1)
        return page

    def _build_verify_tab(self) -> QWidget:
        page = QWidget(self)
        layout = QVBoxLayout(page)
        layout.setSpacing(8)

        self.verify_dropzone = DropZoneFrame(
            "Upuść plik *.bundle.json (opcjonalnie drugi plik jako --content)",
            accept_dirs=False,
            parent=page,
        )
        self.verify_dropzone.setMaximumHeight(64)
        self.verify_dropzone.paths_dropped.connect(self._on_verify_drop)
        layout.addWidget(self.verify_dropzone)

        form = QGridLayout()
        self.edit_verify_bundle = QLineEdit(page)
        self.edit_verify_bundle.setPlaceholderText("Ścieżka do *.bundle.json...")
        btn_vb = QPushButton("Bundle...", page)
        btn_vb.clicked.connect(self._pick_verify_bundle)

        self.edit_verify_content = QLineEdit(page)
        self.edit_verify_content.setPlaceholderText("Opcjonalnie plik treści / manifestu (--content)...")
        btn_vc = QPushButton("Treść...", page)
        btn_vc.clicked.connect(self._pick_verify_content)

        form.addWidget(QLabel("Bundle JSON:", page), 0, 0)
        form.addWidget(self.edit_verify_bundle, 0, 1)
        form.addWidget(btn_vb, 0, 2)
        form.addWidget(QLabel("Treść (--content):", page), 1, 0)
        form.addWidget(self.edit_verify_content, 1, 1)
        form.addWidget(btn_vc, 1, 2)
        layout.addLayout(form)

        # Pinowanie kluczy autora i zewnętrznych weryfikatorów + skaner QR
        grp_pins = QGroupBox("Pinowanie kluczy & Skaner QR (parytet v1.3.0 / UNPINNED_VERIFIER)", page)
        pg = QGridLayout(grp_pins)
        self.edit_verify_expected_pk = QLineEdit(grp_pins)
        self.edit_verify_expected_pk.setFont(self._mono)
        self.edit_verify_expected_pk.setPlaceholderText("expected_pubkey (64-hex BIP-340 autora)")
        self.edit_verify_expected_pqc_pk = QLineEdit(grp_pins)
        self.edit_verify_expected_pqc_pk.setFont(self._mono)
        self.edit_verify_expected_pqc_pk.setPlaceholderText(
            "expected_pqc_pubkey (64-hex SLH-DSA, Base64 ML-DSA-87 lub sha256:<64-hex>)"
        )
        self.edit_verify_verifier_pks = QLineEdit(grp_pins)
        self.edit_verify_verifier_pks.setFont(self._mono)
        self.edit_verify_verifier_pks.setPlaceholderText(
            "expected_verifier_pubkeys (64-hex po przecinku dla CHALLENGED / SETTLED_*)"
        )
        self.edit_verify_verifier_pqc_pks = QLineEdit(grp_pins)
        self.edit_verify_verifier_pqc_pks.setFont(self._mono)
        self.edit_verify_verifier_pqc_pks.setPlaceholderText(
            "expected_verifier_pqc_pubkeys (klucze PQC lub sha256: po przecinku)"
        )
        self.btn_verify_scan_qr = QPushButton("Skanuj QR (Kamera / Obraz)...", grp_pins)
        self.btn_verify_scan_qr.clicked.connect(self._open_qr_scanner_dialog)
        self.chk_verify_fail_closed_unpinned = QCheckBox(
            "Fail-closed UNPINNED_VERIFIER (blokuj niepinowane SETTLED_*)", grp_pins
        )
        self.chk_verify_fail_closed_unpinned.setChecked(True)

        pg.addWidget(QLabel("Pin autora BIP-340:", grp_pins), 0, 0)
        pg.addWidget(self.edit_verify_expected_pk, 0, 1)
        pg.addWidget(self.btn_verify_scan_qr, 0, 2)
        pg.addWidget(QLabel("Pin autora PQC / sha256:", grp_pins), 1, 0)
        pg.addWidget(self.edit_verify_expected_pqc_pk, 1, 1, 1, 2)
        pg.addWidget(QLabel("Allowlista weryfik. BIP-340:", grp_pins), 2, 0)
        pg.addWidget(self.edit_verify_verifier_pks, 2, 1, 1, 2)
        pg.addWidget(QLabel("Allowlista weryfik. PQC:", grp_pins), 3, 0)
        pg.addWidget(self.edit_verify_verifier_pqc_pks, 3, 1)
        pg.addWidget(self.chk_verify_fail_closed_unpinned, 3, 2)
        layout.addWidget(grp_pins)

        # Policy toggles (strict by default)
        pol_row = QHBoxLayout()
        self.chk_req_sig = QCheckBox("Require signature", page)
        self.chk_req_sig.setChecked(True)
        self.chk_req_env = QCheckBox("Require full-envelope (v1/v2)", page)
        self.chk_req_env.setChecked(True)
        self.chk_req_canon = QCheckBox("Require canonical M_E", page)
        self.chk_req_canon.setChecked(True)
        self.chk_req_pqc = QCheckBox("Require PQC (v2 SLH-DSA / ML-DSA-87)", page)
        self.chk_req_pqc.setChecked(False)
        self.chk_check_v1 = QCheckBox("Offline CHECK-V1", page)
        self.chk_check_v1.setChecked(False)
        for chk in (self.chk_req_sig, self.chk_req_env, self.chk_req_canon, self.chk_req_pqc, self.chk_check_v1):
            pol_row.addWidget(chk)
        pol_row.addStretch(1)
        self.btn_run_verify = QPushButton("Weryfikuj (Fail-Closed)", page)
        self.btn_run_verify.setObjectName("PrimaryBtn")
        self.btn_run_verify.clicked.connect(self._start_verify)
        pol_row.addWidget(self.btn_run_verify)
        layout.addLayout(pol_row)

        verdict_row = QHBoxLayout()
        self.lbl_verify_verdict = QLabel("OCZEKIWANIE", page)
        self.lbl_verify_verdict.setFont(create_font("Consolas", 13.0, bold=True))
        self.lbl_verify_verdict.setAlignment(Qt.AlignCenter)
        self.lbl_verify_verdict.setMinimumWidth(120)
        self.lbl_verify_verdict.setStyleSheet(
            "padding:6px 14px; border-radius:6px; background:#263238; color:#cfd8dc;"
        )
        self.lbl_verify_meta = QLabel("", page)
        self.lbl_verify_meta.setFont(self._mono)
        self.lbl_verify_meta.setWordWrap(True)
        self.lbl_verify_meta.setTextInteractionFlags(Qt.TextSelectableByMouse)
        verdict_row.addWidget(self.lbl_verify_verdict)
        verdict_row.addWidget(self.lbl_verify_meta, 1)
        layout.addLayout(verdict_row)

        self.verify_mass_card = EpistemicMassCard(page)
        layout.addWidget(self.verify_mass_card)

        self.txt_verify_details = QTextEdit(page)
        self.txt_verify_details.setReadOnly(True)
        self.txt_verify_details.setFont(self._mono)
        self.txt_verify_details.setPlaceholderText("Pełna lista błędów, ostrzeżeń (np. legacy signature) i tokenu CHECK-V1...")
        layout.addWidget(self.txt_verify_details, 1)
        return page

    def _build_batch_tab(self) -> QWidget:
        page = QWidget(self)
        layout = QVBoxLayout(page)
        layout.setSpacing(8)

        # Tier 1 & Tier 2: Epoch Batching
        grp_batch = QGroupBox("Tier 1 (OTS) & Tier 2 (37 B VRT1 OP_RETURN) — RFC 6962 Epoch Batch", page)
        bl = QVBoxLayout(grp_batch)

        b_top = QHBoxLayout()
        self.list_batch_bundles = QtWidgets.QListWidget(grp_batch)
        self.list_batch_bundles.setMaximumHeight(82)
        b_btns = QVBoxLayout()
        btn_add_b = QPushButton("Dodaj bundle...", grp_batch)
        btn_add_b.clicked.connect(self._pick_batch_bundles)
        btn_clr_b = QPushButton("Wyczyść", grp_batch)
        btn_clr_b.clicked.connect(self.list_batch_bundles.clear)
        b_btns.addWidget(btn_add_b)
        b_btns.addWidget(btn_clr_b)
        b_btns.addStretch(1)
        b_top.addWidget(self.list_batch_bundles, 1)
        b_top.addLayout(b_btns)
        bl.addLayout(b_top)

        b_grid = QGridLayout()
        self.edit_batch_chain = QLineEdit(grp_batch)
        self.edit_batch_chain.setPlaceholderText("Opcjonalnie flight_recorder.jsonl...")
        btn_bc = QPushButton("Łańcuch...", grp_batch)
        btn_bc.clicked.connect(self._pick_batch_chain)

        self.edit_batch_label = QLineEdit(grp_batch)
        self.edit_batch_label.setPlaceholderText("Etykieta epoki (np. epoch-2026-12-05)...")

        self.edit_batch_out = QLineEdit(grp_batch)
        self.edit_batch_out.setPlaceholderText("Opcjonalna ścieżka zapisu veritas_epoch_batch_v1 JSON...")
        btn_bo = QPushButton("Zapisz jako...", grp_batch)
        btn_bo.clicked.connect(self._pick_batch_out)

        b_grid.addWidget(QLabel("Flight Recorder:", grp_batch), 0, 0)
        b_grid.addWidget(self.edit_batch_chain, 0, 1)
        b_grid.addWidget(btn_bc, 0, 2)
        b_grid.addWidget(QLabel("Etykieta epoki:", grp_batch), 1, 0)
        b_grid.addWidget(self.edit_batch_label, 1, 1, 1, 2)
        b_grid.addWidget(QLabel("Plik batch JSON:", grp_batch), 2, 0)
        b_grid.addWidget(self.edit_batch_out, 2, 1)
        b_grid.addWidget(btn_bo, 2, 2)
        bl.addLayout(b_grid)

        b_pol = QHBoxLayout()
        self.chk_batch_sig = QCheckBox("Require signatures", grp_batch)
        self.chk_batch_sig.setChecked(True)
        self.chk_batch_env = QCheckBox("Require envelope sig", grp_batch)
        self.chk_batch_env.setChecked(True)
        self.chk_batch_canon = QCheckBox("Require canonical M_E", grp_batch)
        self.chk_batch_canon.setChecked(True)
        self.btn_build_batch = QPushButton("Zbuduj i zweryfikuj Batch", grp_batch)
        self.btn_build_batch.setObjectName("PrimaryBtn")
        self.btn_build_batch.clicked.connect(lambda: self._start_build_batch(overwrite=False))
        for w in (self.chk_batch_sig, self.chk_batch_env, self.chk_batch_canon):
            b_pol.addWidget(w)
        b_pol.addStretch(1)
        b_pol.addWidget(self.btn_build_batch)
        bl.addLayout(b_pol)

        # Verify existing batch + leaf inclusion
        vb_row = QHBoxLayout()
        self.edit_verify_batch_file = QLineEdit(grp_batch)
        self.edit_verify_batch_file.setPlaceholderText("Plik istniejącego batcha do weryfikacji...")
        btn_vbf = QPushButton("Batch...", grp_batch)
        btn_vbf.clicked.connect(self._pick_verify_batch_file)
        self.edit_verify_leaf = QLineEdit(grp_batch)
        self.edit_verify_leaf.setPlaceholderText("Opcjonalnie 64-hex liść do sprawdzenia inkluzji...")
        self.btn_verify_batch = QPushButton("Weryfikuj Batch", grp_batch)
        self.btn_verify_batch.clicked.connect(self._start_verify_batch)
        for w in (self.edit_verify_batch_file, btn_vbf, self.edit_verify_leaf, self.btn_verify_batch):
            vb_row.addWidget(w)
        bl.addLayout(vb_row)

        # Outputs: OTS digest + VRT1 OP_RETURN with copy buttons
        out_grid = QGridLayout()
        self.edit_ots_digest = QLineEdit(grp_batch)
        self.edit_ots_digest.setReadOnly(True)
        self.edit_ots_digest.setFont(self._mono)
        btn_copy_ots = QPushButton("Kopiuj OTS", grp_batch)
        btn_copy_ots.clicked.connect(lambda: self._copy_text(self.edit_ots_digest.text(), "ots_target_digest_sha256"))

        self.edit_op_return = QLineEdit(grp_batch)
        self.edit_op_return.setReadOnly(True)
        self.edit_op_return.setFont(self._mono)
        btn_copy_opr = QPushButton("Kopiuj VRT1", grp_batch)
        btn_copy_opr.clicked.connect(lambda: self._copy_text(self.edit_op_return.text(), "VRT1 OP_RETURN hex"))

        out_grid.addWidget(QLabel("Tier 1 ots_target_digest_sha256:", grp_batch), 0, 0)
        out_grid.addWidget(self.edit_ots_digest, 0, 1)
        out_grid.addWidget(btn_copy_ots, 0, 2)
        out_grid.addWidget(QLabel("Tier 2 VRT1 OP_RETURN (39 B script / 37 B payload):", grp_batch), 1, 0)
        out_grid.addWidget(self.edit_op_return, 1, 1)
        out_grid.addWidget(btn_copy_opr, 1, 2)
        bl.addLayout(out_grid)

        self.lbl_batch_status = QLabel("", grp_batch)
        self.lbl_batch_status.setFont(self._mono)
        self.lbl_batch_status.setWordWrap(True)
        bl.addWidget(self.lbl_batch_status)
        layout.addWidget(grp_batch)

        # Tier 3: Optional RFC 3161 Compliance Bridge
        grp_rfc = QGroupBox("Opcjonalny Tier 3 — RFC 3161 (zewnętrzny most PKI/X.509)", page)
        rl = QVBoxLayout(grp_rfc)
        lbl_disc = QLabel(RFC3161_DISCLAIMER, grp_rfc)
        lbl_disc.setWordWrap(True)
        lbl_disc.setStyleSheet(
            "color:#ffe082; background:#302712; border-left:3px solid #f9a825; padding:4px 8px; font-size:11px;"
        )
        rl.addWidget(lbl_disc)

        r_grid = QGridLayout()
        self.edit_rfc_file = QLineEdit(grp_rfc)
        self.edit_rfc_file.setPlaceholderText("Plik źródłowy do żądania .tsq lub weryfikacji imprintu...")
        btn_rf = QPushButton("Plik...", grp_rfc)
        btn_rf.clicked.connect(self._pick_rfc_file)

        self.edit_rfc_tsq = QLineEdit(grp_rfc)
        self.edit_rfc_tsq.setPlaceholderText("Ścieżka .tsq (zapis) lub .tsr/.tsq (weryfikacja)...")
        btn_rt = QPushButton("TSQ/TSR...", grp_rfc)
        btn_rt.clicked.connect(self._pick_rfc_tsq)

        r_grid.addWidget(QLabel("Plik źródłowy:", grp_rfc), 0, 0)
        r_grid.addWidget(self.edit_rfc_file, 0, 1)
        r_grid.addWidget(btn_rf, 0, 2)
        r_grid.addWidget(QLabel("Plik .tsq / .tsr:", grp_rfc), 1, 0)
        r_grid.addWidget(self.edit_rfc_tsq, 1, 1)
        r_grid.addWidget(btn_rt, 1, 2)
        rl.addLayout(r_grid)

        r_btns = QHBoxLayout()
        btn_gen_tsq = QPushButton("Generuj .tsq", grp_rfc)
        btn_gen_tsq.clicked.connect(lambda: self._start_gen_tsq(overwrite=False))
        btn_ver_tsr = QPushButton("Weryfikuj imprint SHA-256", grp_rfc)
        btn_ver_tsr.clicked.connect(self._start_verify_tsr)
        r_btns.addWidget(btn_gen_tsq)
        r_btns.addWidget(btn_ver_tsr)
        r_btns.addStretch(1)
        rl.addLayout(r_btns)

        self.lbl_rfc_result = QLabel("", grp_rfc)
        self.lbl_rfc_result.setFont(self._mono)
        self.lbl_rfc_result.setWordWrap(True)
        rl.addWidget(self.lbl_rfc_result)
        layout.addWidget(grp_rfc)
        layout.addStretch(1)
        return page

    def _build_chains_tab(self) -> QWidget:
        page = QWidget(self)
        layout = QVBoxLayout(page)
        layout.setSpacing(8)

        grid = QGridLayout()
        self.combo_chain_type = QComboBox(page)
        self.combo_chain_type.addItem("Flight Recorder (veritas_flight_recorder_v1)", "flight_recorder")
        self.combo_chain_type.addItem("Audit Trail (VeritasAuditTrail)", "audit_trail")
        self.combo_chain_type.addItem("VERITAS-STREAM-V1 (veritas_stream_v1)", "veritas_stream_v1")
        self.combo_chain_type.addItem(
            "Equivocation Proof (O(log N) veritas_equivocation_proof_v1)",
            "veritas_equivocation_proof_v1",
        )

        self.edit_chain_path = QLineEdit(page)
        self.edit_chain_path.setPlaceholderText("Ścieżka do pliku *.jsonl / *.stream.json...")
        btn_cp = QPushButton("Plik JSONL/JSON...", page)
        btn_cp.clicked.connect(self._pick_chain_file)

        self.edit_chain_expected_pk = QLineEdit(page)
        self.edit_chain_expected_pk.setFont(self._mono)
        self.edit_chain_expected_pk.setPlaceholderText(
            "expected_pubkey (64-hex x-only) — w veritas-lite>=1.2.2 wymusza ważne podpisy BIP-340 fail-closed"
        )
        btn_use_active_pk = QPushButton("Użyj aktywnego klucza", page)
        btn_use_active_pk.clicked.connect(self._fill_expected_pubkey_from_active)

        grid.addWidget(QLabel("Typ łańcucha:", page), 0, 0)
        grid.addWidget(self.combo_chain_type, 0, 1, 1, 2)
        grid.addWidget(QLabel("Plik JSONL/JSON:", page), 1, 0)
        grid.addWidget(self.edit_chain_path, 1, 1)
        grid.addWidget(btn_cp, 1, 2)
        grid.addWidget(QLabel("Pin expected_pubkey:", page), 2, 0)
        grid.addWidget(self.edit_chain_expected_pk, 2, 1)
        grid.addWidget(btn_use_active_pk, 2, 2)
        layout.addLayout(grid)

        pol = QHBoxLayout()
        self.chk_chain_req_sig = QCheckBox("Require BIP-340 signatures", page)
        self.chk_chain_req_sig.setChecked(True)
        self.chk_chain_strict = QCheckBox("Strict mode (Audit Trail)", page)
        self.chk_chain_strict.setChecked(True)
        self.chk_chain_req_eos = QCheckBox("Require EOS (Stream)", page)
        self.chk_chain_req_eos.setChecked(True)
        self.chk_chain_req_pqc = QCheckBox("Require PQC (v2)", page)
        self.chk_chain_req_pqc.setChecked(False)
        self.btn_run_chain_audit = QPushButton("Audytuj łańcuch (Fail-Closed)", page)
        self.btn_run_chain_audit.setObjectName("PrimaryBtn")
        self.btn_run_chain_audit.clicked.connect(self._start_chain_audit)
        pol.addWidget(self.chk_chain_req_sig)
        pol.addWidget(self.chk_chain_strict)
        pol.addWidget(self.chk_chain_req_eos)
        pol.addWidget(self.chk_chain_req_pqc)
        pol.addStretch(1)
        pol.addWidget(self.btn_run_chain_audit)
        layout.addLayout(pol)

        verdict_row = QHBoxLayout()
        self.lbl_chain_verdict = QLabel("OCZEKIWANIE", page)
        self.lbl_chain_verdict.setFont(create_font("Consolas", 12.0, bold=True))
        self.lbl_chain_verdict.setAlignment(Qt.AlignCenter)
        self.lbl_chain_verdict.setMinimumWidth(110)
        self.lbl_chain_verdict.setStyleSheet(
            "padding:5px 12px; border-radius:6px; background:#263238; color:#cfd8dc;"
        )
        self.lbl_chain_msg = QLabel("", page)
        self.lbl_chain_msg.setFont(self._mono)
        self.lbl_chain_msg.setWordWrap(True)
        verdict_row.addWidget(self.lbl_chain_verdict)
        verdict_row.addWidget(self.lbl_chain_msg, 1)
        layout.addLayout(verdict_row)

        self.tbl_chain_rows = QtWidgets.QTableWidget(0, 5, page)
        self.tbl_chain_rows.setHorizontalHeaderLabels(
            ["#", "Stan / Typ", "Podpis", "Sygnatariusz", "Hash / Podsumowanie"]
        )
        self.tbl_chain_rows.horizontalHeader().setStretchLastSection(True)
        self.tbl_chain_rows.setEditTriggers(QtWidgets.QAbstractItemView.NoEditTriggers)
        layout.addWidget(self.tbl_chain_rows, 1)
        return page

    def _build_keys_tab(self) -> QWidget:
        page = QWidget(self)
        layout = QVBoxLayout(page)
        layout.setSpacing(8)

        lbl_domain = QLabel(KEY_DOMAIN_NOTE, page)
        lbl_domain.setWordWrap(True)
        lbl_domain.setStyleSheet(
            "color:#b3e5fc; background:#122636; border-left:3px solid #29b6f6; padding:6px 8px; font-size:11px;"
        )
        layout.addWidget(lbl_domain)

        # Generate / Load / Save actions
        actions = QHBoxLayout()
        btn_gen = QPushButton("Generuj klucz (CSPRNG)", page)
        btn_gen.setObjectName("PrimaryBtn")
        btn_gen.clicked.connect(self._action_generate_key)
        btn_load = QPushButton("Wczytaj plik klucza...", page)
        btn_load.clicked.connect(self._action_load_key)
        btn_save = QPushButton("Zapisz atomowo (0o600)...", page)
        btn_save.clicked.connect(self._action_save_key)
        btn_clear = QPushButton("Wyczyść z RAM", page)
        btn_clear.setObjectName("DangerBtn")
        btn_clear.clicked.connect(self._clear_active_key)
        for b in (btn_gen, btn_load, btn_save, btn_clear):
            actions.addWidget(b)
        actions.addStretch(1)
        layout.addLayout(actions)

        # Deterministic derivation m/8374'
        grp_der = QGroupBox("Derywacja deterministyczna m/8374'/0'/<account>'/<role>/<index>", page)
        dg = QGridLayout(grp_der)
        self.edit_seed_hex = QLineEdit(grp_der)
        self.edit_seed_hex.setEchoMode(QLineEdit.Password)
        self.edit_seed_hex.setPlaceholderText("Seed hex (>= 32 znaki / 16 B) — maskowany")
        self.spin_account = QtWidgets.QSpinBox(grp_der)
        self.spin_account.setRange(0, 1_000_000)
        self.combo_role = QComboBox(grp_der)
        self.combo_role.addItem("0 — Author / Agent", 0)
        self.combo_role.addItem("1 — Verifier", 1)
        self.combo_role.addItem("2 — Challenger", 2)
        self.spin_index = QtWidgets.QSpinBox(grp_der)
        self.spin_index.setRange(0, 1_000_000)
        btn_derive = QPushButton("Derywuj m/8374'", grp_der)
        btn_derive.clicked.connect(self._action_derive_key)
        self.btn_camera_entropy = QPushButton("Entropia z kamery (CMOS)", grp_der)
        self.btn_camera_entropy.clicked.connect(self._action_harvest_camera_entropy)

        dg.addWidget(QLabel("Seed hex:", grp_der), 0, 0)
        dg.addWidget(self.edit_seed_hex, 0, 1, 1, 5)
        dg.addWidget(self.btn_camera_entropy, 0, 6)
        dg.addWidget(QLabel("account:", grp_der), 1, 0)
        dg.addWidget(self.spin_account, 1, 1)
        dg.addWidget(QLabel("role:", grp_der), 1, 2)
        dg.addWidget(self.combo_role, 1, 3)
        dg.addWidget(QLabel("index:", grp_der), 1, 4)
        dg.addWidget(self.spin_index, 1, 5)
        dg.addWidget(btn_derive, 1, 6)
        layout.addWidget(grp_der)

        # Active key display (privkey masked by default)
        grp_cur = QGroupBox("Aktywny klucz podpisujący", page)
        cg = QGridLayout(grp_cur)
        self.edit_key_pub = QLineEdit(grp_cur)
        self.edit_key_pub.setReadOnly(True)
        self.edit_key_pub.setFont(self._mono)
        btn_copy_pub = QPushButton("Kopiuj pubkey_xonly", grp_cur)
        btn_copy_pub.clicked.connect(lambda: self._copy_text(self.edit_key_pub.text(), "pubkey_xonly"))

        self.edit_key_type = QLineEdit(grp_cur)
        self.edit_key_type.setReadOnly(True)
        self.edit_key_type.setFont(self._mono)

        self.edit_key_path = QLineEdit(grp_cur)
        self.edit_key_path.setReadOnly(True)
        self.edit_key_path.setFont(self._mono)

        self.edit_key_priv = QLineEdit(grp_cur)
        self.edit_key_priv.setReadOnly(True)
        self.edit_key_priv.setFont(self._mono)
        self.edit_key_priv.setEchoMode(QLineEdit.Password)
        self.btn_reveal_priv = QPushButton("Pokaż", grp_cur)
        self.btn_reveal_priv.setCheckable(True)
        self.btn_reveal_priv.toggled.connect(self._toggle_privkey_visibility)
        self.btn_copy_priv = QPushButton("Kopiuj sekret...", grp_cur)
        self.btn_copy_priv.clicked.connect(self._copy_privkey_consciously)

        cg.addWidget(QLabel("pubkey_xonly:", grp_cur), 0, 0)
        cg.addWidget(self.edit_key_pub, 0, 1)
        cg.addWidget(btn_copy_pub, 0, 2, 1, 2)
        cg.addWidget(QLabel("key_type:", grp_cur), 1, 0)
        cg.addWidget(self.edit_key_type, 1, 1, 1, 3)
        cg.addWidget(QLabel("Ścieżka / źródło:", grp_cur), 2, 0)
        cg.addWidget(self.edit_key_path, 2, 1, 1, 3)
        cg.addWidget(QLabel("privkey_hex (maskowany):", grp_cur), 3, 0)
        cg.addWidget(self.edit_key_priv, 3, 1)
        cg.addWidget(self.btn_reveal_priv, 3, 2)
        cg.addWidget(self.btn_copy_priv, 3, 3)
        layout.addWidget(grp_cur)

        # Post-Quantum FIPS 205 / FIPS 204 keypair group (hybrydowy v2)
        grp_pqc = QGroupBox("Klucz post-kwantowy FIPS 205 / FIPS 204 (SLH-DSA / ML-DSA-87 — hybrydowy v2)", page)
        pg = QGridLayout(grp_pqc)
        self.combo_pqc_alg = QComboBox(grp_pqc)
        for alg_name in self.controller.supported_pqc_algorithms():
            label = (
                "SLH-DSA-SHA2-128s (FIPS 205)"
                if alg_name == "SLH-DSA-SHA2-128s"
                else f"{alg_name} (FIPS 204 CNSA 2.0)"
            )
            self.combo_pqc_alg.addItem(label, alg_name)
        self.combo_pqc_alg.currentIndexChanged.connect(self._refresh_pqc_backend_label)

        backend_name = self.controller.pqc_backend_name()
        self.lbl_pqc_backend = QLabel(
            f"Backend PQC: {backend_name}" if backend_name else "Backend PQC: niedostępny",
            grp_pqc,
        )
        self.lbl_pqc_backend.setFont(self._mono)
        btn_gen_pqc = QPushButton("Generuj PQC", grp_pqc)
        btn_gen_pqc.clicked.connect(self._action_generate_pqc_key)
        btn_load_pqc = QPushButton("Wczytaj PQC...", grp_pqc)
        btn_load_pqc.clicked.connect(self._action_load_pqc_key)
        btn_save_pqc = QPushButton("Zapisz PQC (0o600)...", grp_pqc)
        btn_save_pqc.clicked.connect(self._action_save_pqc_key)
        btn_clear_pqc = QPushButton("Wyczyść PQC", grp_pqc)
        btn_clear_pqc.setObjectName("DangerBtn")
        btn_clear_pqc.clicked.connect(self._clear_active_pqc_key)

        pqc_actions = QHBoxLayout()
        pqc_actions.addWidget(self.combo_pqc_alg)
        pqc_actions.addWidget(self.lbl_pqc_backend)
        pqc_actions.addStretch(1)
        for b in (btn_gen_pqc, btn_load_pqc, btn_save_pqc, btn_clear_pqc):
            pqc_actions.addWidget(b)
        pg.addLayout(pqc_actions, 0, 0, 1, 4)

        self.edit_pqc_pub = QLineEdit(grp_pqc)
        self.edit_pqc_pub.setReadOnly(True)
        self.edit_pqc_pub.setFont(self._mono)
        btn_copy_pqc_pub = QPushButton("Kopiuj pqc_pubkey", grp_pqc)
        btn_copy_pqc_pub.clicked.connect(lambda: self._copy_text(self.edit_pqc_pub.text(), "pqc_pubkey"))

        self.edit_pqc_fp = QLineEdit(grp_pqc)
        self.edit_pqc_fp.setReadOnly(True)
        self.edit_pqc_fp.setFont(self._mono)
        self.edit_pqc_fp.setPlaceholderText("Kompaktowy pin sha256:<64-hex>...")
        self.btn_copy_pqc_fp = QPushButton("Kopiuj sha256:", grp_pqc)
        self.btn_copy_pqc_fp.clicked.connect(
            lambda: self._copy_text(self.edit_pqc_fp.text(), "pqc_pubkey_fingerprint")
        )

        self.edit_pqc_priv = QLineEdit(grp_pqc)
        self.edit_pqc_priv.setReadOnly(True)
        self.edit_pqc_priv.setFont(self._mono)
        self.edit_pqc_priv.setEchoMode(QLineEdit.Password)
        self.btn_reveal_pqc_priv = QPushButton("Pokaż", grp_pqc)
        self.btn_reveal_pqc_priv.setCheckable(True)
        self.btn_reveal_pqc_priv.toggled.connect(self._toggle_pqc_privkey_visibility)

        pg.addWidget(QLabel("pqc_pubkey (hex / Base64):", grp_pqc), 1, 0)
        pg.addWidget(self.edit_pqc_pub, 1, 1)
        pg.addWidget(btn_copy_pqc_pub, 1, 2, 1, 2)
        pg.addWidget(QLabel("Odcisk pinu (sha256:):", grp_pqc), 2, 0)
        pg.addWidget(self.edit_pqc_fp, 2, 1)
        pg.addWidget(self.btn_copy_pqc_fp, 2, 2, 1, 2)
        pg.addWidget(QLabel("pqc_privkey_hex (maskowany):", grp_pqc), 3, 0)
        pg.addWidget(self.edit_pqc_priv, 3, 1)
        pg.addWidget(self.btn_reveal_pqc_priv, 3, 2, 1, 2)
        layout.addWidget(grp_pqc)
        layout.addStretch(1)
        return page

    # ── Mode & Routing ────────────────────────────────────────────────────────
    def set_compact_mode(self, compact: bool) -> None:
        self._compact_mode = bool(compact)
        self.compact_panel.setVisible(self._compact_mode)
        self.tabs.setVisible(not self._compact_mode)
        self.btn_toggle_compact.setText(
            "Rozwiń panel pełny" if self._compact_mode else "Tryb kompaktowy"
        )
        if self._compact_mode:
            self.resize(560, 310)
        else:
            self.resize(940, 740)

    def _open_tab(self, index: int) -> None:
        self.set_compact_mode(False)
        self.tabs.setCurrentIndex(index)

    def route_path(self, path_str: str) -> None:
        """Route a dropped or CLI-supplied path to the appropriate tab."""
        p = Path(path_str)
        name_low = p.name.lower()
        if p.is_file() and (name_low.endswith(".bundle.json") or name_low == "bundle.json"):
            self.edit_verify_bundle.setText(str(p))
            self._open_tab(self.TAB_VERIFY)
        elif p.is_file() and (
            name_low.endswith(".jsonl")
            or name_low.endswith(".stream.json")
            or name_low.endswith(".equivocation.json")
        ):
            self.edit_chain_path.setText(str(p))
            self._open_tab(self.TAB_CHAINS)
        else:
            self.edit_seal_target.setText(str(p))
            self._open_tab(self.TAB_SEAL)

    def _handle_compact_drop(self, paths: List[str]) -> None:
        if paths:
            self.route_path(paths[0])

    # ── Worker lifecycle ──────────────────────────────────────────────────────
    def _run_background(
        self,
        label: str,
        fn: Callable,
        *,
        kwargs: dict,
        on_success: Callable,
        on_exists: Optional[Callable[[str], None]] = None,
    ) -> None:
        if self._active_worker is not None and self._active_worker.isRunning():
            self.lbl_status.setText("Trwa inna operacja w tle — poczekaj lub ją anuluj.")
            return

        self.lbl_status.setText(f"W toku: {label}...")
        self.btn_cancel_task.setVisible(True)
        worker = TaskWorker(fn, kwargs=kwargs, pass_cancel_event=True, parent=self)
        self._active_worker = worker

        def _handle_ok(res):
            self.lbl_status.setText(f"Zakończono: {label}.")
            on_success(res)

        def _handle_err(err_type: str, message: str):
            if err_type == "FileExistsError" and on_exists is not None:
                self.lbl_status.setText("Plik docelowy już istnieje — wymagane potwierdzenie.")
                on_exists(message)
                return
            self.lbl_status.setText(f"BŁĄD ({err_type}): {message}")
            QMessageBox.warning(self, "Veritas Notary — błąd operacji", f"{message}")

        def _handle_cancel(message: str):
            self.lbl_status.setText(message)

        def _handle_done():
            self.btn_cancel_task.setVisible(False)
            self._active_worker = None

        worker.succeeded.connect(_handle_ok)
        worker.failed.connect(_handle_err)
        worker.cancelled.connect(_handle_cancel)
        worker.finished_clean.connect(_handle_done)
        worker.start()

    def _cancel_active_task(self) -> None:
        if self._active_worker is not None and self._active_worker.isRunning():
            self._active_worker.request_cancel()
            self.lbl_status.setText("Wysyłanie żądania anulowania...")

    def closeEvent(self, event) -> None:  # noqa: N802
        if self._active_worker is not None and self._active_worker.isRunning():
            self._active_worker.request_cancel()
            self._active_worker.wait(1500)
        super().closeEvent(event)

    # ── Helpers ───────────────────────────────────────────────────────────────
    def _copy_text(self, text: str, label: str) -> None:
        clean = (text or "").strip()
        if not clean:
            self.lbl_status.setText(f"Brak wartości do skopiowania ({label}).")
            return
        cb = QApplication.clipboard()
        if cb is not None:
            cb.setText(clean)
            self.lbl_status.setText(f"Skopiowano {label} do schowka.")

    def _confirm_overwrite(self, detail: str) -> bool:
        ans = QMessageBox.question(
            self,
            "Potwierdź nadpisanie pliku",
            f"{detail}\n\nCzy na pewno nadpisać istniejący plik?",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No,
        )
        return ans == QMessageBox.Yes

    # ── A. Seal actions ───────────────────────────────────────────────────────
    def _on_seal_drop(self, paths: List[str]) -> None:
        if paths:
            self.edit_seal_target.setText(paths[0])

    def _pick_seal_file(self) -> None:
        path, _ = QFileDialog.getOpenFileName(self, "Wybierz plik do zapieczętowania")
        if path:
            self.edit_seal_target.setText(path)

    def _pick_seal_dir(self) -> None:
        path = QFileDialog.getExistingDirectory(self, "Wybierz katalog do zamrożenia (veritas_manifest_v1)")
        if path:
            self.edit_seal_target.setText(path)

    def _pick_seal_out_dir(self) -> None:
        path = QFileDialog.getExistingDirectory(self, "Wybierz katalog wyjściowy")
        if path:
            self.edit_seal_out_dir.setText(path)

    def _start_seal(self, *, overwrite: bool) -> None:
        target = self.edit_seal_target.text().strip()
        if not target:
            self.lbl_status.setText("Wybierz plik lub katalog do zapieczętowania.")
            return
        use_hybrid_pqc = self.chk_seal_hybrid_pqc.isChecked()
        if use_hybrid_pqc:
            if not self._active_privkey_hex or not self._active_pqc_privkey_hex:
                self.lbl_status.setText(
                    "Podpis hybrydowy v2 wymaga aktywnego klucza BIP-340 oraz PQC SLH-DSA w zakładce Keys."
                )
                return
        out_dir = self.edit_seal_out_dir.text().strip() or None
        self._run_background(
            "Seal / Notarize",
            self.controller.seal_target,
            kwargs={
                "target_path": target,
                "output_dir": out_dir,
                "ai_claim": self.edit_seal_claim.text().strip(),
                "privkey_hex": self._active_privkey_hex,
                "pqc_privkey_hex": self._active_pqc_privkey_hex if use_hybrid_pqc else None,
                "pqc_pubkey": (
                    self._active_pqc_key_info.pqc_pubkey
                    if (use_hybrid_pqc and self._active_pqc_key_info is not None)
                    else None
                ),
                "pqc_alg": (
                    self._active_pqc_key_info.algorithm
                    if (use_hybrid_pqc and self._active_pqc_key_info is not None)
                    else None
                ),
                "export_receipt": self.chk_seal_receipt.isChecked(),
                "overwrite": overwrite,
            },
            on_success=self._render_seal_result,
            on_exists=lambda msg: self._start_seal(overwrite=True) if self._confirm_overwrite(msg) else None,
        )

    def _render_seal_result(self, res: SealResult) -> None:
        self.seal_mass_card.set_epistemic_mass(res.epistemic_mass)
        lines = [
            "OK — Zapieczętowano deterministycznie (fail-closed)",
            f"Cel             : {res.target_path}",
            f"Bundle          : {res.bundle_path}",
            f"bundle_digest   : {res.bundle_digest}",
            f"content_sha256  : {res.content_sha256}",
            f"content_blake2b : {res.content_blake2b}",
            f"seal_id         : {res.seal_id}",
            f"signature_scheme: {res.signature_scheme}",
            f"signer_pubkey   : {res.signer_pubkey or 'unsigned'}",
        ]
        if res.pqc_alg:
            lines.append(f"pqc_alg         : {res.pqc_alg}")
        if res.pqc_pubkey:
            lines.append(f"pqc_pubkey      : {res.pqc_pubkey}")
        if res.is_directory:
            lines.extend(
                [
                    f"Manifest        : {res.manifest_path}",
                    f"file_count      : {res.manifest_file_count}",
                    f"root_sha256     : {res.manifest_root_sha256}",
                ]
            )
        if res.receipt_path:
            lines.append(f"Human Receipt   : {res.receipt_path}")
        if res.receipt_markdown:
            lines.extend(["", "─── Podgląd Human Receipt (Markdown) ───", res.receipt_markdown])
        self.txt_seal_output.setPlainText("\n".join(lines))

    # ── B. Verify actions ─────────────────────────────────────────────────────
    def _on_verify_drop(self, paths: List[str]) -> None:
        for p in paths:
            if p.lower().endswith(".json") and not self.edit_verify_bundle.text().strip():
                self.edit_verify_bundle.setText(p)
            elif p.lower().endswith(".bundle.json"):
                self.edit_verify_bundle.setText(p)
            else:
                self.edit_verify_content.setText(p)

    def _pick_verify_bundle(self) -> None:
        path, _ = QFileDialog.getOpenFileName(self, "Wybierz bundle JSON", "", "JSON (*.json);;Wszystkie (*.*)")
        if path:
            self.edit_verify_bundle.setText(path)

    def _pick_verify_content(self) -> None:
        path, _ = QFileDialog.getOpenFileName(self, "Wybierz plik treści (--content)")
        if path:
            self.edit_verify_content.setText(path)

    def open_tool_dialog(self, tool_name: str) -> None:
        """Open one of the specialized local dialogs directly (from Settings or HUD menu)."""
        dispatch = {
            "bci_avs": self._open_bci_avs_dialog,
            "live_capture": self._open_live_capture_dialog,
            "qr_scanner": self._open_qr_scanner_dialog,
            "capability": self._open_capability_dialog,
            "domain_pack": self._open_domain_pack_dialog,
        }
        fn = dispatch.get(tool_name)
        if fn is not None:
            fn()

    def _open_live_capture_dialog(self) -> None:
        from .camera_dialogs import LiveCaptureDialog

        dlg = LiveCaptureDialog(
            self.controller,
            privkey_hex=self._active_privkey_hex,
            pqc_privkey_hex=self._active_pqc_privkey_hex,
            pqc_key_info=self._active_pqc_key_info,
            parent=self,
        )
        if dlg.exec_() == dlg.Accepted and dlg.capture_result is not None:
            res = dlg.capture_result
            lines = [
                f"OK — Zapieczętowano strumień VERITAS-STREAM-V1 ({res.source_kind})",
                f"stream_id       : {res.stream_id}",
                f"Plik strumienia : {res.stream_path}",
                f"tree_root       : {res.tree_root}",
                f"chunks / ckpts  : {res.chunk_count} / {res.checkpoint_count} (EOS={res.eos_sealed})",
                f"signer_pubkey   : {res.signer_pubkey}",
            ]
            if res.pqc_alg:
                lines.append(f"pqc_alg         : {res.pqc_alg}")
            if res.pqc_pubkey:
                lines.append(f"pqc_pubkey      : {res.pqc_pubkey}")
            if res.anchor_after_block_hash:
                lines.append(f"Time-Sandwich > : {res.anchor_after_block_hash}")
            if res.ring_buffer_used:
                lines.append(f"RAM ring-buffer : tak (odrzucono starszych: {res.dropped_ring_items})")
            if res.bundle_path:
                lines.append(f"Bundle          : {res.bundle_path}")
                lines.append(f"bundle_digest   : {res.bundle_digest}")
            lines.extend(["", res.analog_hole_notice])
            self.txt_seal_output.setPlainText("\n".join(lines))
            self.edit_chain_path.setText(res.stream_path)
            self.lbl_status.setText(
                f"Zapieczętowano VERITAS-STREAM-V1 ({res.chunk_count} próbek, EOS=True)."
            )

    def _open_bci_avs_dialog(self) -> None:
        from .bci_avs_dialog import BciAvsDialog

        dlg = BciAvsDialog(
            self.controller,
            privkey_hex=self._active_privkey_hex,
            pqc_privkey_hex=self._active_pqc_privkey_hex,
            pqc_key_info=self._active_pqc_key_info,
            parent=self,
        )
        dlg.exec_()
        if dlg.bci_capture_result is not None:
            res = dlg.bci_capture_result
            self.edit_chain_path.setText(res.stream_path)
            self.txt_seal_output.setPlainText(
                f"OK — Zapieczętowano sesję BCI (VERITAS-STREAM-V1, EOS={res.eos_sealed})\n"
                f"stream_path : {res.stream_path}\n"
                f"tree_root   : {res.tree_root}\n"
                f"bundle_path : {res.bundle_path or 'brak'}\n"
                f"\n{res.analog_hole_notice}"
            )
            self.lbl_status.setText(
                f"Zapieczętowano sesję BCI ({res.chunk_count} epok EEG, EOS=True)."
            )
        elif dlg.avs_result is not None:
            rnd = dlg.avs_result["render"]
            seal = dlg.avs_result.get("seal")
            self.txt_seal_output.setPlainText(
                f"OK — Wygenerowano sesję Mind Machine / AVS ({rnd.mode})\n"
                f"WAV         : {rnd.wav_path}\n"
                f"wav_sha256  : {rnd.wav_sha256}\n"
                f"Bundle      : {seal.bundle_path if seal else 'nie wybrano'}"
            )
            self.lbl_status.setText(f"Wygenerowano sesję AVS WAV ({rnd.mode}).")

    def _open_capability_dialog(self) -> None:
        from .capability_dialog import ExecutableSignatureDialog

        dlg = ExecutableSignatureDialog(
            self.controller,
            privkey_hex=self._active_privkey_hex,
            pubkey_xonly=self._active_key_info.pubkey_xonly if self._active_key_info else None,
            pqc_privkey_hex=self._active_pqc_privkey_hex,
            pqc_key_info=self._active_pqc_key_info,
            parent=self,
        )
        dlg.exec_()

    def _open_domain_pack_dialog(self) -> None:
        from .domain_pack_dialog import DomainModelPackDialog

        dlg = DomainModelPackDialog(
            self.controller,
            privkey_hex=self._active_privkey_hex,
            pubkey_xonly=self._active_key_info.pubkey_xonly if self._active_key_info else None,
            pqc_privkey_hex=self._active_pqc_privkey_hex,
            pqc_key_info=self._active_pqc_key_info,
            parent=self,
        )
        dlg.exec_()
        if dlg.pack_result is not None:
            r = dlg.pack_result
            self.txt_seal_output.setPlainText(
                f"OK — Paczka Odpowiedzialności Modelu [{r.domain}]: {r.model_name} v{r.model_version}\n"
                f"domain_pack   : {r.pack_path}\n"
                f"manifest_root : {r.model_manifest_root}\n"
                f"bundle_digest : {r.bundle_digest}\n"
                f"capability_id : {r.capability_id}\n"
                f"\n{r.accountability_notice}"
            )
            self.lbl_status.setText(f"Wystawiono paczkę modelu domenowego: {r.model_name} v{r.model_version}.")

    def _open_qr_scanner_dialog(self) -> None:
        from .camera_dialogs import CameraQRScannerDialog

        dlg = CameraQRScannerDialog(self.controller, parent=self)
        if dlg.exec_() == dlg.Accepted and dlg.scan_result is not None:
            self.apply_scanned_qr_result(dlg.scan_result)

    def apply_scanned_qr_result(self, res: dict) -> None:
        """Apply a decoded & classified QR payload to Verify pin fields or details panel."""
        classified = res.get("classified") or {}
        kind = classified.get("kind", "unknown")
        if kind == "pqc_pin" and classified.get("expected_pqc_pubkey"):
            self.edit_verify_expected_pqc_pk.setText(str(classified["expected_pqc_pubkey"]))
            self.chk_req_pqc.setChecked(True)
            self.lbl_status.setText("Wczytano pin PQC z kodu QR.")
        elif kind == "hex64_key" and classified.get("hex64"):
            self.edit_verify_expected_pk.setText(str(classified["hex64"]))
            self.lbl_status.setText("Wczytano klucz BIP-340 (64-hex) z kodu QR.")
        elif kind in ("veritas_receipt", "veritas_uri"):
            fields = classified.get("fields") or {}
            if fields.get("expected_pubkey"):
                self.edit_verify_expected_pk.setText(str(fields["expected_pubkey"]))
            if fields.get("expected_pqc_pubkey"):
                self.edit_verify_expected_pqc_pk.setText(str(fields["expected_pqc_pubkey"]))
                self.chk_req_pqc.setChecked(True)
            if fields.get("expected_verifier_pubkeys"):
                v_raw = fields["expected_verifier_pubkeys"]
                self.edit_verify_verifier_pks.setText(
                    ",".join(v_raw) if isinstance(v_raw, list) else str(v_raw)
                )
            if fields.get("expected_verifier_pqc_pubkeys"):
                vp_raw = fields["expected_verifier_pqc_pubkeys"]
                self.edit_verify_verifier_pqc_pks.setText(
                    ",".join(vp_raw) if isinstance(vp_raw, list) else str(vp_raw)
                )
            self.txt_verify_details.setPlainText(
                f"Zeskanowano QR ({kind}):\n"
                + "\n".join(f"  {k}: {v}" for k, v in fields.items())
            )
            self.lbl_status.setText(f"Wczytano metadane/piny Veritas z kodu QR ({kind}).")
        elif kind == "psbt":
            self.txt_verify_details.setPlainText(
                f"Zeskanowano Air-Gap PSBT ({res.get('collected', 1)}/{res.get('total', 1)} ramek):\n"
                f"{classified.get('psbt', '')}"
            )
            self.lbl_status.setText("Zrekonstruowano Air-Gap PSBT z kodów QR.")
        else:
            self.txt_verify_details.setPlainText(f"Zeskanowano QR (raw):\n{res.get('payload', '')}")
            self.lbl_status.setText("Zeskanowano kod QR (nieznany schemat).")

    def _start_verify(self) -> None:
        bundle_path = self.edit_verify_bundle.text().strip()
        if not bundle_path:
            self.lbl_status.setText("Wybierz plik *.bundle.json do weryfikacji.")
            return
        exp_pk = self.edit_verify_expected_pk.text().strip() or None
        exp_pqc_pk = self.edit_verify_expected_pqc_pk.text().strip() or None
        ver_pks = self.edit_verify_verifier_pks.text().strip() or None
        ver_pqc_pks = self.edit_verify_verifier_pqc_pks.text().strip() or None
        self._run_background(
            "Fail-Closed Verify",
            self.controller.verify_bundle,
            kwargs={
                "bundle_path": bundle_path,
                "content_path": self.edit_verify_content.text().strip() or None,
                "require_signature": self.chk_req_sig.isChecked(),
                "require_envelope_signature": self.chk_req_env.isChecked(),
                "require_canonical_mass": self.chk_req_canon.isChecked(),
                "require_pqc": self.chk_req_pqc.isChecked(),
                "expected_pubkey": exp_pk,
                "expected_pqc_pubkey": exp_pqc_pk,
                "expected_verifier_pubkeys": ver_pks,
                "expected_verifier_pqc_pubkeys": ver_pqc_pks,
                "allow_unpinned_verifiers": not self.chk_verify_fail_closed_unpinned.isChecked(),
                "run_check_v1": self.chk_check_v1.isChecked(),
            },
            on_success=self._render_verify_result,
        )

    def _render_verify_result(self, res: VerifyResult) -> None:
        if res.ok:
            self.lbl_verify_verdict.setText("OK")
            self.lbl_verify_verdict.setStyleSheet(
                "padding:6px 14px; border-radius:6px; background:#1b5e20; color:#e8f5e9; border:1px solid #4caf50;"
            )
        else:
            self.lbl_verify_verdict.setText("FAIL")
            self.lbl_verify_verdict.setStyleSheet(
                "padding:6px 14px; border-radius:6px; background:#7f1d1d; color:#ffebee; border:1px solid #ef5350;"
            )

        meta = [
            f"status_M_E={res.epistemic_mass_status}",
            f"sig_scheme={res.signature_scheme or 'brak'}",
            f"signer={(res.signer_pubkey[:16] + '...') if res.signer_pubkey else 'brak'}",
        ]
        if res.pqc_alg:
            meta.append(f"pqc_alg={res.pqc_alg}")
        if res.pqc_pubkey:
            meta.append(f"pqc={res.pqc_pubkey[:16]}...")
        if res.check_v1_ok is not None:
            meta.append(
                f"CHECK-V1={'OK' if res.check_v1_ok else f'FAIL ({res.check_v1_reason})'}"
            )
        self.lbl_verify_meta.setText("  |  ".join(meta))
        self.verify_mass_card.set_epistemic_mass(res.epistemic_mass)

        lines: List[str] = [
            f"WERDYKT: {res.verdict}",
            f"bundle_digest: {res.bundle_digest or 'brak'}",
        ]
        if res.check_v1_ok is not None:
            lines.append(
                f"CHECK-V1: {'OK' if res.check_v1_ok else f'FAIL — token: {res.check_v1_reason}'}"
            )
        if res.errors:
            lines.append("")
            lines.append("BŁĘDY (fail-closed):")
            lines.extend(f"  - {e}" for e in res.errors)
        if res.warnings:
            lines.append("")
            lines.append("OSTRZEŻENIA:")
            lines.extend(f"  ! {w}" for w in res.warnings)
        if res.notes:
            lines.append("")
            lines.append("NOTATKI:")
            lines.extend(f"  * {n}" for n in res.notes)
        self.txt_verify_details.setPlainText("\n".join(lines))

    # ── E1. Batch & RFC 3161 actions ──────────────────────────────────────────
    def _pick_batch_bundles(self) -> None:
        paths, _ = QFileDialog.getOpenFileNames(self, "Wybierz pliki bundle JSON", "", "JSON (*.json)")
        for p in paths:
            self.list_batch_bundles.addItem(p)

    def _pick_batch_chain(self) -> None:
        path, _ = QFileDialog.getOpenFileName(self, "Wybierz flight_recorder.jsonl", "", "JSONL (*.jsonl);;Wszystkie (*.*)")
        if path:
            self.edit_batch_chain.setText(path)

    def _pick_batch_out(self) -> None:
        path, _ = QFileDialog.getSaveFileName(self, "Zapisz veritas_epoch_batch_v1 JSON", "", "JSON (*.json)")
        if path:
            self.edit_batch_out.setText(path)

    def _pick_verify_batch_file(self) -> None:
        path, _ = QFileDialog.getOpenFileName(self, "Wybierz epoch batch JSON", "", "JSON (*.json)")
        if path:
            self.edit_verify_batch_file.setText(path)

    def _start_build_batch(self, *, overwrite: bool) -> None:
        bundles = [self.list_batch_bundles.item(i).text() for i in range(self.list_batch_bundles.count())]
        chain = self.edit_batch_chain.text().strip() or None
        if not bundles and not chain:
            self.lbl_status.setText("Dodaj co najmniej jeden bundle lub plik flight_recorder.jsonl.")
            return
        self._run_background(
            "Build & Verify Epoch Batch",
            self.controller.create_epoch_batch,
            kwargs={
                "chain_path": chain,
                "bundle_paths": bundles,
                "epoch_label": self.edit_batch_label.text().strip(),
                "require_signatures": self.chk_batch_sig.isChecked(),
                "require_envelope_signature": self.chk_batch_env.isChecked(),
                "require_canonical_mass": self.chk_batch_canon.isChecked(),
                "out_path": self.edit_batch_out.text().strip() or None,
                "overwrite": overwrite,
            },
            on_success=self._render_batch_result,
            on_exists=lambda msg: self._start_build_batch(overwrite=True) if self._confirm_overwrite(msg) else None,
        )

    def _start_verify_batch(self) -> None:
        bpath = self.edit_verify_batch_file.text().strip()
        if not bpath:
            self.lbl_status.setText("Wybierz plik epoch batch JSON do weryfikacji.")
            return
        self._run_background(
            "Verify Epoch Batch",
            self.controller.verify_epoch_batch_file,
            kwargs={
                "batch_path": bpath,
                "expected_leaf_sha256": self.edit_verify_leaf.text().strip() or None,
            },
            on_success=self._render_batch_result,
        )

    def _render_batch_result(self, res: BatchResult) -> None:
        self.edit_ots_digest.setText(res.ots_target_digest_sha256)
        self.edit_op_return.setText(res.op_return_hex)
        if res.verified_ok:
            leaf_note = f" | liść obecny: {res.checked_leaf[:16]}..." if res.checked_leaf else ""
            saved_note = f" | zapisano: {res.batch_path}" if res.batch_path else ""
            self.lbl_batch_status.setStyleSheet("color:#81c784;")
            self.lbl_batch_status.setText(
                f"OK epoch_batch ({res.merkle_spec}) | leaves={res.leaf_count} | "
                f"op_return={res.op_return_bytes} B{leaf_note}{saved_note}"
            )
        else:
            self.lbl_batch_status.setStyleSheet("color:#ef9a9a;")
            self.lbl_batch_status.setText("FAIL epoch_batch: " + "; ".join(res.verify_errors))

    def _pick_rfc_file(self) -> None:
        path, _ = QFileDialog.getOpenFileName(self, "Wybierz plik dla RFC 3161")
        if path:
            self.edit_rfc_file.setText(path)

    def _pick_rfc_tsq(self) -> None:
        path, _ = QFileDialog.getSaveFileName(self, "Wybierz ścieżkę .tsq / .tsr", "", "RFC 3161 (*.tsq *.tsr);;Wszystkie (*.*)")
        if path:
            self.edit_rfc_tsq.setText(path)

    def _start_gen_tsq(self, *, overwrite: bool) -> None:
        fpath = self.edit_rfc_file.text().strip()
        tpath = self.edit_rfc_tsq.text().strip()
        if not fpath or not tpath:
            self.lbl_status.setText("Podaj plik źródłowy oraz docelową ścieżkę .tsq.")
            return
        self._run_background(
            "Generate RFC 3161 .tsq",
            self.controller.generate_rfc3161_request,
            kwargs={"file_path": fpath, "out_tsq_path": tpath, "overwrite": overwrite},
            on_success=self._render_rfc_result,
            on_exists=lambda msg: self._start_gen_tsq(overwrite=True) if self._confirm_overwrite(msg) else None,
        )

    def _start_verify_tsr(self) -> None:
        fpath = self.edit_rfc_file.text().strip()
        tpath = self.edit_rfc_tsq.text().strip()
        if not fpath or not tpath:
            self.lbl_status.setText("Podaj plik źródłowy oraz plik .tsr / .tsq do weryfikacji imprintu.")
            return
        self._run_background(
            "Verify RFC 3161 imprint",
            self.controller.verify_rfc3161_token,
            kwargs={"tsr_path": tpath, "file_path": fpath},
            on_success=self._render_rfc_result,
        )

    def _render_rfc_result(self, res: Rfc3161Result) -> None:
        color = "#81c784" if res.ok else "#ef9a9a"
        self.lbl_rfc_result.setStyleSheet(f"color:{color};")
        self.lbl_rfc_result.setText(
            f"{'OK' if res.ok else 'FAIL'} [{res.action}] sha256={res.file_sha256[:16]}... — {res.note}"
        )

    # ── E2. Chain Auditor actions ─────────────────────────────────────────────
    def _pick_chain_file(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self,
            "Wybierz plik łańcucha / strumienia",
            "",
            "JSONL / JSON (*.jsonl *.json);;Wszystkie (*.*)",
        )
        if path:
            self.edit_chain_path.setText(path)

    def _fill_expected_pubkey_from_active(self) -> None:
        if self._active_key_info is None:
            self.lbl_status.setText("Brak załadowanego klucza w zakładce Keys.")
            return
        self.edit_chain_expected_pk.setText(self._active_key_info.pubkey_xonly)

    def _start_chain_audit(self) -> None:
        cpath = self.edit_chain_path.text().strip()
        if not cpath:
            self.lbl_status.setText("Wybierz plik łańcucha lub strumienia do audytu.")
            return
        chain_kind = self.combo_chain_type.currentData()
        exp_pk = self.edit_chain_expected_pk.text().strip() or None
        if chain_kind == "flight_recorder":
            self._run_background(
                "Audit Flight Recorder",
                self.controller.audit_flight_recorder,
                kwargs={
                    "chain_path": cpath,
                    "require_signatures": self.chk_chain_req_sig.isChecked(),
                    "expected_pubkey": exp_pk,
                },
                on_success=self._render_chain_result,
            )
        elif chain_kind == "veritas_stream_v1":
            exp_pqc = self._active_pqc_key_info.pqc_pubkey if self._active_pqc_key_info is not None else None
            self._run_background(
                "Audit VERITAS-STREAM-V1",
                self.controller.audit_stream_file,
                kwargs={
                    "stream_path": cpath,
                    "require_eos": self.chk_chain_req_eos.isChecked(),
                    "require_pqc": self.chk_chain_req_pqc.isChecked(),
                    "expected_pubkey": exp_pk,
                    "expected_pqc_pubkey": exp_pqc if self.chk_chain_req_pqc.isChecked() else None,
                },
                on_success=self._render_chain_result,
            )
        elif chain_kind == "veritas_equivocation_proof_v1":
            self._run_background(
                "Verify Equivocation Proof",
                self.controller.verify_equivocation_proof_file,
                kwargs={
                    "proof_path": cpath,
                    "require_pqc": self.chk_chain_req_pqc.isChecked(),
                },
                on_success=self._render_chain_result,
            )
        else:
            self._run_background(
                "Audit Trail",
                self.controller.audit_trail_chain,
                kwargs={
                    "log_path": cpath,
                    "require_signatures": self.chk_chain_req_sig.isChecked(),
                    "expected_pubkey": exp_pk,
                    "strict": self.chk_chain_strict.isChecked(),
                },
                on_success=self._render_chain_result,
            )

    def _render_chain_result(self, res: ChainAuditResult) -> None:
        if res.ok:
            self.lbl_chain_verdict.setText("OK")
            self.lbl_chain_verdict.setStyleSheet(
                "padding:5px 12px; border-radius:6px; background:#1b5e20; color:#e8f5e9; border:1px solid #4caf50;"
            )
        else:
            self.lbl_chain_verdict.setText("FAIL")
            self.lbl_chain_verdict.setStyleSheet(
                "padding:5px 12px; border-radius:6px; background:#7f1d1d; color:#ffebee; border:1px solid #ef5350;"
            )
        self.lbl_chain_msg.setText(f"[{res.chain_type}] count={res.count} — {res.message}")

        self.tbl_chain_rows.setRowCount(len(res.preview_rows))
        for r_idx, row in enumerate(res.preview_rows):
            idx_val = str(row.get("index", row.get("sequence", r_idx)))
            kind_val = str(row.get("verifiability", row.get("event_type", "")))
            sig_val = "BIP-340" if row.get("signed") else "unsigned"
            pk_raw = str(row.get("signer_pubkey") or "")
            pk_short = f"{pk_raw[:16]}..." if pk_raw else "—"
            digest_val = str(row.get("rolling_hash", row.get("entry_hash", "")))
            for c_idx, val in enumerate((idx_val, kind_val, sig_val, pk_short, digest_val)):
                self.tbl_chain_rows.setItem(r_idx, c_idx, QtWidgets.QTableWidgetItem(val))

    # ── D. Keys actions ───────────────────────────────────────────────────────
    def _set_active_key(self, info: KeyInfo, privkey_hex: str) -> None:
        self._active_key_info = info
        self._active_privkey_hex = privkey_hex
        self.edit_key_pub.setText(info.pubkey_xonly)
        self.edit_key_type.setText(info.key_type)
        path_desc = info.derivation_path or info.source_path or "CSPRNG (w pamięci)"
        self.edit_key_path.setText(path_desc)
        self.edit_key_priv.setText(privkey_hex)
        self.btn_reveal_priv.setChecked(False)
        self.edit_key_priv.setEchoMode(QLineEdit.Password)

        self.lbl_active_key_badge.setText(
            f"Klucz [{info.key_type}]: {info.pubkey_xonly[:12]}...{info.pubkey_xonly[-6:]}"
        )
        self.lbl_active_key_badge.setStyleSheet(
            "padding:4px 8px; border-radius:4px; background:#123524; color:#a5d6a7; border:1px solid #2e7d32;"
        )

    def _clear_active_key(self) -> None:
        self._active_key_info = None
        self._active_privkey_hex = None
        self.edit_key_pub.clear()
        self.edit_key_type.clear()
        self.edit_key_path.clear()
        self.edit_key_priv.clear()
        self.btn_reveal_priv.setChecked(False)
        self.lbl_active_key_badge.setText("Klucz podpisujący: brak (tryb niepodpisany)")
        self.lbl_active_key_badge.setStyleSheet(
            "padding:4px 8px; border-radius:4px; background:#2b2314; color:#ffd180; border:1px solid #8d6e63;"
        )
        self.lbl_status.setText("Wyczyszczono klucz podpisujący z sesji UI.")

    def _toggle_privkey_visibility(self, checked: bool) -> None:
        self.edit_key_priv.setEchoMode(QLineEdit.Normal if checked else QLineEdit.Password)
        self.btn_reveal_priv.setText("Ukryj" if checked else "Pokaż")

    def _copy_privkey_consciously(self) -> None:
        if not self._active_privkey_hex:
            self.lbl_status.setText("Brak aktywnego klucza prywatnego.")
            return
        ans = QMessageBox.warning(
            self,
            "Kopiowanie klucza prywatnego",
            "Czy na pewno skopiować surowy privkey_hex do schowka systemowego?\n"
            "Pamiętaj, aby po użyciu wyczyścić schowek.",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No,
        )
        if ans == QMessageBox.Yes:
            self._copy_text(self._active_privkey_hex, "privkey_hex")

    def _action_generate_key(self) -> None:
        try:
            info, priv = self.controller.generate_keypair()
            self._set_active_key(info, priv)
            self.lbl_status.setText("Wygenerowano nowy klucz CSPRNG (bip340-untweaked-xonly).")
        except (ValueError, RuntimeError, OSError) as exc:
            QMessageBox.warning(self, "Błąd generowania klucza", str(exc))

    def _action_derive_key(self) -> None:
        seed_hex = self.edit_seed_hex.text().strip()
        if not seed_hex:
            self.lbl_status.setText("Podaj seed hex (>= 16 bajtów / 32 znaki hex).")
            return
        try:
            info, priv = self.controller.derive_keypair(
                seed_hex,
                account=self.spin_account.value(),
                role=int(self.combo_role.currentData()),
                index=self.spin_index.value(),
            )
            self._set_active_key(info, priv)
            self.lbl_status.setText(f"Zderywowano klucz {info.derivation_path} ({info.key_type}).")
        except (ValueError, RuntimeError) as exc:
            QMessageBox.warning(self, "Błąd derywacji klucza", str(exc))

    def _action_load_key(self) -> None:
        path, _ = QFileDialog.getOpenFileName(self, "Wczytaj plik klucza JSON", "", "JSON (*.json)")
        if not path:
            return
        try:
            info, priv = self.controller.load_key_file(path)
            self._set_active_key(info, priv)
            self.lbl_status.setText(f"Wczytano klucz {info.pubkey_xonly[:16]}... z {os.path.basename(path)}.")
        except (OSError, ValueError, RuntimeError) as exc:
            QMessageBox.warning(self, "Odrzucono plik klucza (fail-closed)", str(exc))

    def _action_save_key(self) -> None:
        if self._active_key_info is None or not self._active_privkey_hex:
            self.lbl_status.setText("Najpierw wygeneruj, zderywuj lub wczytaj klucz.")
            return
        path, _ = QFileDialog.getSaveFileName(self, "Zapisz plik klucza (atomowo 0o600)", "", "JSON (*.json)")
        if not path:
            return
        try:
            saved = self.controller.save_key_file(
                self._active_key_info,
                self._active_privkey_hex,
                path,
                overwrite=False,
            )
            self.lbl_status.setText(f"Zapisano klucz atomowo (0o600 na POSIX): {saved}")
        except FileExistsError as exc:
            if self._confirm_overwrite(str(exc)):
                try:
                    saved = self.controller.save_key_file(
                        self._active_key_info,
                        self._active_privkey_hex,
                        path,
                        overwrite=True,
                    )
                    self.lbl_status.setText(f"Nadpisano klucz atomowo (0o600 na POSIX): {saved}")
                except (OSError, ValueError) as inner_exc:
                    QMessageBox.warning(self, "Błąd zapisu klucza", str(inner_exc))
        except (OSError, ValueError) as exc:
            QMessageBox.warning(self, "Błąd zapisu klucza", str(exc))

    def _action_harvest_camera_entropy(self) -> None:
        self._run_background(
            "Camera CMOS Auxiliary Entropy",
            self.controller.harvest_camera_entropy,
            kwargs={"camera_index": 0, "frame_count": 8},
            on_success=self._on_camera_entropy_ready,
        )

    def _on_camera_entropy_ready(self, res: dict) -> None:
        seed_hex = str(res.get("seed_hex") or "")
        if seed_hex:
            self.edit_seed_hex.setText(seed_hex)
            self.lbl_status.setText(
                f"Zebrano pomocniczą entropię CMOS ({res.get('frames_sampled', 0)} klatek, "
                f"~{res.get('estimated_sensor_bits', 0)} b + 64 B CSPRNG -> seed m/8374')."
            )

    def _refresh_pqc_backend_label(self) -> None:
        alg = self.combo_pqc_alg.currentData() or "SLH-DSA-SHA2-128s"
        bname = self.controller.pqc_backend_name(alg=alg)
        self.lbl_pqc_backend.setText(
            f"Backend ({alg}): {bname}" if bname else f"Backend ({alg}): niedostępny"
        )

    # ── PQC FIPS 205 / FIPS 204 Key actions ───────────────────────────────────
    def _set_active_pqc_key(self, info: PqcKeyInfo, pqc_privkey_hex: str) -> None:
        self._active_pqc_key_info = info
        self._active_pqc_privkey_hex = pqc_privkey_hex
        self.edit_pqc_pub.setText(info.pqc_pubkey)
        try:
            fp = self.controller.pqc_pubkey_fingerprint(info.pqc_pubkey, alg=info.algorithm)
        except ValueError:
            fp = ""
        self.edit_pqc_fp.setText(fp)
        idx = self.combo_pqc_alg.findData(info.algorithm)
        if idx >= 0:
            self.combo_pqc_alg.setCurrentIndex(idx)
        self.edit_pqc_priv.setText(pqc_privkey_hex)
        self.btn_reveal_pqc_priv.setChecked(False)
        self.edit_pqc_priv.setEchoMode(QLineEdit.Password)

    def _clear_active_pqc_key(self) -> None:
        self._active_pqc_key_info = None
        self._active_pqc_privkey_hex = None
        self.edit_pqc_pub.clear()
        self.edit_pqc_fp.clear()
        self.edit_pqc_priv.clear()
        self.btn_reveal_pqc_priv.setChecked(False)
        self.lbl_status.setText("Wyczyszczono klucz PQC z sesji UI.")

    def _toggle_pqc_privkey_visibility(self, checked: bool) -> None:
        self.edit_pqc_priv.setEchoMode(QLineEdit.Normal if checked else QLineEdit.Password)
        self.btn_reveal_pqc_priv.setText("Ukryj" if checked else "Pokaż")

    def _action_generate_pqc_key(self) -> None:
        alg = self.combo_pqc_alg.currentData() or "SLH-DSA-SHA2-128s"
        try:
            pub_str, priv_hex = self.controller.generate_pqc_keypair(alg=alg)
            info = PqcKeyInfo(
                pqc_pubkey=pub_str,
                algorithm=alg,
                backend_name=self.controller.pqc_backend_name(alg=alg),
            )
            self._set_active_pqc_key(info, priv_hex)
            self.lbl_status.setText(f"Wygenerowano nowy klucz PQC ({alg}).")
        except (ValueError, RuntimeError, OSError) as exc:
            QMessageBox.warning(self, "Błąd generowania klucza PQC", str(exc))

    def _action_load_pqc_key(self) -> None:
        path, _ = QFileDialog.getOpenFileName(self, "Wczytaj plik klucza PQC JSON", "", "JSON (*.json)")
        if not path:
            return
        try:
            info, priv_hex = self.controller.load_pqc_key_file(path)
            self._set_active_pqc_key(info, priv_hex)
            self.lbl_status.setText(f"Wczytano klucz PQC {info.pqc_pubkey[:16]}... z {os.path.basename(path)}.")
        except (OSError, ValueError, RuntimeError) as exc:
            QMessageBox.warning(self, "Odrzucono plik klucza PQC (fail-closed)", str(exc))

    def _action_save_pqc_key(self) -> None:
        if self._active_pqc_key_info is None or not self._active_pqc_privkey_hex:
            self.lbl_status.setText("Najpierw wygeneruj lub wczytaj klucz PQC SLH-DSA.")
            return
        path, _ = QFileDialog.getSaveFileName(self, "Zapisz plik klucza PQC (atomowo 0o600)", "", "JSON (*.json)")
        if not path:
            return
        try:
            saved = self.controller.save_pqc_key_file(
                self._active_pqc_key_info,
                self._active_pqc_privkey_hex,
                path,
                overwrite=False,
            )
            self.lbl_status.setText(f"Zapisano klucz PQC atomowo (0o600 na POSIX): {saved}")
        except FileExistsError as exc:
            if self._confirm_overwrite(str(exc)):
                try:
                    saved = self.controller.save_pqc_key_file(
                        self._active_pqc_key_info,
                        self._active_pqc_privkey_hex,
                        path,
                        overwrite=True,
                    )
                    self.lbl_status.setText(f"Nadpisano klucz PQC atomowo (0o600 na POSIX): {saved}")
                except (OSError, ValueError) as inner_exc:
                    QMessageBox.warning(self, "Błąd zapisu klucza PQC", str(inner_exc))
        except (OSError, ValueError) as exc:
            QMessageBox.warning(self, "Błąd zapisu klucza PQC", str(exc))


def run_notary_widget(initial_path: Optional[str] = None, *, compact: bool = False) -> int:
    """Create or reuse a QApplication and launch `NotaryWidget`."""
    app = QApplication.instance()
    owns_app = app is None
    if app is None:
        app = QApplication(sys.argv)

    widget = NotaryWidget(compact=compact)
    if initial_path:
        widget.route_path(initial_path)
    widget.show()

    if owns_app:
        return int(app.exec_() if hasattr(app, "exec_") else app.exec())
    return 0
