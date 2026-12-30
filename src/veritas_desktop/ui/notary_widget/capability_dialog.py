# -*- coding: utf-8 -*-
"""Thin PyQt5 dialog for Executable Signatures (`veritas_capability_v1`, BIP-340 Adaptor, BIP-341 MAST).

License: Apache-2.0 (see LICENSE and NOTICE).

Purity guarantees (matching `test_notary_widget.py` AST guards):
  - Zero `hashlib`, `embit`, `ecdsa`, `secp256k1`, or raw `json.load`/`json.loads`.
  - Parses user JSON strictly via `veritas_lite._json_strict.strict_json_loads`.
"""
from __future__ import annotations

import json
import os
from typing import Any, Dict, Optional

from qt_compat import (
    QCheckBox,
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

from veritas_desktop.signing.adaptor_schnorr import ADAPTOR_EPISTEMIC_NOTICE
from veritas_desktop.signing.executable_capability import CAPABILITY_EPISTEMIC_NOTICE

from .controller import NotaryController, PqcKeyInfo


class ExecutableSignatureDialog(QDialog):
    """3-zakładkowe narzędzie podpisów wykonalnych (Capability DSL / BIP-340 Adaptor / Taproot MAST)."""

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
        self._last_capability: Optional[Dict[str, Any]] = None
        self._last_presig: Optional[Dict[str, Any]] = None
        self._last_mast: Optional[Dict[str, Any]] = None

        self.setWindowTitle("Veritas — Podpisy Wykonalne (Capability / BIP-340 Adaptor / Taproot MAST)")
        self.resize(740, 590)
        self._mono = create_font("Consolas", 9.5)

        root = QVBoxLayout(self)
        root.setSpacing(8)

        self.tabs = QTabWidget(self)
        self.tabs.addTab(self._build_capability_tab(), "1. Capability DSL (v1)")
        self.tabs.addTab(self._build_adaptor_tab(), "2. BIP-340 Adaptor")
        self.tabs.addTab(self._build_mast_tab(), "3. Taproot MAST (BIP-341)")
        root.addWidget(self.tabs, 1)

        bottom = QHBoxLayout()
        self.lbl_status = QLabel("Gotowy (wszystkie predykaty są deterministyczne i nie-Turingowskie).", self)
        self.lbl_status.setFont(self._mono)
        btn_close = QPushButton("Zamknij", self)
        btn_close.clicked.connect(self.accept)
        bottom.addWidget(self.lbl_status, 1)
        bottom.addWidget(btn_close)
        root.addLayout(bottom)

    def _build_capability_tab(self) -> QWidget:
        page = QWidget(self)
        layout = QVBoxLayout(page)
        layout.setSpacing(6)

        lbl = QLabel(CAPABILITY_EPISTEMIC_NOTICE, page)
        lbl.setWordWrap(True)
        lbl.setStyleSheet(
            "color:#b3e5fc; background:#122636; border-left:3px solid #29b6f6; padding:5px 8px; font-size:11px;"
        )
        layout.addWidget(lbl)

        grid = QGridLayout()
        self.edit_cap_action = QLineEdit("tool:deploy_release", page)
        self.edit_cap_intent = QLineEdit(
            "Autoryzuj wdrożenie wyłącznie gdy kwota <= 50000 sats i wysokość bloku mieści się w oknie",
            page,
        )
        self.spin_cap_expiry = QtWidgets.QSpinBox(page)
        self.spin_cap_expiry.setRange(0, 10_000_000)
        self.spin_cap_expiry.setValue(950000)
        self.spin_cap_uses = QtWidgets.QSpinBox(page)
        self.spin_cap_uses.setRange(1, 100)
        self.spin_cap_uses.setValue(1)

        grid.addWidget(QLabel("Akcja:", page), 0, 0)
        grid.addWidget(self.edit_cap_action, 0, 1, 1, 3)
        grid.addWidget(QLabel("Znaczenie (intent):", page), 1, 0)
        grid.addWidget(self.edit_cap_intent, 1, 1, 1, 3)
        grid.addWidget(QLabel("Wygasa po bloku:", page), 2, 0)
        grid.addWidget(self.spin_cap_expiry, 2, 1)
        grid.addWidget(QLabel("Limit użyć (anti-replay):", page), 2, 2)
        grid.addWidget(self.spin_cap_uses, 2, 3)
        layout.addLayout(grid)

        self.txt_cap_predicate = QTextEdit(page)
        self.txt_cap_predicate.setFont(self._mono)
        self.txt_cap_predicate.setMaximumHeight(110)
        self.txt_cap_predicate.setPlainText(
            json.dumps(
                {
                    "op": "and",
                    "args": [
                        {"op": "lte", "field": "amount_sats", "value": 50000},
                        {"op": "height_between", "min_height": 900000, "max_height": 950000},
                    ],
                },
                indent=2,
            )
        )
        layout.addWidget(QLabel("Predykat DSL (JSON — zero eval, deterministyczny AST):", page))
        layout.addWidget(self.txt_cap_predicate)

        self.txt_cap_context = QTextEdit(page)
        self.txt_cap_context.setFont(self._mono)
        self.txt_cap_context.setMaximumHeight(75)
        self.txt_cap_context.setPlainText(
            json.dumps({"amount_sats": 12000, "current_height": 910000}, indent=2)
        )
        layout.addWidget(QLabel("Kontekst uruchomienia (JSON):", page))
        layout.addWidget(self.txt_cap_context)

        opts = QHBoxLayout()
        self.chk_cap_pqc = QCheckBox("Podpis hybrydowy v2 (PQC)", page)
        self.chk_cap_pqc.setChecked(bool(self._pqc_privkey_hex))
        self.chk_cap_pqc.setEnabled(bool(self._pqc_privkey_hex))
        self.chk_cap_bind_l1 = QCheckBox("Dołącz aktywny Adaptor / MAST z zakładek 2–3", page)
        btn_issue = QPushButton("Wystaw i podpisz Mandat", page)
        btn_issue.clicked.connect(self._action_issue_capability)
        btn_exec = QPushButton("Zweryfikuj i Wykonaj (Fail-Closed)", page)
        btn_exec.clicked.connect(self._action_execute_capability)
        btn_save = QPushButton("Zapisz JSON...", page)
        btn_save.clicked.connect(self._action_save_capability)
        opts.addWidget(self.chk_cap_pqc)
        opts.addWidget(self.chk_cap_bind_l1)
        opts.addStretch(1)
        opts.addWidget(btn_issue)
        opts.addWidget(btn_exec)
        opts.addWidget(btn_save)
        layout.addLayout(opts)

        self.txt_cap_out = QTextEdit(page)
        self.txt_cap_out.setReadOnly(True)
        self.txt_cap_out.setFont(self._mono)
        layout.addWidget(self.txt_cap_out, 1)
        return page

    def _build_adaptor_tab(self) -> QWidget:
        page = QWidget(self)
        layout = QVBoxLayout(page)
        layout.setSpacing(6)

        lbl = QLabel(ADAPTOR_EPISTEMIC_NOTICE, page)
        lbl.setWordWrap(True)
        lbl.setStyleSheet(
            "color:#ffe082; background:#302712; border-left:3px solid #f9a825; padding:5px 8px; font-size:11px;"
        )
        layout.addWidget(lbl)

        grid = QGridLayout()
        self.edit_adp_msg = QLineEdit("veritas/bond-slashing/epoch-01", page)
        self.edit_adp_secret = QLineEdit(page)
        self.edit_adp_secret.setFont(self._mono)
        self.edit_adp_secret.setEchoMode(QLineEdit.Password)
        self.edit_adp_secret.setPlaceholderText("Sekret świadka t (32 B hex — maskowany)")
        self.edit_adp_point = QLineEdit(page)
        self.edit_adp_point.setFont(self._mono)
        self.edit_adp_point.setPlaceholderText("Publiczny punkt warunku T = t*G (33 B compressed hex)")

        grid.addWidget(QLabel("Wiadomość / zobowiązanie:", page), 0, 0)
        grid.addWidget(self.edit_adp_msg, 0, 1)
        grid.addWidget(QLabel("Sekret świadka t:", page), 1, 0)
        grid.addWidget(self.edit_adp_secret, 1, 1)
        grid.addWidget(QLabel("Punkt warunku T = t*G:", page), 2, 0)
        grid.addWidget(self.edit_adp_point, 2, 1)
        layout.addLayout(grid)

        btns = QHBoxLayout()
        btn_gen_w = QPushButton("1. Generuj parę (t, T)", page)
        btn_gen_w.clicked.connect(self._action_gen_adaptor_witness)
        btn_presign = QPushButton("2. Utwórz Przed-Podpis (Pre-Sign)", page)
        btn_presign.clicked.connect(self._action_create_presig)
        btn_adapt = QPushButton("3. Adaptuj (s = s~ + t) i Ekstrahuj t", page)
        btn_adapt.clicked.connect(self._action_adapt_and_extract)
        for b in (btn_gen_w, btn_presign, btn_adapt):
            btns.addWidget(b)
        btns.addStretch(1)
        layout.addLayout(btns)

        self.txt_adp_out = QTextEdit(page)
        self.txt_adp_out.setReadOnly(True)
        self.txt_adp_out.setFont(self._mono)
        layout.addWidget(self.txt_adp_out, 1)
        return page

    def _build_mast_tab(self) -> QWidget:
        page = QWidget(self)
        layout = QVBoxLayout(page)
        layout.setSpacing(6)

        grid = QGridLayout()
        self.edit_mast_internal_pk = QLineEdit(self._pubkey_xonly or "", page)
        self.edit_mast_internal_pk.setFont(self._mono)
        self.edit_mast_internal_pk.setPlaceholderText("Klucz wewnętrzny BIP-340 (64-hex x-only)")
        self.spin_mast_csv = QtWidgets.QSpinBox(page)
        self.spin_mast_csv.setRange(1, 65535)
        self.spin_mast_csv.setValue(144)
        self.edit_mast_hashlock = QLineEdit("a" * 64, page)
        self.edit_mast_hashlock.setFont(self._mono)

        grid.addWidget(QLabel("Internal Pubkey (P_x):", page), 0, 0)
        grid.addWidget(self.edit_mast_internal_pk, 0, 1)
        grid.addWidget(QLabel("Timeout CSV (bloki):", page), 1, 0)
        grid.addWidget(self.spin_mast_csv, 1, 1)
        grid.addWidget(QLabel("Hashlock SHA-256 (klauzula sporu):", page), 2, 0)
        grid.addWidget(self.edit_mast_hashlock, 2, 1)
        layout.addLayout(grid)

        btn_build_mast = QPushButton("Kompiluj i zweryfikuj drzewo Taproot MAST (0 B on-chain)", page)
        btn_build_mast.clicked.connect(self._action_build_mast)
        layout.addWidget(btn_build_mast)

        self.txt_mast_out = QTextEdit(page)
        self.txt_mast_out.setReadOnly(True)
        self.txt_mast_out.setFont(self._mono)
        layout.addWidget(self.txt_mast_out, 1)
        return page

    # ── Actions ───────────────────────────────────────────────────────────────
    def _action_gen_adaptor_witness(self) -> None:
        t_hex, pt_hex = self.controller.generate_adaptor_witness()
        self.edit_adp_secret.setText(t_hex)
        self.edit_adp_point.setText(pt_hex)
        self.lbl_status.setText("Wygenerowano parę świadka adaptorowego (t, T = t*G).")

    def _action_create_presig(self) -> None:
        if not self._privkey_hex:
            QMessageBox.warning(self, "Brak klucza", "Wczytaj lub wygeneruj klucz BIP-340 w zakładce Keys.")
            return
        try:
            ps = self.controller.create_adaptor_presignature(
                self._privkey_hex,
                self.edit_adp_msg.text(),
                self.edit_adp_point.text(),
            )
            self._last_presig = ps
            self.txt_adp_out.setPlainText(json.dumps(ps, indent=2))
            self.lbl_status.setText("Utworzono i zweryfikowano przed-podpis BIP-340 (even-Y R+T).")
        except (ValueError, RuntimeError) as exc:
            QMessageBox.warning(self, "Błąd Adaptor Pre-Sign", str(exc))

    def _action_adapt_and_extract(self) -> None:
        if not self._last_presig:
            self.lbl_status.setText("Najpierw utwórz przed-podpis (krok 2).")
            return
        try:
            res = self.controller.adapt_and_extract_presignature(
                self._last_presig,
                self.edit_adp_secret.text(),
                message_utf8=self.edit_adp_msg.text(),
            )
            self.txt_adp_out.setPlainText(
                "OK — Podpis BIP-340 zweryfikowany przez libsecp256k1 + atomowo wyekstrahowano t!\n"
                + json.dumps(res, indent=2)
            )
            self.lbl_status.setText("Adaptacja BIP-340 i ekstrakcja sekretu t ZGODNE.")
        except (ValueError, RuntimeError) as exc:
            QMessageBox.warning(self, "Błąd Adaptacji", str(exc))

    def _action_build_mast(self) -> None:
        pk = self.edit_mast_internal_pk.text().strip()
        if not pk:
            QMessageBox.warning(self, "Brak klucza", "Podaj 64-hex internal pubkey (lub wygeneruj klucz w Keys).")
            return
        try:
            clauses = [
                {"name": "cooperative_execute", "pubkey_xonly": pk},
                {"name": "timeout_refund", "pubkey_xonly": pk, "csv_delay_blocks": self.spin_mast_csv.value()},
                {"name": "dispute_hashlock_slash", "pubkey_xonly": pk, "hashlock_sha256": self.edit_mast_hashlock.text().strip()},
            ]
            mast = self.controller.build_taproot_policy_mast(pk, clauses)
            self._last_mast = mast
            self.txt_mast_out.setPlainText(
                f"OK — BIP-341 Taproot MAST zweryfikowany (0 B on-chain w ścieżce key-path)\n"
                f"Output Key Q : {mast['output_pubkey_xonly_hex']} (parity={mast['output_parity']})\n"
                f"Merkle Root  : {mast['merkle_root_hex']}\n\n"
                + json.dumps(mast, indent=2)
            )
            self.lbl_status.setText("Skompilowano i zweryfikowano BIP-341 Taproot MAST (3 klauzule).")
        except (ValueError, RuntimeError) as exc:
            QMessageBox.warning(self, "Błąd Taproot MAST", str(exc))

    def _action_issue_capability(self) -> None:
        if not self._privkey_hex:
            QMessageBox.warning(self, "Brak klucza", "Wczytaj lub wygeneruj klucz BIP-340 w zakładce Keys.")
            return
        try:
            pred = strict_json_loads(self.txt_cap_predicate.toPlainText())
            use_pqc = self.chk_cap_pqc.isChecked() and bool(self._pqc_privkey_hex)
            bind_l1 = self.chk_cap_bind_l1.isChecked()
            cap = self.controller.issue_executable_capability(
                action=self.edit_cap_action.text().strip(),
                intent=self.edit_cap_intent.text().strip(),
                predicate=pred,
                privkey_hex=self._privkey_hex,
                expires_at_height=self.spin_cap_expiry.value() or None,
                max_uses=self.spin_cap_uses.value(),
                pqc_privkey_hex=self._pqc_privkey_hex if use_pqc else None,
                pqc_pubkey=self._pqc_key_info.pqc_pubkey if (use_pqc and self._pqc_key_info) else None,
                pqc_alg=self._pqc_key_info.algorithm if (use_pqc and self._pqc_key_info) else None,
                adaptor_presig_dict=self._last_presig if bind_l1 else None,
                taproot_mast_dict=self._last_mast if bind_l1 else None,
            )
            self._last_capability = cap
            self.txt_cap_out.setPlainText(json.dumps(cap, indent=2, ensure_ascii=False))
            self.lbl_status.setText(f"Wystawiono podpisany mandat {cap['capability_id']} ({cap['signature']['scheme']}).")
        except (ValueError, RuntimeError) as exc:
            QMessageBox.warning(self, "Błąd Mandatu", str(exc))

    def _action_execute_capability(self) -> None:
        if not self._last_capability:
            self.lbl_status.setText("Najpierw wystaw podpisany mandat.")
            return
        try:
            ctx = strict_json_loads(self.txt_cap_context.toPlainText())
            res = self.controller.verify_and_execute_capability(
                self._last_capability,
                expected_action=self.edit_cap_action.text().strip(),
                context=ctx,
                witness_adaptor_secret_hex=self.edit_adp_secret.text().strip() or None,
            )
            lines = [
                f"WERDYKT WYKONANIA: {'EXECUTED (OK)' if res.executed else 'BLOCKED (FAIL-CLOSED)'}",
                f"capability_digest : {res.capability_digest}",
                f"użycie            : {res.use_number}",
            ]
            if res.completed_adaptor_sig_hex:
                lines.append(f"adaptor_bip340_sig: {res.completed_adaptor_sig_hex}")
            if res.taproot_output_pubkey_hex:
                lines.append(f"taproot_output_Q  : {res.taproot_output_pubkey_hex}")
            if res.errors:
                lines.append("BŁĘDY: " + "; ".join(res.errors))
            if res.predicate_trace:
                lines.append("ŚLAD PREDYKATU:")
                lines.extend(f"  * {step}" for step in res.predicate_trace)
            self.txt_cap_out.setPlainText("\n".join(lines))
            self.lbl_status.setText("Wykonano mandat." if res.executed else "Zablokowano wykonanie (fail-closed).")
        except (ValueError, RuntimeError) as exc:
            QMessageBox.warning(self, "Błąd Wykonania", str(exc))

    def _action_save_capability(self) -> None:
        if not self._last_capability:
            self.lbl_status.setText("Najpierw wystaw podpisany mandat.")
            return
        path, _ = QFileDialog.getSaveFileName(self, "Zapisz veritas_capability_v1 JSON", "", "JSON (*.json)")
        if not path:
            return
        try:
            from .controller import _atomic_write_json
            from pathlib import Path

            saved = _atomic_write_json(Path(path), self._last_capability, overwrite=os.path.exists(path))
            self.lbl_status.setText(f"Zapisano mandat: {saved}")
        except OSError as exc:
            QMessageBox.warning(self, "Błąd zapisu", str(exc))
