# -*- coding: utf-8 -*-
"""Veritas Notary Widget — thin, responsive, fail-closed GUI over `veritas-lite>=1.2.2,<2.0.0`.

License: Apache-2.0 (see LICENSE and NOTICE).

All cryptographic primitives, BIP-340 Schnorr signing/verification, strict JSON parsing,
RFC 6962 Merkle batching, OP_RETURN construction, CHECK-V1, manifests, and audit trails
are delegated exclusively to Layer 1 `veritas_lite`.
"""
from __future__ import annotations

from .controller import (
    BatchResult,
    ChainAuditResult,
    EpistemicMassView,
    IRREVERSIBILITY_DISCLAIMER,
    IrreversibilityView,
    KEY_DOMAIN_NOTE,
    KeyInfo,
    NotaryController,
    OperationCancelledError,
    PqcKeyInfo,
    RFC3161_DISCLAIMER,
    Rfc3161Result,
    SealResult,
    VerifiabilityView,
    VerifyResult,
    require_veritas_lite_v113,
    require_veritas_lite_v122,
)

__all__ = [
    "BatchResult",
    "ChainAuditResult",
    "EpistemicMassView",
    "IRREVERSIBILITY_DISCLAIMER",
    "IrreversibilityView",
    "KEY_DOMAIN_NOTE",
    "KeyInfo",
    "NotaryController",
    "OperationCancelledError",
    "PqcKeyInfo",
    "RFC3161_DISCLAIMER",
    "Rfc3161Result",
    "SealResult",
    "VerifiabilityView",
    "VerifyResult",
    "require_veritas_lite_v113",
    "require_veritas_lite_v122",
    "run_notary_widget",
]


def run_notary_widget(initial_path: str | None = None, *, compact: bool = False) -> int:
    """Launch the standalone Veritas Notary Widget Qt application."""
    from .widget import run_notary_widget as _run

    return _run(initial_path=initial_path, compact=compact)
