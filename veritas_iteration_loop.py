# -*- coding: utf-8 -*-
"""Thin Single-Source-of-Truth re-export shim for `veritas_lite.veritas_iteration_loop`.

License: Apache-2.0 (see LICENSE and NOTICE).
"""
from __future__ import annotations

from _veritas_lite_bridge import ensure_veritas_lite

ensure_veritas_lite()

from veritas_lite.veritas_iteration_loop import (  # noqa: E402, F401
    FLIGHT_RECORDER_SCHEMA,
    GENESIS_PARENT_HASH,
    KDF_NOTE,
    SETTLED_VERIFIABILITY_STATES,
    STEP_SIG_SCHEME_V1,
    VERIFIABILITY_CHALLENGED,
    VERIFIABILITY_UNVERIFIED,
    AnteriorIterationLoop,
    IterationLoopError,
    IterationStep,
    advance,
    append_step_jsonl,
    canonical_seal_bytes,
    load_chain_jsonl,
    sha256_hex,
    transition_verifiability,
    verify_chain,
    verify_chain_jsonl,
)

__all__ = [
    "AnteriorIterationLoop",
    "FLIGHT_RECORDER_SCHEMA",
    "GENESIS_PARENT_HASH",
    "IterationLoopError",
    "IterationStep",
    "KDF_NOTE",
    "SETTLED_VERIFIABILITY_STATES",
    "STEP_SIG_SCHEME_V1",
    "VERIFIABILITY_CHALLENGED",
    "VERIFIABILITY_UNVERIFIED",
    "advance",
    "append_step_jsonl",
    "canonical_seal_bytes",
    "load_chain_jsonl",
    "sha256_hex",
    "transition_verifiability",
    "verify_chain",
    "verify_chain_jsonl",
]
