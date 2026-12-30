# -*- coding: utf-8 -*-
"""Thin PyQt5 dialog for Accountable Domain Model Packager & Pre-Launch Gate.

License: Apache-2.0 (see LICENSE and NOTICE).

Purity guarantees (matching `test_notary_widget.py` AST guards):
  - Zero `hashlib`, `embit`, `ecdsa`, `secp256k1`, or raw `json.load`/`json.loads`.
  - Parses runtime context strictly via `veritas_lite._json_strict.strict_json_loads`.
"""
from __future__ import annotations

import json
import os
from typing import Any, Dict, Optional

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
    QtWidgets,
    create_font,
)
from veritas_lite._json_strict import strict_json_loads

from veritas_desktop.ai.domain_model_pack import DOMAIN_MODEL_ACCOUNTABILITY_NOTICE

from .controller import NotaryController, PqcKeyInfo
from .workers import TaskWorker


class DomainModelPackDialog(QDialog):
    """Dwuzakładkowy kreator paczki modelu domenowego (`GGUF`/`LoRA`/`prompt`) i Bramki Uruchomienia."""

    def __init__(
        self,
        controller: NotaryController,
        *,
        privkey_hex: Optional[str] = None,
        pubkey_xonly: Optional[str] = None,
        pqc_privkey_hex: Optional[str] = None,
        pqc_key_info: Optional[PqcKeyInfo] = None,
        parent=None,
    ) -> None:
        super().__init__(parent)
        self.controller = controller
        self._privkey_hex = privkey_hex
        self._pubkey_xonly = pubkey_xonly
        self._pqc_privkey_hex = pqc_privkey_hex
        self._pqc_key_info = pqc_key_info
        self._worker: Optional[TaskWorker] = None
        self.pack_result = None
        self.gate_result = None

        self.setWindowTitle("Veritas — Model Domenowy (Packager & Pre-Launch Accountability Gate)")
        self.resize(760, 610)
        self._mono = create_font("Consolas", 9.5)

        root = QVBoxLayout(self)
        root.setSpacing(8)

        lbl_notice = QLabel(DOMAIN_MODEL_ACCOUNTABILITY_NOTICE, self)
        lbl_notice.setWordWrap(True)
        lbl_notice.setStyleSheet(
            "color:#ffe082; background:#302712; border-left:3px solid #f9a825; padding:6px 8px; font-size:11px;"
        )
        root.addWidget(lbl_notice)

        self.tabs = QTabWidget(self)
        self.tabs.addTab(self._build_packager_tab(), "1. Pakuj Model Domenowy (Packager)")
        self.tabs.addTab(self._build_gate_tab(), "2. Bramka Uruchomienia (Pre-Launch Gate)")
        root.addWidget(self.tabs, 1)

        bottom = QHBoxLayout()
        self.lbl_status = QLabel("Gotowy.", self)
        self.lbl_status.setFont(self._mono)
        btn_close = QPushButton("Zamknij", self)
        btn_close.clicked.connect(self.accept)
        bottom.addWidget(self.lbl_status, 1)
        bottom.addWidget(btn_close)
        root.addLayout(bottom)

    def _build_packager_tab(self) -> QWidget:
        page = QWidget(self)
        layout = QVBoxLayout(page)
        layout.setSpacing(6)

        grid = QGridLayout()
        self.combo_domain = QComboBox(page)
        for key, meta in self.controller.domain_model_templates().items():
            self.combo_domain.addItem(str(meta.get("label", key)), key)

        self.edit_model_dir = QLineEdit(page)
        self.edit_model_dir.setPlaceholderText("Katalog z wagami (.gguf/.safetensors/LoRA), tokenizerem i system_prompt...")
        btn_mdir = QPushButton("Katalog modelu...", page)
        btn_mdir.clicked.connect(self._pick_model_dir)

        self.edit_pack_out_dir = QLineEdit(page)
        self.edit_pack_out_dir.setPlaceholderText("Katalog wyjściowy na *.domain_pack.json / manifest / bundle / capability...")
        btn_odir = QPushButton("Wyjście...", page)
        btn_odir.clicked.connect(self._pick_out_dir)

        self.edit_model_name = QLineEdit("veritas-domain-agent", page)
        self.edit_model_ver = QLineEdit("1.0.0", page)
        self.edit_party = QLineEdit("Operator / Zespół Domenowy", page)

        self.spin_expiry = QtWidgets.QSpinBox(page)
        self.spin_expiry.setRange(0, 10_000_000)
        self.spin_expiry.setValue(0)
        self.spin_expiry.setSpecialValueText("Brak limitu bloku")

        self.spin_uses = QtWidgets.QSpinBox(page)
        self.spin_uses.setRange(1, 100_000)
        self.spin_uses.setValue(10)

        self.edit_reviewers = QLineEdit(page)
        self.edit_reviewers.setFont(self._mono)
        self.edit_reviewers.setPlaceholderText("Opcjonalnie klucze recenzentów kworum (64-hex po przecinku)...")

        grid.addWidget(QLabel("Szablon domeny:", page), 0, 0)
        grid.addWidget(self.combo_domain, 0, 1, 1, 3)
        grid.addWidget(QLabel("Katalog modelu:", page), 1, 0)
        grid.addWidget(self.edit_model_dir, 1, 1, 1, 2)
        grid.addWidget(btn_mdir, 1, 3)
        grid.addWidget(QLabel("Katalog wyjściowy:", page), 2, 0)
        grid.addWidget(self.edit_pack_out_dir, 2, 1, 1, 2)
        grid.addWidget(btn_odir, 2, 3)
        grid.addWidget(QLabel("Nazwa modelu:", page), 3, 0)
        grid.addWidget(self.edit_model_name, 3, 1)
        grid.addWidget(QLabel("Wersja:", page), 3, 2)
        grid.addWidget(self.edit_model_ver, 3, 3)
        grid.addWidget(QLabel("Podmiot odpowiedzialny:", page), 4, 0)
        grid.addWidget(self.edit_party, 4, 1, 1, 3)
        grid.addWidget(QLabel("Wygasa po bloku:", page), 5, 0)
        grid.addWidget(self.spin_expiry, 5, 1)
        grid.addWidget(QLabel("Limit uruchomień:", page), 5, 2)
        grid.addWidget(self.spin_uses, 5, 3)
        grid.addWidget(QLabel("Kworum recenzentów:", page), 6, 0)
        grid.addWidget(self.edit_reviewers, 6, 1, 1, 3)
        layout.addLayout(grid)

        opts = QHBoxLayout()
        self.chk_pack_pqc = QCheckBox("Podpis hybrydowy v2 (PQC)", page)
        self.chk_pack_pqc.setChecked(bool(self._pqc_privkey_hex))
        self.chk_pack_pqc.setEnabled(bool(self._pqc_privkey_hex))
        self.chk_pack_mast = QCheckBox("Dołącz Taproot MAST (Fidelity Bond 0 B on-chain)", page)
        self.chk_pack_mast.setChecked(True)
        self.chk_pack_receipt = QCheckBox("Eksportuj Human Receipt (.md)", page)
        self.chk_pack_receipt.setChecked(True)
        self.btn_run_pack = QPushButton("Zamroź i Wystaw Paczkę Odpowiedzialności", page)
        self.btn_run_pack.clicked.connect(self._start_package)
        for w in (self.chk_pack_pqc, self.chk_pack_mast, self.chk_pack_receipt):
            opts.addWidget(w)
        opts.addStretch(1)
        opts.addWidget(self.btn_run_pack)
        layout.addLayout(opts)

        self.txt_pack_out = QTextEdit(page)
        self.txt_pack_out.setReadOnly(True)
        self.txt_pack_out.setFont(self._mono)
        layout.addWidget(self.txt_pack_out, 1)
        return page

    def _build_gate_tab(self) -> QWidget:
        page = QWidget(self)
        layout = QVBoxLayout(page)
        layout.setSpacing(6)

        grid = QGridLayout()
        self.edit_gate_pack = QLineEdit(page)
        self.edit_gate_pack.setPlaceholderText("Ścieżka do *.domain_pack.json...")
        btn_gp = QPushButton("Paczka...", page)
        btn_gp.clicked.connect(self._pick_gate_pack)

        self.edit_gate_mdir = QLineEdit(page)
        self.edit_gate_mdir.setPlaceholderText("Katalog żywego modelu do re-hashowania przed uruchomieniem...")
        btn_gm = QPushButton("Katalog...", page)
        btn_gm.clicked.connect(self._pick_gate_mdir)

        self.edit_gate_fr = QLineEdit(page)
        self.edit_gate_fr.setPlaceholderText("Opcjonalnie flight_recorder.jsonl do wpisu przed uruchomieniem...")
        btn_gfr = QPushButton("Flight Recorder...", page)
        btn_gfr.clicked.connect(self._pick_gate_fr)

        self.edit_gate_pin = QLineEdit(self._pubkey_xonly or "", page)
        self.edit_gate_pin.setFont(self._mono)
        self.edit_gate_pin.setPlaceholderText("Opcjonalny pin klucza wystawcy (64-hex BIP-340)...")

        grid.addWidget(QLabel("Paczka *.domain_pack.json:", page), 0, 0)
        grid.addWidget(self.edit_gate_pack, 0, 1)
        grid.addWidget(btn_gp, 0, 2)
        grid.addWidget(QLabel("Katalog żywego modelu:", page), 1, 0)
        grid.addWidget(self.edit_gate_mdir, 1, 1)
        grid.addWidget(btn_gm, 1, 2)
        grid.addWidget(QLabel("Flight Recorder (.jsonl):", page), 2, 0)
        grid.addWidget(self.edit_gate_fr, 2, 1)
        grid.addWidget(btn_gfr, 2, 2)
        grid.addWidget(QLabel("Pin wystawcy BIP-340:", page), 3, 0)
        grid.addWidget(self.edit_gate_pin, 3, 1, 1, 2)
        layout.addLayout(grid)

        self.txt_gate_ctx = QTextEdit(page)
        self.txt_gate_ctx.setFont(self._mono)
        self.txt_gate_ctx.setMaximumHeight(85)
        self.txt_gate_ctx.setPlainText(json.dumps({"current_height": 910000, "amount_sats": 10000}, indent=2))
        layout.addWidget(QLabel("Kontekst uruchomienia JSON (current_height, amount_sats, verified_co_signers, isolated_peers):", page))
        layout.addWidget(self.txt_gate_ctx)

        row = QHBoxLayout()
        self.chk_gate_req_pqc = QCheckBox("Require PQC (v2)", page)
        self.btn_run_gate = QPushButton("Zweryfikuj i Uzbrój Model (Fail-Closed)", page)
        self.btn_run_gate.clicked.connect(self._start_gate)
        row.addWidget(self.chk_gate_req_pqc)
        row.addStretch(1)
        row.addWidget(self.btn_run_gate)
        layout.addLayout(row)

        self.txt_gate_out = QTextEdit(page)
        self.txt_gate_out.setReadOnly(True)
        self.txt_gate_out.setFont(self._mono)
        layout.addWidget(self.txt_gate_out, 1)
        return page

    # ── Pickers ───────────────────────────────────────────────────────────────
    def _pick_model_dir(self) -> None:
        d = QFileDialog.getExistingDirectory(self, "Wybierz katalog modelu domenowego")
        if d:
            self.edit_model_dir.setText(d)
            if not self.edit_gate_mdir.text().strip():
                self.edit_gate_mdir.setText(d)

    def _pick_out_dir(self) -> None:
        d = QFileDialog.getExistingDirectory(self, "Wybierz katalog wyjściowy dla paczki")
        if d:
            self.edit_pack_out_dir.setText(d)

    def _pick_gate_pack(self) -> None:
        p, _ = QFileDialog.getOpenFileName(self, "Wybierz *.domain_pack.json", "", "JSON (*.json)")
        if p:
            self.edit_gate_pack.setText(p)

    def _pick_gate_mdir(self) -> None:
        d = QFileDialog.getExistingDirectory(self, "Wybierz katalog żywego modelu")
        if d:
            self.edit_gate_mdir.setText(d)

    def _pick_gate_fr(self) -> None:
        p, _ = QFileDialog.getSaveFileName(self, "Plik Flight Recorder JSONL", "", "JSONL (*.jsonl)")
        if p:
            self.edit_gate_fr.setText(p)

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

    def _start_package(self) -> None:
        if not self._privkey_hex:
            QMessageBox.warning(self, "Brak klucza", "Wczytaj lub wygeneruj klucz BIP-340 w zakładce Keys.")
            return
        mdir = self.edit_model_dir.text().strip()
        odir = self.edit_pack_out_dir.text().strip()
        if not mdir or not odir:
            self.lbl_status.setText("Podaj katalog modelu i katalog wyjściowy.")
            return
        rev_raw = [x.strip() for x in self.edit_reviewers.text().split(",") if x.strip()]
        use_pqc = self.chk_pack_pqc.isChecked() and bool(self._pqc_privkey_hex)
        exp_h = self.spin_expiry.value() or None
        self._run_bg(
            "Pakowanie Modelu Domenowego",
            self.controller.package_domain_model,
            {
                "model_dir": mdir,
                "output_dir": odir,
                "domain": self.combo_domain.currentData() or "local_gguf_lora",
                "model_name": self.edit_model_name.text().strip(),
                "model_version": self.edit_model_ver.text().strip(),
                "accountable_party": self.edit_party.text().strip(),
                "privkey_hex": self._privkey_hex,
                "expires_at_height": exp_h,
                "max_uses": self.spin_uses.value(),
                "reviewer_pubkeys": rev_raw or None,
                "pqc_privkey_hex": self._pqc_privkey_hex if use_pqc else None,
                "pqc_pubkey": self._pqc_key_info.pqc_pubkey if (use_pqc and self._pqc_key_info) else None,
                "pqc_alg": self._pqc_key_info.algorithm if (use_pqc and self._pqc_key_info) else None,
                "attach_taproot_mast": self.chk_pack_mast.isChecked(),
                "export_receipt": self.chk_pack_receipt.isChecked(),
                "overwrite": True,
            },
            self._on_packaged,
        )

    def _on_packaged(self, res) -> None:
        self.pack_result = res
        self.edit_gate_pack.setText(res.pack_path)
        self.txt_pack_out.setPlainText(
            f"OK — Wystawiono Paczkę Odpowiedzialności Modelu ({res.domain})\n"
            f"Model           : {res.model_name} v{res.model_version}\n"
            f"Podmiot         : {res.accountable_party}\n"
            f"domain_pack     : {res.pack_path}\n"
            f"manifest_root   : {res.model_manifest_root} ({res.file_count} plików, {res.total_bytes} B)\n"
            f"bundle_digest   : {res.bundle_digest}\n"
            f"capability_id   : {res.capability_id}\n"
            f"Taproot MAST Q  : {res.taproot_output_pubkey_hex or 'brak'}\n"
            f"Inwentarz       : {json.dumps(res.inventory, ensure_ascii=False)}\n"
        )

    def _start_gate(self) -> None:
        ppath = self.edit_gate_pack.text().strip()
        mdir = self.edit_gate_mdir.text().strip()
        if not ppath or not mdir:
            self.lbl_status.setText("Podaj plik *.domain_pack.json i katalog żywego modelu.")
            return
        try:
            ctx = strict_json_loads(self.txt_gate_ctx.toPlainText())
        except Exception as exc:
            QMessageBox.warning(self, "Błędny JSON kontekstu", str(exc))
            return
        pin = self.edit_gate_pin.text().strip()
        fr = self.edit_gate_fr.text().strip() or None
        self._run_bg(
            "Pre-Launch Accountability Gate",
            self.controller.verify_and_arm_domain_model,
            {
                "pack_path": ppath,
                "model_dir": mdir,
                "context": ctx,
                "require_pqc": self.chk_gate_req_pqc.isChecked(),
                "trusted_publisher_pubkeys": [pin] if pin else None,
                "flight_recorder_path": fr,
                "launcher_privkey_hex": self._privkey_hex,
            },
            self._on_gated,
        )

    def _on_gated(self, res) -> None:
        self.gate_result = res
        lines = [
            f"WERDYKT BRAMKI: {'ARMED / UZBROJONY (OK)' if res.armed else 'BLOCKED (FAIL-CLOSED)'}",
            f"Model          : {res.model_name} v{res.model_version} [{res.domain}]",
            f"manifest_root  : {res.model_manifest_root}",
            f"bundle_digest  : {res.bundle_digest}",
            f"Flight Recorder: {'ZAPISANO' if res.flight_recorder_logged else 'pominięto'}",
        ]
        if res.taproot_output_pubkey_hex:
            lines.append(f"Taproot MAST Q : {res.taproot_output_pubkey_hex}")
        if res.errors:
            lines.append("BŁĘDY: " + "; ".join(res.errors))
        if res.predicate_trace:
            lines.append("ŚLAD PREDYKATU:")
            lines.extend(f"  * {step}" for step in res.predicate_trace)
        self.txt_gate_out.setPlainText("\n".join(lines))

    def closeEvent(self, event) -> None:  # noqa: N802
        if self._worker is not None and self._worker.isRunning():
            self._worker.request_cancel()
            self._worker.wait(1500)
        super().closeEvent(event)
