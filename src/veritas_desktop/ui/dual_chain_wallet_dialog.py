# -*- coding: utf-8 -*-
"""
Veritas Dual-Chain Intent Wallet — Glass UI Dialog
==================================================
Foolproof UX: Odbierz / Wyślij / Chroń / Status
Intent-first (nie wybór forka). HWI/PSBT first.
"""
from __future__ import annotations

import json
import logging
from typing import Any, Optional

from PyQt5.QtCore import Qt, QTimer
from PyQt5.QtWidgets import (
    QApplication, QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QTabWidget, QWidget, QFrame, QLineEdit, QSpinBox, QCheckBox, QPlainTextEdit,
    QMessageBox, QFileDialog, QButtonGroup, QRadioButton, QTextBrowser, QGroupBox, QTableWidget, QTableWidgetItem,
)
from PyQt5.QtGui import QFont

from qt_compat import create_font
from ui_theme import configure_unclipped_tabs, ui_theme_tokens, dialog_base_qss
from dual_chain_wallet import (
    DualChainIntent,
    SighashMode,
    RailTarget,
    PROTECT_CONFIRM_WORD_DEFAULT,
    run_preflight,
    validate_bech32m_taproot_address,
    build_psbt_export_meta,
    build_unified_sighash_note,
    rail_status_from_tips,
    format_preflight_human,
    intent_label_pl,
    intent_lesson,
    rail_plain_legend,
    dual_chain_primer_html,
)

from bip47_taproot_payment import (
    is_paynym_payment_code,
    resolve_destination_to_bc1p,
    bip47_priv_secret_from_identity,
)
from wallet_utxo import fetch_utxos, UtxoCoin, pick_coins_for_amount, format_confirmations


def _apply_tokens(dialog: QDialog) -> None:
    try:
        tokens = ui_theme_tokens(getattr(dialog, "config", None))
        dialog.setStyleSheet(dialog_base_qss(tokens) + """
            QFrame#railBadge {
                border-radius: 8px;
                padding: 6px 10px;
                background: rgba(15, 23, 42, 220);
                border: 1px solid #334155;
            }
            QPushButton#intentCard {
                text-align: left;
                padding: 14px 16px;
                border-radius: 10px;
                border: 1px solid #334155;
                background: #0f172a;
                color: #e2e8f0;
                font-size: 13px;
                font-weight: bold;
            }
            QPushButton#intentCard:checked, QPushButton#intentCard:hover {
                border-color: #00d4ff;
                background: #122033;
                color: #67e8f9;
            }
            QPlainTextEdit#preflightBox {
                background: #060911;
                color: #7dffa3;
                border: 1px solid #1e293b;
                border-radius: 8px;
                font-family: Consolas, monospace;
                font-size: 11px;
                padding: 8px;
            }
            QFrame#lessonCard, QFrame#railLegend {
                background: rgba(15, 32, 48, 0.92);
                border: 1px solid rgba(0, 212, 255, 0.35);
                border-radius: 10px;
            }
        """)
    except Exception:
        dialog.setStyleSheet("QDialog { background: #090e18; color: #e0f2fe; }")


