# -*- coding: utf-8 -*-
"""Orthogonal Epistemic Mass (`M_E`) UI card — strict two-axis layout, zero scalar truth.

License: Apache-2.0 (see LICENSE and NOTICE).
"""
from __future__ import annotations

from typing import Optional

from qt_compat import (
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QVBoxLayout,
    QWidget,
    Qt,
    QtWidgets,
    create_font,
)

from .controller import EpistemicMassView, IRREVERSIBILITY_DISCLAIMER, UNVERIFIED_CONTENT_NOTICE

_STATE_STYLES = {
    "UNVERIFIED": "background:#3b2f12; color:#f6d365; border:1px solid #b58900;",
    "CHALLENGED": "background:#4a1919; color:#ff8a80; border:1px solid #d32f2f;",
    "SETTLED_BY_ORACLE": "background:#10382a; color:#7ef0c1; border:1px solid #2e7d32;",
    "SETTLED_BY_CONSENSUS": "background:#0e3347; color:#7fd8ff; border:1px solid #0288d1;",
    "INVALID": "background:#4a1919; color:#ff8a80; border:1px solid #d32f2f;",
}


class EpistemicMassCard(QWidget):
    """Two-panel presentation widget for M_E = (M_irreversibility, M_verifiability).

    Explicitly forbids combining the two axes into a scalar trust/truth percentage or bar.
    """

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setObjectName("EpistemicMassCard")

        outer = QHBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(10)

        mono = create_font("Consolas", 9.0)
        title_font = create_font("Segoe UI", 9.5, bold=True)

        # ── Panel 1: M_irreversibility ────────────────────────────────────────
        self.panel_irreversibility = QtWidgets.QFrame(self)
        self.panel_irreversibility.setObjectName("IrreversibilityPanel")
        self.panel_irreversibility.setStyleSheet(
            "QFrame#IrreversibilityPanel { background:#141a24; border:1px solid #2b384d; border-radius:6px; }"
        )
        irrev_layout = QVBoxLayout(self.panel_irreversibility)
        irrev_layout.setContentsMargins(10, 8, 10, 8)
        irrev_layout.setSpacing(4)

        lbl_irrev_title = QLabel("Oś 1 — M_irreversibility", self.panel_irreversibility)
        lbl_irrev_title.setFont(title_font)
        lbl_irrev_title.setStyleSheet("color:#90caf9;")
        irrev_layout.addWidget(lbl_irrev_title)

        self.lbl_irrev_disclaimer = QLabel(IRREVERSIBILITY_DISCLAIMER, self.panel_irreversibility)
        self.lbl_irrev_disclaimer.setWordWrap(True)
        self.lbl_irrev_disclaimer.setStyleSheet(
            "color:#b0bec5; font-size:11px; padding:3px 6px; "
            "background:#1c2533; border-left:3px solid #64b5f6;"
        )
        irrev_layout.addWidget(self.lbl_irrev_disclaimer)

        grid1 = QGridLayout()
        grid1.setHorizontalSpacing(8)
        grid1.setVerticalSpacing(2)
        self.val_score = QLabel("—", self.panel_irreversibility)
        self.val_confs = QLabel("—", self.panel_irreversibility)
        self.val_fee = QLabel("—", self.panel_irreversibility)
        self.val_bond = QLabel("—", self.panel_irreversibility)
        self.val_params = QLabel("—", self.panel_irreversibility)

        for r, (caption, widget) in enumerate(
            (
                ("score:", self.val_score),
                ("confirmations_btc:", self.val_confs),
                ("fee_sats:", self.val_fee),
                ("fidelity_bond_sats:", self.val_bond),
                ("params_version:", self.val_params),
            )
        ):
            cap_lbl = QLabel(caption, self.panel_irreversibility)
            cap_lbl.setStyleSheet("color:#90a4ae;")
            widget.setFont(mono)
            widget.setStyleSheet("color:#eceff1;")
            widget.setTextInteractionFlags(Qt.TextSelectableByMouse)
            grid1.addWidget(cap_lbl, r, 0)
            grid1.addWidget(widget, r, 1)
        irrev_layout.addLayout(grid1)
        irrev_layout.addStretch(1)

        # ── Panel 2: M_verifiability ──────────────────────────────────────────
        self.panel_verifiability = QtWidgets.QFrame(self)
        self.panel_verifiability.setObjectName("VerifiabilityPanel")
        self.panel_verifiability.setStyleSheet(
            "QFrame#VerifiabilityPanel { background:#141a24; border:1px solid #2b384d; border-radius:6px; }"
        )
        verif_layout = QVBoxLayout(self.panel_verifiability)
        verif_layout.setContentsMargins(10, 8, 10, 8)
        verif_layout.setSpacing(4)

        lbl_verif_title = QLabel("Oś 2 — M_verifiability", self.panel_verifiability)
        lbl_verif_title.setFont(title_font)
        lbl_verif_title.setStyleSheet("color:#a5d6a7;")
        verif_layout.addWidget(lbl_verif_title)

        self.badge_state = QLabel("—", self.panel_verifiability)
        self.badge_state.setFont(create_font("Consolas", 9.5, bold=True))
        self.badge_state.setAlignment(Qt.AlignCenter)
        self.badge_state.setStyleSheet(
            "padding:4px 8px; border-radius:4px; background:#263238; color:#eceff1;"
        )
        verif_layout.addWidget(self.badge_state)

        self.banner_unverified = QLabel(UNVERIFIED_CONTENT_NOTICE, self.panel_verifiability)
        self.banner_unverified.setWordWrap(True)
        self.banner_unverified.setStyleSheet(
            "color:#ffe082; background:#3b2f12; border:1px solid #b58900; "
            "border-radius:4px; padding:4px 6px; font-size:11px;"
        )
        self.banner_unverified.setVisible(False)
        verif_layout.addWidget(self.banner_unverified)

        grid2 = QGridLayout()
        grid2.setHorizontalSpacing(8)
        grid2.setVerticalSpacing(2)
        self.val_mechanism = QLabel("—", self.panel_verifiability)
        self.val_evidence = QLabel("—", self.panel_verifiability)
        self.val_signers = QLabel("—", self.panel_verifiability)

        for r, (caption, widget) in enumerate(
            (
                ("mechanism:", self.val_mechanism),
                ("evidence_ref:", self.val_evidence),
                ("niezależni sygnatariusze:", self.val_signers),
            )
        ):
            cap_lbl = QLabel(caption, self.panel_verifiability)
            cap_lbl.setStyleSheet("color:#90a4ae;")
            widget.setFont(mono)
            widget.setWordWrap(True)
            widget.setStyleSheet("color:#eceff1;")
            widget.setTextInteractionFlags(Qt.TextSelectableByMouse)
            grid2.addWidget(cap_lbl, r, 0)
            grid2.addWidget(widget, r, 1)
        verif_layout.addLayout(grid2)
        verif_layout.addStretch(1)

        outer.addWidget(self.panel_irreversibility, 1)
        outer.addWidget(self.panel_verifiability, 1)

    def clear(self) -> None:
        self.val_score.setText("—")
        self.val_confs.setText("—")
        self.val_fee.setText("—")
        self.val_bond.setText("—")
        self.val_params.setText("—")
        self.badge_state.setText("—")
        self.badge_state.setStyleSheet(
            "padding:4px 8px; border-radius:4px; background:#263238; color:#eceff1;"
        )
        self.banner_unverified.setVisible(False)
        self.val_mechanism.setText("—")
        self.val_evidence.setText("—")
        self.val_signers.setText("—")

    def set_epistemic_mass(self, view: Optional[EpistemicMassView]) -> None:
        if view is None:
            self.clear()
            return

        irrev = view.irreversibility
        self.val_score.setText(f"{irrev.score:.6f}" if irrev.score is not None else "INVALID")
        self.val_confs.setText(str(irrev.confirmations_btc))
        self.val_fee.setText(str(irrev.fee_sats))
        self.val_bond.setText(str(irrev.fidelity_bond_sats))
        self.val_params.setText(irrev.params_version)
        self.lbl_irrev_disclaimer.setText(irrev.disclaimer)

        verif = view.verifiability
        state = verif.state
        style = _STATE_STYLES.get(state, _STATE_STYLES["INVALID"])
        self.badge_state.setText(state)
        self.badge_state.setStyleSheet(f"padding:4px 8px; border-radius:4px; {style}")

        if state == "UNVERIFIED":
            self.banner_unverified.setText(verif.notice or UNVERIFIED_CONTENT_NOTICE)
            self.banner_unverified.setVisible(True)
        elif verif.notice:
            self.banner_unverified.setText(verif.notice)
            self.banner_unverified.setVisible(True)
        else:
            self.banner_unverified.setVisible(False)

        self.val_mechanism.setText(verif.mechanism or "none")
        self.val_evidence.setText(verif.evidence_ref or "none")
        if verif.verified_signers:
            formatted = "\n".join(f"{pk[:16]}...{pk[-8:]}" for pk in verif.verified_signers)
            self.val_signers.setText(formatted)
        else:
            self.val_signers.setText("brak")