class VeritasDualChainWalletDialog(QDialog):
    """Portfel Dual-Chain — Intent Desk (foolproof)."""

    def __init__(self, parent=None, config=None):
        p = parent if isinstance(parent, QWidget) else None
        super().__init__(p)
        self.parent_win = parent
        self.config = config or getattr(parent, "config", None)
        self.setWindowTitle("Portfel Dual-Chain — Veritas Intent Desk")
        self.setWindowFlags(Qt.Window | Qt.WindowTitleHint | Qt.WindowCloseButtonHint | Qt.WindowMinMaxButtonsHint)
        self.setModal(False)
        self.resize(980, 760)
        self.setMinimumSize(840, 600)

        self._notary_first_mode = (
            bool(self.config.get("notary_first_mode", True)) if self.config is not None else True
        )
        self._hot_wallet_opt_in = (
            bool(self.config.get("hot_wallet_opt_in", False)) if self.config is not None else False
        )
        default_intent = DualChainIntent.NOTARY if self._notary_first_mode else DualChainIntent.MONEY
        self._intent = default_intent
        self._soft_sign = (
            bool(self.config.get("dual_wallet_allow_soft_sign", False))
            if (self.config is not None and self._hot_wallet_opt_in)
            else False
        )
        self._utxo_coins = []
        self._resolved_destination = ""
        self._protect_word = (
            self.config.get("dual_wallet_protect_confirm_word", PROTECT_CONFIRM_WORD_DEFAULT)
            if self.config else PROTECT_CONFIRM_WORD_DEFAULT
        )

        self._build_ui()
        _apply_tokens(self)
        self._refresh_rails()
        self._on_intent_changed(default_intent)
        QTimer.singleShot(200, self._refresh_rails)

    # ── UI ──────────────────────────────────────────────────────────────
    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(16, 16, 16, 16)
        root.setSpacing(10)

        hdr = QHBoxLayout()
        title_col = QVBoxLayout()
        title = QLabel("PORTFEL DUAL-CHAIN")
        title.setFont(create_font("Segoe UI", 15, bold=True))
        title.setStyleSheet("color: #00d4ff;")
        title_col.addWidget(title)
        kicker = QLabel("Intent Desk — najpierw lekcja, potem podpis")
        kicker.setStyleSheet("color: #64748b; font-size: 11px;")
        title_col.addWidget(kicker)
        hdr.addLayout(title_col)
        hdr.addStretch()
        self.badge_a = QLabel("A · Blake2b · …")
        self.badge_b = QLabel("B · Core · …")
        for b in (self.badge_a, self.badge_b):
            b.setObjectName("railBadge")
            b.setFont(create_font("Consolas", 9, bold=True))
            b.setStyleSheet("color: #94a3b8; padding: 4px 10px; border: 1px solid #334155; border-radius: 6px;")
            hdr.addWidget(b)
        root.addLayout(hdr)

        legend = QFrame()
        legend.setObjectName("railLegend")
        lg = QVBoxLayout(legend)
        lg.setContentsMargins(12, 8, 12, 8)
        self.legend_lbl = QLabel(rail_plain_legend().replace("\n", "<br>"))
        self.legend_lbl.setTextFormat(Qt.RichText)
        self.legend_lbl.setWordWrap(True)
        self.legend_lbl.setStyleSheet("color: #cbd5e1; font-size: 12px; line-height: 1.4;")
        lg.addWidget(self.legend_lbl)
        root.addWidget(legend)

        # Intent cards — czytelne etykiety, nie skróty protokołu
        cards = QHBoxLayout()
        cards.setSpacing(8)
        self.intent_group = QButtonGroup(self)
        self.intent_group.setExclusive(True)
        specs = [
            (DualChainIntent.RECEIVE, "1. Odbierz\nPokaż jeden adres bc1p"),
            (DualChainIntent.MONEY, "2. Pieniądze\nPrzelew wartości · oba tory"),
            (DualChainIntent.NOTARY, "3. Notariat\nDowód OP_RETURN · tylko Core"),
            (DualChainIntent.PROTECT, "4. Chroń\nOdcięcie od SHA256d"),
        ]
        self._intent_btns = {}
        for i, (intent, text) in enumerate(specs):
            btn = QPushButton(text)
            btn.setObjectName("intentCard")
            btn.setCheckable(True)
            btn.setMinimumHeight(72)
            btn.clicked.connect(lambda _=False, it=intent: self._on_intent_changed(it))
            self.intent_group.addButton(btn, i)
            self._intent_btns[intent] = btn
            cards.addWidget(btn)
        root.addLayout(cards)

        self.lesson_card = self._build_lesson_card()
        root.addWidget(self.lesson_card)

        self.tabs = QTabWidget()
        configure_unclipped_tabs(self.tabs)
        self.tab_receive = self._build_receive_tab()
        self.tab_send = self._build_send_tab()
        self.tab_protect = self._build_protect_tab()
        self.tab_status = self._build_status_tab()
        self.tab_learn = self._build_learn_tab()
        self.tabs.addTab(self.tab_receive, "Odbierz")
        self.tabs.addTab(self.tab_send, "Wyślij")
        self.tabs.addTab(self.tab_protect, "Chroń")
        self.tabs.addTab(self.tab_status, "Status")
        self.tabs.addTab(self.tab_learn, "Lekcja")
        self.tabs.currentChanged.connect(self._on_tab_changed)
        root.addWidget(self.tabs, stretch=1)

        # Preflight
        pf_hdr = QLabel("Brama preflight — nic nie idzie dalej, dopóki checklista nie jest zielona")
        pf_hdr.setStyleSheet("color: #f1fa8c; font-weight: bold; font-size: 12px;")
        root.addWidget(pf_hdr)
        self.preflight_box = QPlainTextEdit()
        self.preflight_box.setObjectName("preflightBox")
        self.preflight_box.setReadOnly(True)
        self.preflight_box.setMaximumHeight(130)
        root.addWidget(self.preflight_box)

        # Actions
        row = QHBoxLayout()
        self.btn_refresh_pf = QPushButton("Odśwież checklistę")
        self.btn_refresh_pf.clicked.connect(self._run_preflight_ui)
        self.btn_export = QPushButton("Eksportuj instrukcję PSBT…")
        self.btn_export.clicked.connect(self._export_psbt_meta)
        self.btn_hwi = QPushButton("Podpisz na portfelu sprzętowym…")
        self.btn_hwi.clicked.connect(self._open_hwi)
        self.btn_bcast_a = QPushButton("Jak rozgłosić na Blake2b (A)")
        self.btn_bcast_b = QPushButton("Jak rozgłosić na Core (B)")
        self.btn_bcast_a.clicked.connect(lambda: self._broadcast_hint("blake2b"))
        self.btn_bcast_b.clicked.connect(lambda: self._broadcast_hint("core"))
        for b in (self.btn_refresh_pf, self.btn_export, self.btn_hwi, self.btn_bcast_a, self.btn_bcast_b):
            b.setMinimumHeight(32)
            row.addWidget(b)
        root.addLayout(row)

        self.chk_soft = QCheckBox("Tryb laboratoryjny: podpis z seeda w RAM (niezalecane — klucz opuszcza HWI)")
        self.chk_soft.setChecked(self._soft_sign)
        if not self._hot_wallet_opt_in:
            self.chk_soft.setChecked(False)
            self.chk_soft.setEnabled(False)
            self.chk_soft.setToolTip(
                "Zablokowane (fail-closed): soft-sign / hot wallet wymaga jawnego opt-in "
                "w konfiguracji (ustaw hot_wallet_opt_in=true)."
            )
        else:
            self.chk_soft.setToolTip(
                "Tryb laboratoryjny (hot_wallet_opt_in=true) — zalecany podpis sprzętowy HWI/PSBT."
            )
        self.chk_soft.stateChanged.connect(self._on_soft_toggled)
        self.chk_soft.setStyleSheet("color: #f87171;")
        root.addWidget(self.chk_soft)
        self.chk_soft_ack = QCheckBox(
            "Potwierdzam: rozumiem, że soft-sign trzyma seed w RAM i nie jest to suwerenność"
        )
        self.chk_soft_ack.setChecked(False)
        self.chk_soft_ack.setEnabled(self._soft_sign)
        self.chk_soft_ack.setVisible(self._soft_sign)
        self.chk_soft_ack.setStyleSheet("color: #fca5a5;")
        self.chk_soft_ack.stateChanged.connect(lambda: self._run_preflight_ui())
        root.addWidget(self.chk_soft_ack)
        self.soft_banner = QLabel("")
        self.soft_banner.setStyleSheet("color: #fecaca; background: #450a0a; padding: 6px; border-radius: 4px;")
        self.soft_banner.setVisible(False)
        root.addWidget(self.soft_banner)
        self._apply_soft_sign_visibility()

    def _build_lesson_card(self) -> QFrame:
        card = QFrame()
        card.setObjectName("lessonCard")
        lay = QVBoxLayout(card)
        lay.setContentsMargins(12, 10, 12, 10)
        lay.setSpacing(4)
        self.lesson_title = QLabel()
        self.lesson_title.setStyleSheet("color: #67e8f9; font-size: 13px; font-weight: bold;")
        self.lesson_plain = QLabel()
        self.lesson_plain.setWordWrap(True)
        self.lesson_plain.setStyleSheet("color: #e2e8f0; font-size: 12px;")
        self.lesson_meaning = QLabel()
        self.lesson_meaning.setWordWrap(True)
        self.lesson_meaning.setStyleSheet("color: #94a3b8; font-size: 11px;")
        self.lesson_do = QLabel()
        self.lesson_do.setWordWrap(True)
        self.lesson_do.setTextFormat(Qt.RichText)
        self.lesson_do.setStyleSheet("color: #86efac; font-size: 11px;")
        self.lesson_dont = QLabel()
        self.lesson_dont.setWordWrap(True)
        self.lesson_dont.setTextFormat(Qt.RichText)
        self.lesson_dont.setStyleSheet("color: #fca5a5; font-size: 11px;")
        self.lesson_rail = QLabel()
        self.lesson_rail.setWordWrap(True)
        self.lesson_rail.setStyleSheet("color: #f1fa8c; font-size: 11px;")
        for w in (
            self.lesson_title, self.lesson_plain, self.lesson_meaning,
            self.lesson_do, self.lesson_dont, self.lesson_rail,
        ):
            lay.addWidget(w)
        return card

    def _refresh_lesson(self) -> None:
        les = intent_lesson(self._intent)
        self.lesson_title.setText(les.title)
        self.lesson_plain.setText(les.in_plain)
        self.lesson_meaning.setText("Co to znaczy: " + les.meaning)
        self.lesson_do.setText("Zrób: " + " · ".join(les.do))
        self.lesson_dont.setText("Nie rób: " + " · ".join(les.dont))
        self.lesson_rail.setText("Tor tej intencji: " + les.rail)

    def _build_learn_tab(self) -> QWidget:
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setContentsMargins(4, 4, 4, 4)
        browser = QTextBrowser()
        browser.setOpenExternalLinks(True)
        browser.setHtml(dual_chain_primer_html())
        browser.setStyleSheet(
            "QTextBrowser { background: #060911; color: #e2e8f0; border: 1px solid #1e293b; "
            "border-radius: 8px; padding: 12px; font-size: 12px; }"
        )
        lay.addWidget(browser)
        return w

    def _build_receive_tab(self) -> QWidget:
        w = QWidget()
        lay = QVBoxLayout(w)
        intro = QLabel(
            "To nie są dwa portfele. To jedna wizytówka Taproot. Nadawca może wysłać na Blake2b "
            "albo na Core — oba trafią pod ten sam bc1p."
        )
        intro.setWordWrap(True)
        intro.setStyleSheet("color: #cbd5e1; font-size: 12px;")
        lay.addWidget(intro)
        lay.addWidget(QLabel("Twój adres odbioru (bc1p · BIP-86):"))
        self.recv_addr = QLineEdit()
        self.recv_addr.setReadOnly(True)
        self.recv_addr.setPlaceholderText("bc1p… (załaduj z profilu glifu / HWI)")
        self.recv_addr.setStyleSheet("font-family: Consolas; font-size: 13px; padding: 8px;")
        lay.addWidget(self.recv_addr)
        row = QHBoxLayout()
        btn_copy = QPushButton("Kopiuj adres")
        btn_copy.clicked.connect(self._copy_recv)
        btn_load = QPushButton("Załaduj z tożsamości")
        btn_load.clicked.connect(self._load_identity_address)
        row.addWidget(btn_load)
        row.addWidget(btn_copy)
        lay.addLayout(row)
        self.recv_hint = QLabel("Tipy A/B (telemetria, nie saldo) — odśwież w Status.")
        self.recv_hint.setStyleSheet("color: #64748b;")
        lay.addWidget(self.recv_hint)
        note = QLabel(
            "Jeśli ktoś pyta „na który Bitcoin?”: odpowiedź brzmi „na ten adres”. "
            "Polityka danych (czy tx z OP_RETURN wejdzie) zależy od toru, nie od adresu."
        )
        note.setWordWrap(True)
        note.setStyleSheet("color: #94a3b8; font-size: 11px;")
        lay.addWidget(note)
        lay.addStretch()
        return w

    def _build_send_tab(self) -> QWidget:
        w = QWidget()
        lay = QVBoxLayout(w)

        mode_row = QHBoxLayout()
        self.rb_money = QRadioButton("Pieniądze — sama wartość, bez danych w transakcji (oba tory)")
        self.rb_notary = QRadioButton("Notariat — krótki dowód OP_RETURN, tylko Core (Blake2b odrzuci)")
        if self._intent == DualChainIntent.NOTARY:
            self.rb_notary.setChecked(True)
        else:
            self.rb_money.setChecked(True)
        self.rb_money.toggled.connect(self._sync_send_mode_from_radio)
        mode_row.addWidget(self.rb_money)
        mode_row.addWidget(self.rb_notary)
        lay.addLayout(mode_row)

        lay.addWidget(QLabel("Odbiorca: bc1p… albo PayNym PM8… (most Veritas BIP47→Taproot):"))
        self.send_addr = QLineEdit()
        self.send_addr.setPlaceholderText("bc1p…  /  PM8TJL…")
        self.send_addr.textChanged.connect(self._on_addr_live)
        self.send_addr.setStyleSheet("font-family: Consolas; padding: 6px;")
        lay.addWidget(self.send_addr)

        pay_row = QHBoxLayout()
        pay_row.addWidget(QLabel("Indeks BIP47:"))
        self.spin_paynym_index = QSpinBox()
        self.spin_paynym_index.setRange(0, 2147483647)
        self.spin_paynym_index.setValue(0)
        self.spin_paynym_index.valueChanged.connect(lambda: self._on_addr_live(self.send_addr.text()))
        pay_row.addWidget(self.spin_paynym_index)
        self.btn_resolve_paynym = QPushButton("Rozwiąż PayNym → bc1p")
        self.btn_resolve_paynym.clicked.connect(self._resolve_paynym_clicked)
        pay_row.addWidget(self.btn_resolve_paynym)
        pay_row.addStretch()
        lay.addLayout(pay_row)

        self.resolved_addr = QLineEdit()
        self.resolved_addr.setReadOnly(True)
        self.resolved_addr.setPlaceholderText("Po rozwiązaniu: kanoniczny bc1p do preflight / PSBT")
        self.resolved_addr.setStyleSheet("font-family: Consolas; padding: 4px; color: #7dffa3;")
        lay.addWidget(self.resolved_addr)

        self.addr_live = QLabel("")
        self.addr_live.setStyleSheet("font-size: 11px;")
        lay.addWidget(self.addr_live)

        utxo_box = QGroupBox("UTXO (węzeł / Electrum)")
        utxo_lay = QVBoxLayout(utxo_box)
        utxo_btn_row = QHBoxLayout()
        self.btn_refresh_utxo = QPushButton("Odśwież UTXO")
        self.btn_refresh_utxo.clicked.connect(self._refresh_utxos)
        utxo_btn_row.addWidget(self.btn_refresh_utxo)
        self.lbl_utxo_sum = QLabel("—")
        utxo_btn_row.addWidget(self.lbl_utxo_sum)
        utxo_btn_row.addStretch()
        utxo_lay.addLayout(utxo_btn_row)
        self.utxo_table = QTableWidget(0, 5)
        self.utxo_table.setHorizontalHeaderLabels(["txid", "vout", "sats", "conf", "src"])
        self.utxo_table.horizontalHeader().setStretchLastSection(True)
        self.utxo_table.setMaximumHeight(120)
        self.utxo_table.setSelectionBehavior(QTableWidget.SelectRows)
        utxo_lay.addWidget(self.utxo_table)
        lay.addWidget(utxo_box)

        row = QHBoxLayout()
        row.addWidget(QLabel("Kwota do wysłania (sats):"))
        self.spin_amount = QSpinBox()
        self.spin_amount.setRange(0, 2_147_483_647)
        self.spin_amount.setSingleStep(1000)
        self.spin_amount.valueChanged.connect(lambda: self._run_preflight_ui())
        row.addWidget(self.spin_amount)
        row.addWidget(QLabel("Opłata górnikom / fee (sats):"))
        self.spin_fee = QSpinBox()
        self.spin_fee.setRange(0, 5_000_000)
        self.spin_fee.setValue(500)
        self.spin_fee.valueChanged.connect(lambda: self._run_preflight_ui())
        row.addWidget(self.spin_fee)
        lay.addLayout(row)

        lay.addWidget(QLabel("Ładunek notarialny OP_RETURN (tylko gdy wybrany Notariat, max 80 bajtów):"))
        self.opr_edit = QPlainTextEdit()
        self.opr_edit.setPlaceholderText("np. VERITAS:seal:…  — puste pole w trybie Pieniądze")
        self.opr_edit.setMaximumHeight(70)
        self.opr_edit.textChanged.connect(self._run_preflight_ui)
        lay.addWidget(self.opr_edit)

        self.chk_replay_ack = QCheckBox(
            "Rozumiem lekcję: zwykły podpis pieniężny może być ważny na Blake2b i na Core. "
            "To zasada dual-chain, nie błąd. Nie jestem zaskoczony replayem."
        )
        self.chk_replay_ack.stateChanged.connect(lambda: self._run_preflight_ui())
        lay.addWidget(self.chk_replay_ack)

        self.notary_deadman = QLabel(
            "Hamulec dead-man: przycisk Blake2b (A) jest wyłączony. Notariat idzie wyłącznie na Core, "
            "bo Blake2b odrzuca OP_RETURN (datacarrier=0)."
        )
        self.notary_deadman.setStyleSheet("color: #fbbf24; font-size: 11px;")
        self.notary_deadman.setVisible(False)
        lay.addWidget(self.notary_deadman)
        lay.addStretch()
        return w

    def _build_protect_tab(self) -> QWidget:
        w = QWidget()
        lay = QVBoxLayout(w)
        expl = QLabel(
            "<b>To nie jest zwykły przelew.</b> Wysyłasz do siebie, ale z innym rodzajem podpisu "
            "(SIGHASH_UNIFIED). Cel: ta tx ma być ważna na Blake2b, a nie dać się odtworzyć na Core.<br><br>"
            "<b>Kolejność:</b> 1) wpisz słowo hamulca → 2) podpisz HWI Knots-aware → 3) rozgłoś na Blake2b → "
            "4) poczekaj na potwierdzenie → 5) dopiero potem ruszaj drugą gałąź."
        )
        expl.setWordWrap(True)
        expl.setTextFormat(Qt.RichText)
        expl.setStyleSheet("color: #e2e8f0; font-size: 12px;")
        lay.addWidget(expl)

        lay.addWidget(QLabel(f"Hamulec — wpisz dokładnie słowo: {self._protect_word}"))
        self.protect_word_edit = QLineEdit()
        self.protect_word_edit.setPlaceholderText(self._protect_word)
        self.protect_word_edit.textChanged.connect(self._run_preflight_ui)
        lay.addWidget(self.protect_word_edit)

        row = QHBoxLayout()
        row.addWidget(QLabel("Kwota send-to-self (sats):"))
        self.protect_amount = QSpinBox()
        self.protect_amount.setRange(0, 2_147_483_647)
        self.protect_amount.setSingleStep(1000)
        self.protect_amount.valueChanged.connect(lambda: self._run_preflight_ui())
        row.addWidget(self.protect_amount)
        row.addWidget(QLabel("Opłata górnikom / fee (sats):"))
        self.protect_fee = QSpinBox()
        self.protect_fee.setRange(0, 5_000_000)
        self.protect_fee.setValue(500)
        self.protect_fee.valueChanged.connect(lambda: self._run_preflight_ui())
        row.addWidget(self.protect_fee)
        lay.addLayout(row)

        self.protect_note = QPlainTextEdit()
        self.protect_note.setReadOnly(True)
        self.protect_note.setPlainText(
            "Źródło techniczne (Knots / Blake2b) — czytaj po lekcji powyżej:\n\n"
            + build_unified_sighash_note()
        )
        self.protect_note.setMaximumHeight(140)
        lay.addWidget(self.protect_note)
        lay.addStretch()
        return w

    def _build_status_tab(self) -> QWidget:
        w = QWidget()
        lay = QVBoxLayout(w)
        hint = QLabel(
            "Status to termometr sieci, nie saldo portfela. OFFLINE = widget nie widzi tipa "
            "(publiczny mempool albo własny węzeł). DESYNC po splicie Blake2b jest oczekiwany — "
            "dwie historie, jeden klucz."
        )
        hint.setWordWrap(True)
        hint.setStyleSheet("color: #cbd5e1; font-size: 12px;")
        lay.addWidget(hint)
        self.status_box = QPlainTextEdit()
        self.status_box.setReadOnly(True)
        self.status_box.setObjectName("preflightBox")
        lay.addWidget(self.status_box)
        btn = QPushButton("Odśwież tipy A/B z widgetu")
        btn.clicked.connect(self._refresh_rails)
        lay.addWidget(btn)
        return w

    # ── Intent / tabs ───────────────────────────────────────────────────
    def _on_intent_changed(self, intent: DualChainIntent) -> None:
        self._intent = intent
        btn = self._intent_btns.get(intent)
        if btn:
            btn.setChecked(True)
        tab_map = {
            DualChainIntent.RECEIVE: 0,
            DualChainIntent.MONEY: 1,
            DualChainIntent.NOTARY: 1,
            DualChainIntent.PROTECT: 2,
        }
        self.tabs.blockSignals(True)
        self.tabs.setCurrentIndex(tab_map.get(intent, 1))
        self.tabs.blockSignals(False)
        if intent == DualChainIntent.MONEY:
            self.rb_money.setChecked(True)
            self.notary_deadman.setVisible(False)
            self.opr_edit.setEnabled(False)
        elif intent == DualChainIntent.NOTARY:
            self.rb_notary.setChecked(True)
            self.notary_deadman.setVisible(True)
            self.opr_edit.setEnabled(True)
        self._update_broadcast_buttons()
        self._refresh_lesson()
        self._run_preflight_ui()

    def _on_tab_changed(self, idx: int) -> None:
        if idx == 0:
            self._on_intent_changed(DualChainIntent.RECEIVE)
        elif idx == 1:
            self._sync_send_mode_from_radio()
        elif idx == 2:
            self._on_intent_changed(DualChainIntent.PROTECT)
        elif idx == 3:
            self._refresh_rails()
        elif idx == 4:
            pass  # Lekcja — statyczny primer

    def _sync_send_mode_from_radio(self) -> None:
        if self.rb_notary.isChecked():
            self._intent = DualChainIntent.NOTARY
            self._intent_btns[DualChainIntent.NOTARY].setChecked(True)
            self.notary_deadman.setVisible(True)
            self.opr_edit.setEnabled(True)
        else:
            self._intent = DualChainIntent.MONEY
            self._intent_btns[DualChainIntent.MONEY].setChecked(True)
            self.notary_deadman.setVisible(False)
            self.opr_edit.setEnabled(False)
        self._update_broadcast_buttons()
        self._refresh_lesson()
        self._run_preflight_ui()

    def _update_broadcast_buttons(self) -> None:
        # Dead-man: Notary → disable A
        if self._intent == DualChainIntent.NOTARY:
            self.btn_bcast_a.setEnabled(False)
            self.btn_bcast_a.setToolTip("Zablokowane: OP_RETURN / datacarrier=0 na Blake2b.")
            self.btn_bcast_b.setEnabled(True)
            self.btn_bcast_b.setToolTip("Notariat — broadcast tylko na Core.")
        elif self._intent == DualChainIntent.PROTECT:
            self.btn_bcast_a.setEnabled(True)
            self.btn_bcast_a.setToolTip("Protect — preferowany tor Blake2b (UNIFIED).")
            self.btn_bcast_b.setEnabled(False)
            self.btn_bcast_b.setToolTip("Protect nie broadcastuje na Core (UNIFIED odcina SHA256d).")
        elif self._intent == DualChainIntent.MONEY:
            self.btn_bcast_a.setEnabled(True)
            self.btn_bcast_b.setEnabled(True)
            self.btn_bcast_a.setToolTip("Dual-rail: możesz rozgłosić na A.")
            self.btn_bcast_b.setToolTip("Dual-rail: możesz rozgłosić na B.")
        else:
            self.btn_bcast_a.setEnabled(False)
            self.btn_bcast_b.setEnabled(False)

    # ── Data helpers ────────────────────────────────────────────────────
    def _tips(self):
        tip_a = tip_b = None
        hash_a = hash_b = ""
        win = self.parent_win
        if win is not None:
            tip_a = getattr(win, "block_height", None) or getattr(win, "current_blockheight", None)
            tip_b = getattr(win, "block_height_b", None)
            try:
                pd = getattr(win, "pyblock_data", None) or {}
                if tip_a is None:
                    tip_a = pd.get("blockheight") or pd.get("height")
                if tip_b is None:
                    tip_b = pd.get("blockheight_b") or pd.get("height_b")
                hash_a = str(pd.get("hash") or getattr(win, "current_hash", "") or "")
                hash_b = str(pd.get("hash_b") or getattr(win, "current_hash_b", "") or "")
            except Exception:
                pass
        try:
            tip_a = int(tip_a) if tip_a is not None else None
        except Exception:
            tip_a = None
        try:
            tip_b = int(tip_b) if tip_b is not None else None
        except Exception:
            tip_b = None
        return tip_a, tip_b, hash_a, hash_b

    def _refresh_rails(self) -> None:
        tip_a, tip_b, hash_a, hash_b = self._tips()
        ra, rb = rail_status_from_tips(tip_a, tip_b, hash_a=hash_a, hash_b=hash_b)
        colors = {"OK": "#50fa7b", "DESYNC": "#f1fa8c", "OFFLINE": "#f87171"}
        self.badge_a.setText(f"A · Blake2b · {ra.state} · {ra.detail}")
        self.badge_a.setStyleSheet(
            f"color: {colors.get(ra.state, '#94a3b8')}; padding: 4px 10px; "
            f"border: 1px solid {colors.get(ra.state, '#334155')}; border-radius: 6px;"
        )
        self.badge_b.setText(f"B · Core · {rb.state} · {rb.detail}")
        self.badge_b.setStyleSheet(
            f"color: {colors.get(rb.state, '#94a3b8')}; padding: 4px 10px; "
            f"border: 1px solid {colors.get(rb.state, '#334155')}; border-radius: 6px;"
        )
        if hasattr(self, "status_box"):
            self.status_box.setPlainText(
                "Jak czytać ten ekran\n"
                "--------------------\n"
                "OK      = widget widzi wysokość bloku (tip) tego toru.\n"
                "OFFLINE = brak telemetrii — włącz węzeł albo publiczny mempool w ustawieniach.\n"
                "DESYNC  = tipy mocno się rozjechały. Po splicie Blake2b to bywa normalne.\n"
                "To NIE jest saldo. Saldo sprawdzasz w HWI / Sparrow / własnym node.\n\n"
                f"Tor A · Blake2b (pieniądz):  {ra.state} {ra.detail}  hash {hash_a[:16] or '—'}\n"
                f"Tor B · Core (notariat):     {rb.state} {rb.detail}  hash {hash_b[:16] or '—'}\n\n"
                f"Podpis z seeda w RAM (lab): {'TAK — niezalecane' if self._soft_sign else 'nie (dobrze)'}\n"
                f"Słowo hamulca Protect: {self._protect_word}\n\n"
                + rail_plain_legend()
                + "\n\n"
                + build_unified_sighash_note()
            )
        self.recv_hint.setText(
            f"Telemetria (nie saldo): tip Blake2b A = #{tip_a or 'brak'} · tip Core B = #{tip_b or 'brak'}"
        )
        self._run_preflight_ui()

    def _effective_send_address(self) -> str:
        resolved = ""
        if hasattr(self, "resolved_addr"):
            resolved = self.resolved_addr.text().strip()
        if resolved.lower().startswith("bc1p") or resolved.lower().startswith("tb1p"):
            return resolved
        raw = self.send_addr.text().strip() if hasattr(self, "send_addr") else ""
        if raw.lower().startswith("bc1p") or raw.lower().startswith("tb1p"):
            return raw
        return getattr(self, "_resolved_destination", "") or raw

    def _gather_send_fields(self):
        if self._intent == DualChainIntent.PROTECT:
            return (
                self.recv_addr.text().strip(),
                int(self.protect_amount.value()),
                int(self.protect_fee.value()),
                "",
            )
        return (
            self._effective_send_address(),
            int(self.spin_amount.value()),
            int(self.spin_fee.value()),
            self.opr_edit.toPlainText().strip() if self._intent == DualChainIntent.NOTARY else "",
        )

    def _run_preflight_ui(self) -> None:
        tip_a, tip_b, _, _ = self._tips()
        addr, amt, fee, opr = self._gather_send_fields()
        report = run_preflight(
            self._intent,
            address=addr,
            amount_sats=amt,
            fee_sats=fee,
            op_return_payload=opr,
            replay_ack=self.chk_replay_ack.isChecked() if self._intent == DualChainIntent.MONEY else True,
            protect_confirm_word=self.protect_word_edit.text() if self._intent == DualChainIntent.PROTECT else "",
            expected_protect_word=self._protect_word,
            soft_sign_enabled=self._soft_sign,
            soft_sign_ack=bool(self.chk_soft_ack.isChecked()) if hasattr(self, "chk_soft_ack") else False,
            tip_a=tip_a,
            tip_b=tip_b,
        )
        self._last_report = report
        self.preflight_box.setPlainText(format_preflight_human(report))
        color = "#7dffa3" if report.ok else "#ff6b6b"
        self.preflight_box.setStyleSheet(
            f"background:#060911; color:{color}; border:1px solid #1e293b; "
            f"border-radius:8px; font-family:Consolas; font-size:11px; padding:8px;"
        )
        can_act = report.ok or self._intent == DualChainIntent.RECEIVE
        self.btn_export.setEnabled(can_act and self._intent != DualChainIntent.RECEIVE)
        self.btn_hwi.setEnabled(can_act and self._intent != DualChainIntent.RECEIVE)
        self._update_broadcast_buttons()
        if self._intent != DualChainIntent.RECEIVE and not report.ok:
            self.btn_bcast_a.setEnabled(False)
            self.btn_bcast_b.setEnabled(False)

    def _on_addr_live(self, text: str) -> None:
        t = (text or "").strip()
        if not t:
            self.addr_live.setText("Wklej bc1p… albo PayNym PM8…")
            self.addr_live.setStyleSheet("color: #f87171; font-size: 11px;")
            if hasattr(self, "resolved_addr"):
                self.resolved_addr.clear()
            self._resolved_destination = ""
            self._run_preflight_ui()
            return
        if is_paynym_payment_code(t):
            self.addr_live.setText("PayNym wykryty — kliknij „Rozwiąż PayNym → bc1p” (wymaga tożsamości BIP-47).")
            self.addr_live.setStyleSheet("color: #fbbf24; font-size: 11px;")
            self._run_preflight_ui()
            return
        ok, msg = validate_bech32m_taproot_address(t)
        self.addr_live.setText(msg)
        self.addr_live.setStyleSheet(f"color: {'#50fa7b' if ok else '#f87171'}; font-size: 11px;")
        if ok and hasattr(self, "resolved_addr"):
            self.resolved_addr.setText(t)
            self._resolved_destination = t
        self._run_preflight_ui()

    def _bip47_secret(self):
        win = self.parent_win
        if win is None:
            return None
        for attr in ("identity", "cryptographic_identity", "current_identity"):
            idn = getattr(win, attr, None)
            sec = bip47_priv_secret_from_identity(idn) if idn is not None else None
            if sec:
                return sec
        try:
            if hasattr(win, "controller") and win.controller:
                idn = getattr(win.controller, "identity", None)
                sec = bip47_priv_secret_from_identity(idn) if idn is not None else None
                if sec:
                    return sec
        except Exception:
            pass
        return None

    def _resolve_paynym_clicked(self) -> None:
        dest = self.send_addr.text().strip()
        idx = int(self.spin_paynym_index.value()) if hasattr(self, "spin_paynym_index") else 0
        sec = self._bip47_secret()
        res = resolve_destination_to_bc1p(dest, our_bip47_priv_secret=sec, index=idx)
        if not res.get("ok"):
            self.addr_live.setText(res.get("error") or "Rozwiązanie nieudane")
            self.addr_live.setStyleSheet("color: #f87171; font-size: 11px;")
            QMessageBox.warning(self, "PayNym", res.get("error") or "Nie udało się rozwiązać.")
            return
        addr = res["address"]
        self.resolved_addr.setText(addr)
        self._resolved_destination = addr
        note = res.get("note") or ""
        self.addr_live.setText(f"OK → {addr[:22]}…  {note}")
        self.addr_live.setStyleSheet("color: #50fa7b; font-size: 11px;")
        self._run_preflight_ui()

    def _make_node_client(self):
        if not self.config:
            return None
        try:
            from node_engine import SovereignNodeClient
        except Exception:
            return None
        url = (
            self.config.get("custom_node_url")
            or self.config.get("bitcoin_core_rpc_url")
            or ""
        )
        if not url:
            return None
        user = self.config.get("custom_node_user") or self.config.get("bitcoin_core_rpc_user") or ""
        pw = self.config.get("custom_node_pass") or self.config.get("bitcoin_core_rpc_pass") or ""
        allow = bool(self.config.get("node_rpc_allow_insecure_ssl", False))
        try:
            return SovereignNodeClient(
                url, user, pw, allow_insecure_ssl=allow
            )
        except TypeError:
            try:
                return SovereignNodeClient(node_url=url, node_user=user, node_pass=pw, allow_insecure_ssl=allow)
            except Exception:
                return None

    def _make_electrum_client(self):
        if not self.config:
            return None
        try:
            from electrum_client import ElectrumStratumClient
        except Exception:
            return None
        host = self.config.get("electrum_host") or "127.0.0.1"
        port = int(self.config.get("electrum_port") or 50001)
        use_ssl = bool(self.config.get("electrum_ssl", False))
        allow = bool(self.config.get("node_rpc_allow_insecure_ssl", False))
        try:
            client = ElectrumStratumClient(
                host, port, use_ssl=use_ssl, allow_insecure_ssl=allow
            )
            client.connect()
            return client
        except Exception as e:
            print("[utxo] electrum connect:", e)
            return None

    def _refresh_utxos(self) -> None:
        addrs = []
        for a in (self.recv_addr.text().strip() if hasattr(self, "recv_addr") else "",):
            if a.lower().startswith("bc1p") or a.lower().startswith("tb1p"):
                addrs.append(a)
        # also identity address
        if not addrs:
            self._load_identity_address()
            a = self.recv_addr.text().strip() if hasattr(self, "recv_addr") else ""
            if a.lower().startswith("bc1"):
                addrs.append(a)
        node = self._make_node_client()
        el = None
        try:
            result = fetch_utxos(
                node_client=node,
                electrum_client=None,
                addresses=addrs,
                prefer="node",
            )
            if not result.get("ok") and addrs:
                el = self._make_electrum_client()
                result = fetch_utxos(
                    node_client=node,
                    electrum_client=el,
                    addresses=addrs,
                    prefer="electrum",
                )
        finally:
            if el is not None:
                try:
                    el.close()
                except Exception:
                    pass
        rows = result.get("utxos") or []
        self._utxo_coins = [UtxoCoin(**{k: r[k] for k in r if k in UtxoCoin.__dataclass_fields__}) for r in rows]
        self.utxo_table.setRowCount(len(rows))
        for i, r in enumerate(rows):
            self.utxo_table.setItem(i, 0, QTableWidgetItem(str(r.get("txid", ""))[:16] + "…"))
            self.utxo_table.setItem(i, 1, QTableWidgetItem(str(r.get("vout"))))
            self.utxo_table.setItem(i, 2, QTableWidgetItem(str(r.get("amount_sats"))))
            self.utxo_table.setItem(i, 3, QTableWidgetItem(format_confirmations(r.get("confirmations"))))
            self.utxo_table.setItem(i, 4, QTableWidgetItem(str(r.get("source"))))
        src = result.get("source")
        total = result.get("total_sats", 0)
        err = result.get("error")
        self.lbl_utxo_sum.setText(
            f"{result.get('count', 0)} UTXO · {total} sats · src={src}"
            + (f" · {err}" if err and not rows else "")
        )
        if err and not rows:
            msg = (
                "Brak UTXO.\n\n"
                "Wezel: potrzebny zaladowany wallet + listunspent.\n"
                "Electrum: wlacz fallback i podaj adres bc1p tozsamosci.\n\n"
                f"Szczegoly: {err}"
            )
            QMessageBox.information(self, "UTXO", msg)

    def _apply_soft_sign_visibility(self) -> None:
        if not getattr(self, "_hot_wallet_opt_in", False):
            self._soft_sign = False
        on = bool(getattr(self, "_soft_sign", False))
        if hasattr(self, "soft_banner"):
            self.soft_banner.setVisible(on)
            if on:
                self.soft_banner.setText(
                    "OSTRZEŻENIE: seed w RAM tego komputera. To nie jest suwerenność — to laboratorium. "
                    "Na co dzień: HWI albo air-gap QR. Bez osobnego potwierdzenia preflight zostaje czerwony."
                )
        if hasattr(self, "chk_soft_ack"):
            self.chk_soft_ack.setEnabled(on)
            self.chk_soft_ack.setVisible(on)
            if not on:
                self.chk_soft_ack.setChecked(False)

    def _on_soft_toggled(self, state: int) -> None:
        if not getattr(self, "_hot_wallet_opt_in", False):
            self._soft_sign = False
            if hasattr(self, "chk_soft"):
                self.chk_soft.blockSignals(True)
                self.chk_soft.setChecked(False)
                self.chk_soft.setEnabled(False)
                self.chk_soft.blockSignals(False)
            self._apply_soft_sign_visibility()
            self._run_preflight_ui()
            return
        self._soft_sign = bool(state)
        self._apply_soft_sign_visibility()
        if hasattr(self, "chk_soft_ack"):
            self.chk_soft_ack.setChecked(False)
        if self.config:
            try:
                self.config.set("dual_wallet_allow_soft_sign", self._soft_sign)
            except Exception:
                pass
        self._run_preflight_ui()

    def _load_identity_address(self) -> None:
        addr = ""
        if self.config:
            addr = str(self.config.get("glyph_public_key", "") or "")
            # Sometimes stored as hex pubkey — try taproot address from parent
        win = self.parent_win
        if win is not None:
            for attr in ("taproot_address", "current_address", "identity_address"):
                v = getattr(win, attr, None)
                if v and str(v).startswith("bc1p"):
                    addr = str(v)
                    break
            # glyph profile
            try:
                if hasattr(win, "controller") and win.controller:
                    idn = getattr(win.controller, "identity", None) or getattr(win.controller, "taproot", None)
                    if idn is not None and getattr(idn, "address", None):
                        addr = idn.address
            except Exception:
                pass
        if not addr or not str(addr).startswith("bc1"):
            # Try derive display from config seed profile — optional
            QMessageBox.information(
                self,
                "Tożsamość",
                "Brak adresu bc1p w profilu. Ustaw glif kryptograficzny BIP-86 lub wklej adres ręcznie po HWI.",
            )
            return
        self.recv_addr.setText(str(addr))
        ok, msg = validate_bech32m_taproot_address(str(addr))
        if not ok:
            QMessageBox.warning(self, "Adres", msg)

    def _copy_recv(self) -> None:
        text = self.recv_addr.text().strip()
        if text:
            QApplication.clipboard().setText(text)

    def _export_psbt_meta(self) -> None:
        report = getattr(self, "_last_report", None)
        if report is None or (not report.ok and self._intent != DualChainIntent.RECEIVE):
            QMessageBox.warning(self, "Preflight", "Preflight zablokowany — popraw checklistę.")
            return
        addr, amt, fee, opr = self._gather_send_fields()
        meta = build_psbt_export_meta(
            self._intent, report, address=addr, amount_sats=amt, fee_sats=fee, op_return_payload=opr,
            coins=list(getattr(self, "_utxo_coins", []) or []),
        )
        selection = meta.get("coin_selection")
        if selection == "insufficient_funds":
            QMessageBox.warning(
                self,
                "UTXO",
                f"Załadowane UTXO nie pokrywają kwoty + opłaty ({amt} + {fee} sat). Eksport przerwany.",
            )
            return
        if selection == "not_loaded":
            QMessageBox.information(
                self,
                "UTXO",
                "Brak załadowanych UTXO — eksportuję same metadane intencji (bez wejść).\n"
                "Użyj „Odśwież UTXO”, aby dołączyć wybrane wejścia do pliku.",
            )
        path, _ = QFileDialog.getSaveFileName(
            self, "Zapisz meta PSBT / instrukcję", "veritas_dual_wallet_psbt_meta.json", "JSON (*.json)"
        )
        if not path:
            return
        try:
            with open(path, "w", encoding="utf-8") as f:
                json.dump(meta, f, indent=2, ensure_ascii=False)
            QMessageBox.information(
                self,
                "Eksport",
                "Zapisano metadane + instrukcję signera.\n"
                "Otwórz w Sparrow / Shrike / HWI (Protect → UNIFIED-aware).",
            )
        except Exception as e:
            QMessageBox.critical(self, "Błąd", str(e))

    def _open_hwi(self) -> None:
        report = getattr(self, "_last_report", None)
        if report is None or not report.ok:
            QMessageBox.warning(self, "Preflight", "Najpierw przejdź Preflight Gate.")
            return
        win = self.parent_win
        if win is not None and hasattr(win, "open_hwi_dialog"):
            win.open_hwi_dialog()
        else:
            try:
                from qt_dialogs import PyQtHardwareWalletDialog
                dlg = PyQtHardwareWalletDialog(self)
                dlg.exec_()
            except Exception as e:
                QMessageBox.warning(self, "HWI", f"Nie udało się otworzyć HWI: {e}")

    def _broadcast_hint(self, rail: str) -> None:
        report = getattr(self, "_last_report", None)
        if report is None or not report.ok:
            QMessageBox.warning(self, "Preflight", "Zablokowane przez Preflight Gate.")
            return
        if self._intent == DualChainIntent.NOTARY and rail == "blake2b":
            QMessageBox.warning(self, "Dead-man", "Notariat nie może iść na Blake2b (datacarrier=0).")
            return
        if self._intent == DualChainIntent.PROTECT and rail == "core":
            QMessageBox.warning(self, "Protect", "Protect broadcastuje na Blake2b (UNIFIED), nie na Core.")
            return
        explorer = "https://mempool.guide/tx/" if rail == "blake2b" else "https://mempool.space/tx/"
        QMessageBox.information(
            self,
            f"Broadcast · {rail}",
            f"v1 Intent Desk nie wstrzykuje tx do węzła — uczy, dokąd iść po podpisie.\n\n"
            f"1. Wyeksportuj instrukcję PSBT / podpisz HWI.\n"
            f"2. Rozgłoś podpisaną transakcję przez własny node albo explorer:\n{explorer}\n\n"
            f"Intencja: {intent_label_pl(self._intent)}\n"
            f"Tor: {report.rail_target.value}\n"
            f"Rodzaj podpisu: {report.sighash.value}\n\n"
            f"{intent_lesson(self._intent).in_plain}",
        )
