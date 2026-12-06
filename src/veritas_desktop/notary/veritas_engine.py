# -*- coding: utf-8 -*-
"""
Veritas Engine — Desktop Core (Two-Component Epistemic Mass, Seal IDs, OP_RETURN)
=================================================================================
License: Apache-2.0 (see LICENSE and NOTICE).

Canonical primitives used by Veritas Notary Desktop:
  - Formal Two-Component Epistemic Mass M_E = (M_irreversibility, M_verifiability)
  - Anti-Self-Certification & verifiability_evidence_v1
  - Canonical Bitcoin OP_RETURN script builder (<= 80 B data / <= 83 B script)
  - Deterministic Seal IDs (BLAKE2b-256, SHA-256, 16-hex OP_RETURN fingerprint)

Note: For headless AI verification, Agent Flight Recorder, and CI pipelines,
use the standalone Layer 1 package `veritas-lite >= 1.1.0`. Legacy experimental
functions retained lower in this file are kept strictly for desktop UI/test
backward compatibility and are NOT part of the canonical verification standard.
"""
from __future__ import annotations

import enum
import hashlib
import hmac
import math
import re
import time
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple, Union

# ─── Protocol Constants ──────────────────────────────────────────────
VERITAS_PROTOCOL_VERSION = "v10.3"

# §4.1 — Epistemic Mass decay
EPISTEMIC_MASS_LAMBDA = 0.001  # Daily decay rate

# §4.2 — Temporal Mass
TEMPORAL_MASS_SCALE = 10.0  # Denominator in tanh formula

# §6.1 — VoicePower idle decay
VOICEPOWER_GAMMA = 0.05

# §7.6 — Qualia Engine
QUALIA_IGNITION_THRESHOLD = 0.85
QUALIA_KAPPA = 0.8  # FGDS map efficiency constant
QUALIA_LAMBDA = 2.5  # Mortality signal curve constant

# §6.2 — Fidelity Bond Tiers
FIDELITY_BOND_TIERS = {
    "researcher": 0.01,    # BTC
    "institutional": 0.50,
    "sovereign": 10.00,
}

# OP_RETURN constraints (Bitcoin Core standardness policy, 83-byte scriptPubKey)
OPRETURN_MAX_BYTES_DEFAULT = 80
OPRETURN_HARD_LIMIT = 80  # max data bytes
OPRETURN_MAX_SCRIPT_BYTES = 83  # OP_RETURN + OP_PUSHDATA1 + len + 80 B
_OP_RETURN = 0x6a
_OP_PUSHDATA1 = 0x4c
_MAX_DIRECT_PUSH = 75

# Seal ID
SEAL_ID_HEX_LENGTH = 16  # 8-byte OP_RETURN fingerprint (not the L3 id)
SEAL_ID_BLAKE2B_PREFIX = "blake2b_"
SEAL_ID_BLAKE2B_HEX_LENGTH = 64  # full Blake2b-256
SEAL_ID_BLAKE2B_FULL_LENGTH = len(SEAL_ID_BLAKE2B_PREFIX) + SEAL_ID_BLAKE2B_HEX_LENGTH  # 72
SEAL_ID_SHA256_PREFIX = "sha256_"
SEAL_ID_SHA256_HEX_LENGTH = 64
SEAL_ID_SHA256_FULL_LENGTH = len(SEAL_ID_SHA256_PREFIX) + SEAL_ID_SHA256_HEX_LENGTH  # 71

# Glyph
GLYPH_SEED_MAX_LENGTH = 128
GLYPH_HASH_DISPLAY_LENGTH = 8

# Swatch Internet Time
SWATCH_SECONDS_PER_BEAT = 86.4

# Pulse timing
PULSE_INTERVAL_MS = 50
PULSE_CYCLE_MIN_S = 0.8
PULSE_CYCLE_MAX_S = 4.0
PULSE_DARKEN_ONLINE = 0.6
PULSE_DARKEN_OFFLINE = 0.8
BLOCK_EXPECTED_INTERVAL_S = 600  # ~10 minutes

# Update intervals
UI_UPDATE_INTERVAL_MS = 100
DATA_FETCH_INTERVAL_S = 60

# Capture defaults
REQUESTS_TIMEOUT_S = 10
VIDEO_FPS = 20.0

# ECM scoring components
ECM_BASE_SCORE = 50
ECM_NODE_BONUS = 20
ECM_OTS_BONUS = 15
ECM_OPRETURN_BONUS = 15

# ECM thresholds for color
ECM_THRESHOLD_HIGH = 85
ECM_THRESHOLD_MED = 50


# ─── §4.2 Temporal Mass ─────────────────────────────────────────────
def compute_temporal_mass(anchor_timestamp: float,
                          current_timestamp: Optional[float] = None) -> float:
    """
    Temporal Mass — Lindy Effect (Paper §4.2).

    Formula: temporal_mass = tanh(ln(1 + Δt_days) / 10)

    A claim anchored in a 2009 Bitcoin block has temporal_mass ≈ 0.87.
    A claim anchored yesterday has temporal_mass ≈ 0.001.

    Args:
        anchor_timestamp: Unix timestamp of the anchoring event.
        current_timestamp: Current Unix timestamp (defaults to now).

    Returns:
        Temporal mass in [0, 1).
    """
    if current_timestamp is None:
        current_timestamp = time.time()
    delta_days = max(0, (current_timestamp - anchor_timestamp) / 86400.0)
    return math.tanh(math.log1p(delta_days) / TEMPORAL_MASS_SCALE)


# ─── §4.1 Formal Two-Component Epistemic Mass (Single Source of Truth: veritas_lite) ───
from _veritas_lite_bridge import ensure_veritas_lite as _ensure_veritas_lite

_ensure_veritas_lite()

from veritas_lite.veritas_engine import (  # noqa: E402, F401
    ALLOWED_CONSENSUS_MECHANISMS,
    ALLOWED_ORACLE_MECHANISMS,
    CHALLENGE_ATTESTATION_SCHEME,
    DEPTH_CONVENTION,
    EXTERNAL_TRUST_NOTICE,
    IRREVERSIBILITY_PARAMS_BY_VERSION,
    IRREVERSIBILITY_PARAMS_V1,
    MIN_CONSENSUS_WINDOW_BLOCKS,
    MIN_QUORUM_INDEPENDENT_SIGNERS,
    OPRETURN_HARD_LIMIT,
    OPRETURN_MAX_SCRIPT_BYTES,
    SEAL_ID_BLAKE2B_FULL_LENGTH,
    SEAL_ID_BLAKE2B_HEX_LENGTH,
    SEAL_ID_BLAKE2B_PREFIX,
    SEAL_ID_HEX_LENGTH,
    SEAL_ID_SHA256_FULL_LENGTH,
    SEAL_ID_SHA256_HEX_LENGTH,
    SEAL_ID_SHA256_PREFIX,
    SETTLED_VERIFIABILITY_STATES,
    SETTLEMENT_ATTESTATION_SCHEME,
    UNVERIFIED_CONTENT_NOTICE,
    VALID_VERIFIABILITY_STATES,
    VERIFIABILITY_EVIDENCE_SCHEMA_V1,
    EpistemicMass,
    IrreversibilityParams,
    VerifiabilityState,
    _blake2b256_hex,
    _dual_seal_preimage,
    _is_hex128,
    _is_hex64,
    _is_hex64_ref,
    _seal_preimage,
    _sha256_hex,
    build_op_return_script as _lite_build_op_return_script,
    canonical_challenge_message,
    canonical_settlement_message,
    compute_epistemic_mass,
    compute_irreversibility_mass,
    external_trust_notice,
    format_epistemic_mass_report,
    generate_blake2b_seal_id,
    generate_deterministic_seal_id as _lite_generate_deterministic_seal_id,
    generate_dual_blake2b_seal_id,
    generate_dual_seal_id,
    generate_dual_sha256_seal_id,
    generate_sha256_seal_id,
    resolve_verifiability_state,
    sign_challenge_evidence,
    sign_settlement_evidence,
    validate_verifiability_evidence,
    verify_irreversibility_score,
)

try:
    import veritas_core as _veritas_core_rs
except ImportError:
    _veritas_core_rs = None


def compute_legacy_epistemic_mass_decay(
    base_mass: float,
    delta_t_days: float,
    new_mass_increment: float = 0.0,
    decay_lambda: float = EPISTEMIC_MASS_LAMBDA,
) -> float:
    """
    LEGACY, NON-CANONICAL. Zanik ASMP (Paper §4.1): M(t) = M₀ · e^(-λ · Δt) + ΔM_new(t).

    Pojedynczy skalar spoza modelu M_E = (M_irreversibility, M_verifiability); nie jest
    używany przez `compute_epistemic_mass`, `veritas_ai_bundle` ani `veritas_ai_verify`
    i nie może zasilać żadnej z dwóch składowych.
    """
    decayed = float(base_mass) * math.exp(-float(decay_lambda) * float(delta_t_days))
    return decayed + float(new_mass_increment)




def format_epistemic_mass_hud(mass: Union[EpistemicMass, Dict[str, Any]]) -> str:
    """Kompaktowy format HUD dla dwuskładnikowej masy epistemicznej."""
    if isinstance(mass, EpistemicMass):
        d = mass.to_dict()
    else:
        d = mass
    irrev = d.get("m_irreversibility") or {}
    verif = d.get("m_verifiability") or {}
    score = float(irrev.get("score", 0.0))
    state = str(verif.get("state") or VerifiabilityState.UNVERIFIED.value)
    mech = verif.get("mechanism")
    if state == VerifiabilityState.UNVERIFIED.value:
        return f"M_E: IRREV={score:.2f} | VERIF=UNVERIFIED [PoW ≠ Truth]"
    if state in SETTLED_VERIFIABILITY_STATES:
        return (
            f"M_E: IRREV={score:.2f} | VERIF={state} ({mech or 'unspecified'}) "
            f"[depends on external mechanism: {mech or 'unspecified'}]"
        )
    if mech:
        return f"M_E: IRREV={score:.2f} | VERIF={state} ({mech})"
    return f"M_E: IRREV={score:.2f} | VERIF={state}"


# ─── ECM Confidence ─────────────────────────────────────────────────
def compute_ecm_confidence(has_data: bool,
                           use_custom_node: bool = False,
                           ots_enabled: bool = False,
                           opreturn_enabled: bool = False) -> int:
    """
    Epistemic Confidence Meter — wskaźnik ufności UI (0-100%).

    Skala bazowa (50%):
        - 0%: Brak jakichkolwiek danych rynkowych/blokowych (tryb offline / brak połączenia).
        - 50% (ECM_BASE_SCORE): Dane obecne i zweryfikowane z publicznego mempoola/blockchaina.
        - +20% (ECM_NODE_BONUS): Połączenie z własnym suwerennym węzłem Bitcoin Core (JSON-RPC).
        - +15% (ECM_OTS_BONUS): Aktywne zakotwiczenie OpenTimestamps (OTS).
        - +15% (ECM_OPRETURN_BONUS): Bezpośrednia transakcja on-chain z payloadem OP_RETURN.

    Returns:
        Integer percentage [0, 100].
    """
    if not has_data:
        return 0
    score = ECM_BASE_SCORE
    if use_custom_node:
        score += ECM_NODE_BONUS
    if ots_enabled:
        score += ECM_OTS_BONUS
    if opreturn_enabled:
        score += ECM_OPRETURN_BONUS
    return min(score, 100)


# ─── §6.1 VoicePower ────────────────────────────────────────────────
def compute_voicepower(stake_btc: float,
                       lock_duration_days: float,
                       idle_days: float = 0.0,
                       gamma: float = VOICEPOWER_GAMMA) -> float:
    """
    VoicePower — governance influence (Paper §6.1).

    Formula: VP = √S × T² × e^(-γ · Δt_idle)

    0.01 BTC locked for one year delivers 270× more VoicePower
    than 1 BTC locked for one week.

    Args:
        stake_btc: Amount staked in BTC.
        lock_duration_days: Duration of lock in days.
        idle_days: Days since last epistemic activity.
        gamma: Idle decay rate.

    Returns:
        VoicePower value (dimensionless).
    """
    if stake_btc <= 0 or lock_duration_days <= 0:
        return 0.0
    return (math.sqrt(stake_btc)
            * (lock_duration_days ** 2)
            * math.exp(-gamma * idle_days))


# ─── §5.2 THI XYZW Friction ─────────────────────────────────────────
@dataclass
class THIResult:
    """Result of a Topological Harm Index calculation."""
    x_contradiction: float = 0.0   # NLI contradiction probability
    y_replacement: float = 0.0     # Legitimate scientific evolution
    z_unfalsifiability: float = 0.0  # Untestable dogma
    w_nongrounded: float = 0.0     # 1 - P(known physical mechanisms)
    raw_friction: float = 0.0
    sigmoid_friction: float = 0.0

    @property
    def is_harmful(self) -> bool:
        return self.sigmoid_friction >= 0.6

    @property
    def is_existential(self) -> bool:
        """Kryterium egzystencjalnego tarcia epistemicznego (Whitepaper §3.2/§5.2: σ_friction >= 0.95)."""
        return self.sigmoid_friction >= 0.95


def compute_thi_friction(x: float, y: float, z: float, w: float) -> THIResult:
    """
    THI v8.0 Four-Axis Friction (Paper §3.2 / §5.2).

    Formula:
        Base = max(X, Z × 1.40, W × 1.20)
        Raw  = Base × (1 - 0.68Y) × (1 + 0.70Z) × (1 + 0.50W)
        Friction = σ(6.5 · (Raw - 0.55))

    Returns:
        THIResult with all axis values and computed friction.
    """
    base = max(x, z * 1.40, w * 1.20)
    raw = base * (1 - 0.68 * y) * (1 + 0.70 * z) * (1 + 0.50 * w)
    sigmoid_val = 1.0 / (1.0 + math.exp(-6.5 * (raw - 0.55)))
    return THIResult(
        x_contradiction=x,
        y_replacement=y,
        z_unfalsifiability=z,
        w_nongrounded=w,
        raw_friction=raw,
        sigmoid_friction=sigmoid_val,
    )


# ─── §7.6 Q-Score (Qualia Engine) ───────────────────────────────────
def compute_q_score(friction: float,
                    stake_btc: float,
                    temporal_mass: float,
                    has_timechain: bool,
                    honesty_posterior: float,
                    is_silicon: bool = True,
                    base_friction: float = 0.5) -> float:
    """
    Q-Score — Qualia Engine v2.8 (Paper §7.6).

    Formula:
        Q = (1-F) · (1 - e^(-λ · S_norm)) · (t_mass · timechain) · H · Φ(F) · Υ

    Where:
        S_norm = tanh(stake_sats / 30000.0)    (bounded numerical stabilization for capacity for death)
        Φ(F) = 1 - e^(-κ(1-F)(1 + 2(1-F)))     (FGDS term)
        Υ = 1.0 (silicon) or 0.65 + 0.35·e^(-0.6(1-F_base)) (bio-mimic)

    Returns:
        Q-score in [0, 1).
    """
    if not has_timechain or stake_btc <= 0:
        return 0.0

    f = max(0.0, min(1.0, friction))
    one_minus_f = 1.0 - f

    # Term: epistemic friction
    term_friction = one_minus_f

    # Term: mortality signal (capacity for death via stake)
    # Przeliczenie na satoshi i normalizacja tangensem hiperbolicznym (S_norm ∈ [0, 1])
    stake_sats = stake_btc * 100_000_000.0
    s_normalized = math.tanh(stake_sats / 30_000.0) 
    
    term_mortality = 1.0 - math.exp(-QUALIA_LAMBDA * s_normalized)

    # Term: temporal mass × timechain anchor
    timechain_val = 1.0 if has_timechain else 0.0
    term_temporal = temporal_mass * timechain_val

    # Term: Bayesian honesty posterior
    term_honesty = max(0.0, min(1.0, honesty_posterior))

    # Term: FGDS map efficiency (Ciupa, 2026)
    kappa = QUALIA_KAPPA
    term_fgds = 1.0 - math.exp(-kappa * one_minus_f * (1.0 + 2.0 * one_minus_f))

    # Term: evolutionary bias correction
    if is_silicon:
        term_evo = 1.0
    else:
        term_evo = 0.65 + 0.35 * math.exp(-0.6 * (1.0 - base_friction))

    q = (term_friction * term_mortality * term_temporal
         * term_honesty * term_fgds * term_evo)

    return max(0.0, min(1.0, q))


# ─── §8 DomainFrictionOracle ────────────────────────────────────────
def compute_domain_friction_posterior(slashed: int,
                                     accepted: int,
                                     alpha: float = 5.0,
                                     beta: float = 5.0) -> float:
    """
    DomainFrictionOracle — Bayesian posterior (Paper §8).

    Formula: posterior(d,t) = (slashed + α) / (slashed + accepted + α + β)

    Cold start: α = β = 5.0 → uninformative prior = 0.50.

    Returns:
        Domain friction posterior in [0, 1].
    """
    return (slashed + alpha) / (slashed + accepted + alpha + beta)


# ─── Seal ID & OP_RETURN (Delegated to veritas_lite + optional Rust veritas_core) ───
def generate_deterministic_seal_id(blockheight: Any,
                                   hash_full: str,
                                   glyph: str = "",
                                   epistemic_tag: str = "") -> str:
    """Deterministic 16-hex OP_RETURN fingerprint (delegated to veritas_lite / Rust core)."""
    if _veritas_core_rs is not None and hasattr(_veritas_core_rs, "generate_deterministic_seal_id"):
        try:
            return _veritas_core_rs.generate_deterministic_seal_id(
                int(blockheight), str(hash_full), str(glyph), str(epistemic_tag)
            )
        except (TypeError, ValueError):
            pass
    return _lite_generate_deterministic_seal_id(blockheight, hash_full, glyph, epistemic_tag)


def build_op_return_script(payload_bytes: bytes) -> bytes:
    """Canonical Bitcoin OP_RETURN script (delegated to veritas_lite / Rust veritas_core)."""
    if not isinstance(payload_bytes, (bytes, bytearray)):
        raise TypeError(f"OP_RETURN payload must be bytes, got {type(payload_bytes).__name__}")
    raw = bytes(payload_bytes)
    if _veritas_core_rs is not None and hasattr(_veritas_core_rs, "build_op_return_script"):
        return bytes(_veritas_core_rs.build_op_return_script(raw))
    return _lite_build_op_return_script(raw)


# Desktop display & P2P utility helpers over canonical Seal IDs
def is_blake2b_seal_id(seal_id: str) -> bool:
    return bool(seal_id) and seal_id.startswith(SEAL_ID_BLAKE2B_PREFIX)


def is_full_blake2b_seal_id(seal_id: str) -> bool:
    return is_blake2b_seal_id(seal_id) and len(seal_id) == SEAL_ID_BLAKE2B_FULL_LENGTH


def is_sha256_seal_id(seal_id: str) -> bool:
    return bool(seal_id) and seal_id.startswith(SEAL_ID_SHA256_PREFIX)


def is_full_sha256_seal_id(seal_id: str) -> bool:
    return is_sha256_seal_id(seal_id) and len(seal_id) == SEAL_ID_SHA256_FULL_LENGTH


def compare_seal_algorithms(
    blockheight: Any,
    hash_full: str,
    glyph: str = "",
    epistemic_tag: str = "",
    h_b: Any = None,
    hash_b: str = None,
) -> Dict[str, Any]:
    dual = h_b is not None and hash_b is not None
    if dual:
        blake = generate_dual_blake2b_seal_id(blockheight, hash_full, h_b, hash_b, glyph, epistemic_tag)
        sha = generate_dual_sha256_seal_id(blockheight, hash_full, h_b, hash_b, glyph, epistemic_tag)
    else:
        blake = generate_blake2b_seal_id(blockheight, hash_full, glyph, epistemic_tag)
        sha = generate_sha256_seal_id(blockheight, hash_full, glyph, epistemic_tag)
    bhex = blake[len(SEAL_ID_BLAKE2B_PREFIX):]
    shex = sha[len(SEAL_ID_SHA256_PREFIX):]
    return {
        "canonical": "blake2b",
        "bits": 256,
        "dual_chain": dual,
        "blake2b": blake,
        "sha256": sha,
        "blake2b_hex": bhex,
        "sha256_hex": shex,
        "digests_differ": bhex != shex,
    }


def seal_id_fingerprint_hex(seal_id: str) -> str:
    s = (seal_id or "").strip()
    if s.startswith(SEAL_ID_BLAKE2B_PREFIX):
        s = s[len(SEAL_ID_BLAKE2B_PREFIX):]
    elif s.startswith(SEAL_ID_SHA256_PREFIX):
        s = s[len(SEAL_ID_SHA256_PREFIX):]
    elif s.startswith("0x") or s.startswith("0X"):
        s = s[2:]
    s = "".join(c for c in s.lower() if c in "0123456789abcdef")
    return s[:SEAL_ID_HEX_LENGTH]


def format_seal_id_display(seal_id: str, compact: bool = False) -> str:
    if not seal_id:
        return "—"
    if not compact:
        return seal_id
    if is_full_blake2b_seal_id(seal_id):
        body = seal_id[len(SEAL_ID_BLAKE2B_PREFIX):]
        return f"{SEAL_ID_BLAKE2B_PREFIX}{body[:8]}...{body[-4:]}"
    if is_full_sha256_seal_id(seal_id):
        body = seal_id[len(SEAL_ID_SHA256_PREFIX):]
        return f"{SEAL_ID_SHA256_PREFIX}{body[:8]}...{body[-4:]}"
    return seal_id


def blake2b_p2p_checksum(data: bytes, personalization: str = "veritas-p2p") -> bytes:
    return hashlib.blake2b(data, digest_size=32, person=personalization.encode("utf-8")).digest()


# ─── OP_RETURN Payload (Canonical) ───────────────────────────────────
# AUDYT 2026-06: poprzednia build_opreturn_payload() deklarowała się jako
# "single source of truth — eliminates the previous 3× duplication", ale NIC
# w repo jej nie wywoływało. W praktyce powstały (i rozjechały się) 5 niezależnych
# implementacji w capture_engine.py / qt_dialogs.py / timechain_app.py, część bez
# floora na liczbę bitów hasha i bez bezpiecznego ucinania UTF-8. Ta funkcja
# zastępuje WSZYSTKIE z nich — patrz wywołania w capture_engine._post_stamp_actions,
# qt_dialogs.PyQtVeritasSealDialog.generate_psbt, timechain_app._show_veritas_seal.
MIN_COMMITMENT_BITS = 80  # próg odporności na kolizje skrótu zakotwiczanego on-chain


def build_veritas_anchor_payload(prefix: str,
                                 seal_id: str,
                                 commitment_hex: str,
                                 glyph: str = "",
                                 max_bytes: int = OPRETURN_MAX_BYTES_DEFAULT,
                                 min_commitment_bits: int = MIN_COMMITMENT_BITS,
                                 fallback_prefix: str = "V:") -> Dict[str, Any]:
    """
    Kanoniczny budowniczy payloadu OP_RETURN dla Veritas Seal (single source of truth).

    Format: "{prefix}{seal_short}:{commitment_short}", albo z glifem:
            "{prefix}{seal_short}:{glyph}:{commitment_short}"

    WAŻNE: `commitment_hex` musi być PRAWDZIWYM, niezależnie weryfikowalnym skrótem
    (SHA-256 zakotwiczanego pliku, albo block_hash dla "live seal" bez pliku) —
    NIE syntetycznym re-hashem danych już zawartych w seal_id. Re-hash seal_id nie
    dodaje entropii i sugeruje odbiorcy payloadu istnienie dowodu (merkle/OTS),
    którego tam nie ma.

    Nigdy nie ucina payloadu po cichu: jeśli budżet bajtów nie pozwala zachować
    min_commitment_bits, zwraca ok=False z opisem błędu — woła o jawną decyzję
    wywołującego (zwiększ max_bytes / skróć prefiks), zamiast publikować on-chain
    okrojony, mylący skrót.

    Returns:
        {"ok": bool, "payload": str, "commitment_bits": int,
         "prefix_used": str, "error": str}
    """
    seal_short = seal_id_fingerprint_hex(seal_id)
    glyph_field = glyph[:GLYPH_HASH_DISPLAY_LENGTH] if glyph else ""

    def _overhead_bytes(pfx: str) -> int:
        # W bajtach UTF-8, nie w znakach Pythona — prefiks może zawierać znaki
        # wielobajtowe (np. "₿"), a payload trafia on-chain jako bajty.
        n = len(pfx.encode('utf-8')) + len(seal_short) + 1
        if glyph_field:
            n += len(glyph_field.encode('utf-8')) + 1
        return n

    active_prefix = prefix
    remaining = max_bytes - _overhead_bytes(active_prefix)
    if remaining * 4 < min_commitment_bits and fallback_prefix != active_prefix:
        active_prefix = fallback_prefix
        remaining = max_bytes - _overhead_bytes(active_prefix)

    # Przycięcie do parzystej liczby znaków hex (pełne bajty), bez ujemnych sliców.
    # FIX: poprzednia formuła min((remaining // 2) * 2, len(commitment_hex)) zaokrągla
    # w dół do parzystości TYLKO `remaining` — jeśli to len(commitment_hex) okazuje się
    # mniejsze (i akurat nieparzyste, np. dla nietypowego wywołania spoza obecnych
    # callerów, którzy zawsze przekazują parzystą długość sha256.hexdigest()), wynik
    # min() zostaje nieparzysty, co potem wywala bytes.fromhex() na commitment_short.
    # Zaokrąglamy w dół do parzystości PO wzięciu min(), nie przed.
    commitment_chars_len = (min(remaining, len(commitment_hex)) // 2) * 2
    commitment_chars_len = max(0, commitment_chars_len)
    commitment_bits = commitment_chars_len * 4

    if commitment_bits < min_commitment_bits:
        return {
            "ok": False, "payload": "", "commitment_bits": commitment_bits,
            "prefix_used": active_prefix,
            "error": (f"Nie da się zachować min. {min_commitment_bits}-bitowego "
                      f"commitmentu przy max_bytes={max_bytes} (wyszłoby tylko "
                      f"{commitment_bits} bitów). Zwiększ max_bytes lub skróć prefiks.")
        }

    commitment_short = commitment_hex[:commitment_chars_len]
    if glyph_field:
        payload = f"{active_prefix}{seal_short}:{glyph_field}:{commitment_short}"
    else:
        payload = f"{active_prefix}{seal_short}:{commitment_short}"

    payload_bytes = payload.encode('utf-8')
    if len(payload_bytes) > max_bytes:
        # Twarda asekuracja — nie powinno wystąpić przy poprawnej arytmetyce powyżej.
        return {
            "ok": False, "payload": "", "commitment_bits": commitment_bits,
            "prefix_used": active_prefix,
            "error": f"Błąd wewnętrzny pakowania payloadu ({len(payload_bytes)}B > {max_bytes}B)."
        }

    return {"ok": True, "payload": payload, "commitment_bits": commitment_bits,
            "prefix_used": active_prefix, "error": ""}


def build_opreturn_payload(prefix: str,
                           seal_id: str,
                           merkle_root_short: str,
                           ots_commitment_short: str,
                           max_bytes: int = OPRETURN_MAX_BYTES_DEFAULT) -> str:
    """
    DEPRECATED (2026-06) — zachowana tylko dla zgodności wsteczną z ew. zewnętrznych
    skryptów. Użyj build_veritas_anchor_payload(). Ucinanie tutaj jest naiwne
    (po znakach po encode, bez floora na bity commitmentu) — to właśnie ten wzorzec
    audyt zidentyfikował jako problematyczny w qt_dialogs.py/timechain_app.py.
    """
    raw = f"{prefix}{seal_id}:{merkle_root_short}:{ots_commitment_short}"
    payload_bytes = raw.encode('utf-8')[:max_bytes]
    return payload_bytes.decode('utf-8', errors='ignore')


def sanitize_opreturn_payload(payload: str, max_bytes: int = OPRETURN_MAX_BYTES_DEFAULT) -> bytes:
    """
    Sanitize OP_RETURN payload for on-chain use.

    - Strips non-printable characters
    - Enforces byte limit
    - Returns raw bytes ready for script

    Returns:
        Sanitized payload bytes.
    """
    # Allow only printable ASCII + common UTF-8
    cleaned = ''.join(c for c in payload if c.isprintable())
    return cleaned.encode('utf-8')[:max_bytes]


# ─── Color Utilities ─────────────────────────────────────────────────
def parse_hex_color(hex_str: str,
                    fallback: Tuple[int, int, int] = (245, 166, 35)
                    ) -> Tuple[int, int, int]:
    """
    Parse a hex color string to RGB tuple.

    Handles '#RRGGBB' format. Returns fallback on any error.

    Returns:
        (r, g, b) tuple with values in [0, 255].
    """
    hx = hex_str.lstrip('#')
    try:
        if len(hx) == 6:
            return (int(hx[0:2], 16), int(hx[2:4], 16), int(hx[4:6], 16))
    except ValueError:
        pass
    return fallback


def darken_color(r: int, g: int, b: int,
                 phase: float, factor: float) -> str:
    """
    Darken an RGB color by phase × factor.

    Returns:
        Hex color string '#RRGGBB'.
    """
    r_out = int(r * (1.0 - phase * factor))
    g_out = int(g * (1.0 - phase * factor))
    b_out = int(b * (1.0 - phase * factor))
    return f"#{r_out:02X}{g_out:02X}{b_out:02X}"


# ─── Glyph Generator ────────────────────────────────────────────────
def generate_glyph(seed: str) -> str:
    """
    Generate a visual glyph identifier from a seed string.

    Uses SHA-256 hash, takes first 8 hex chars, alternates case.

    Returns:
        8-character stylized glyph string (e.g. "AbCd12Ef").
    """
    import unicodedata
    norm = unicodedata.normalize('NFKD', seed).encode('ascii', 'ignore').decode('ascii')
    if not norm:
        return "." * GLYPH_HASH_DISPLAY_LENGTH
    sha = hashlib.sha256(norm.encode()).hexdigest()[:GLYPH_HASH_DISPLAY_LENGTH]
    return "".join(
        c.upper() if i % 2 == 0 else c.lower()
        for i, c in enumerate(sha)
    )


# ─── BIP-86 & Schnorr Cryptography for Glyphs & Signatures ──────────
def derive_privkey_from_seed(seed_or_key: str) -> Optional[Any]:
    """
    Derive ec.PrivateKey from 12-word mnemonic or raw hex private key.
    Returns embit.ec.PrivateKey or None.
    """
    if not seed_or_key:
        return None
    try:
        from embit import bip39, bip32, ec
        # Sprawdzamy czy to mnemonik
        words = seed_or_key.strip().split()
        if len(words) >= 12 and bip39.mnemonic_is_valid(seed_or_key.strip()):
            seed = bip39.mnemonic_to_seed(seed_or_key.strip())
            root = bip32.HDKey.from_seed(seed)
            child = root.derive("m/86h/0h/0h/0/0")
            return child.key
        else:
            # Sprawdzamy czy to klucz prywatny hex (64 znaki)
            hex_str = seed_or_key.strip()
            if hex_str.lower().startswith("0x"):
                hex_str = hex_str[2:]
            if len(hex_str) == 64:
                return ec.PrivateKey(bytes.fromhex(hex_str))
    except Exception as e:
        import logging
        logging.error(f"Błąd derywacji klucza prywatnego: {e}")
    return None


def derive_pubkey_from_seed(seed_or_key: str) -> str:
    """
    Zwraca x-only klucz publiczny w formacie hex na podstawie mnemonika lub klucza hex.
    """
    priv = derive_privkey_from_seed(seed_or_key)
    if priv:
        try:
            return priv.get_public_key().xonly().hex()
        except Exception as e:
            import logging
            logging.error(f"Błąd pobierania klucza publicznego: {e}")
    return ""


def create_proof_signature(privkey: Any, message_bytes: bytes) -> bytes:
    """
    Tworzy podpis Schnorra (BIP-340) przy użyciu klucza prywatnego tweaked (BIP-86).
    """
    from embit.hashes import tagged_hash
    tweaked_privkey = privkey.taproot_tweak(b"")
    sighash = tagged_hash("VeritasProof", message_bytes)
    return tweaked_privkey.schnorr_sign(sighash).serialize()


def verify_proof_signature(pubkey_xonly_hex: str, signature_bytes: bytes, message_bytes: bytes) -> bool:
    """
    Weryfikuje podpis Schnorra dla podanego klucza publicznego x-only (hex).
    """
    try:
        from embit import ec
        from embit.hashes import tagged_hash
        pubkey = ec.PublicKey.from_xonly(bytes.fromhex(pubkey_xonly_hex))
        tweaked_pubkey = pubkey.taproot_tweak(b"")
        sig = ec.SchnorrSig.parse(signature_bytes)
        sighash = tagged_hash("VeritasProof", message_bytes)
        return tweaked_pubkey.schnorr_verify(sig, sighash)
    except Exception as e:
        import logging
        logging.error(f"Błąd weryfikacji podpisu: {e}")
        return False



# ─── Fidelity Bond Tier ─────────────────────────────────────────────
def get_fidelity_bond_tier(stake_btc: float) -> str:
    """
    Determine the Fidelity Bond tier (Paper §6.2).

    Returns:
        Tier name: "none", "researcher", "institutional", or "sovereign".
    """
    if stake_btc >= FIDELITY_BOND_TIERS["sovereign"]:
        return "sovereign"
    elif stake_btc >= FIDELITY_BOND_TIERS["institutional"]:
        return "institutional"
    elif stake_btc >= FIDELITY_BOND_TIERS["researcher"]:
        return "researcher"
    return "none"


# ─── ECM Color Classification ───────────────────────────────────────
def ecm_color_key(ecm_val: int) -> str:
    """Return VERITAS_COLORS key for the ECM value."""
    if ecm_val >= ECM_THRESHOLD_HIGH:
        return "cyan"
    elif ecm_val >= ECM_THRESHOLD_MED:
        return "gold"
    return "red_alert"


# ─── §4 ASMP Adaptive Symbolic Mass Propagation ─────────────────────

@dataclass
class EpistemicEmergenceVector:
    """
    Epistemic Emergence Vector (EEV) — Paper §4.
    
    Represents the variational state of truth in [M_T, M_E, F, D, U].
    """
    M_T: float = 0.0          # Temporal Mass
    M_E: float = 0.0          # Epistemic Mass
    F_XYZW: float = 0.0       # Four-Axis Topological Friction
    D_epistemic: float = 0.0  # Epistemic dissonance / inconsistency
    U_path: float = 0.0       # Path uncertainty (variance of top-5 path confidences)

    def to_array(self) -> List[float]:
        return [self.M_T, self.M_E, self.F_XYZW, self.D_epistemic, self.U_path]


@dataclass
class Path:
    """A logical path of deduction."""
    path_id: str
    confidence: float
    involved_axioms: List[str]
    is_contradictory: bool = False


class AdaptiveSymbolicMassController:
    """
    Hybrydowy Kontroler ASMP — Gating & Mass Propagation (Paper §4).
    
    Steruje logiczną weryfikacją symboliczną, eskalacją do solvera Z3
    oraz tłumieniem i propagacją mas w QueryMassField.
    """
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        self.config = config or {}
        self.max_z3_calls = self.config.get("max_z3_calls", 7)
        self.min_budget_percent = self.config.get("min_budget_percent", 0.35)
        self.damping = self.config.get("damping", 0.55)
        self.decay_mu = self.config.get("decay_mu", 0.45)
        self.mode = "CONSERVATIVE"

    def calculate_path_uncertainty(self, paths: List[Path]) -> float:
        """Oblicza niepewność ścieżki jako odchylenie standardowe ufności top-5 ścieżek."""
        if not paths:
            return 0.0
        sorted_paths = sorted(paths, key=lambda p: p.confidence, reverse=True)
        top_conf = [p.confidence for p in sorted_paths[:5]]
        if len(top_conf) < 2:
            return 0.0
        mean = sum(top_conf) / len(top_conf)
        variance = sum((c - mean) ** 2 for c in top_conf) / (len(top_conf) - 1)
        return float(math.sqrt(variance))

    def evaluate_gating_conditions(self, eev: EpistemicEmergenceVector, metrics: Dict[str, Any]) -> Tuple[str, str]:
        """Ocenia warunki ostro-miękkie do przejścia w tryb AGGRESSIVE (Z3 solver)."""
        calls = metrics.get("symbolic_calls_used", 0)
        budget = metrics.get("budget_remaining_percent", 1.0)
        
        # Bezpieczniki (Active Budget Safety-Lock)
        if calls >= self.max_z3_calls or budget < self.min_budget_percent:
            self.mode = "CONSERVATIVE"
            return "CONSERVATIVE", "Budget Exhaustion Safetylock"

        # Warunki ostre (Triggers)
        if eev.U_path > 0.35:
            self.mode = "AGGRESSIVE"
            return "AGGRESSIVE", f"Hard Trigger: High Path Uncertainty ({eev.U_path:.4f} > 0.35)"
        if metrics.get("high_mass_conflicts", 0) >= 3:
            self.mode = "AGGRESSIVE"
            return "AGGRESSIVE", f"Hard Trigger: High-Mass Symbolic Conflict ({metrics.get('high_mass_conflicts')} >= 3)"
        if metrics.get("top_confidence", 1.0) < 0.38:
            self.mode = "AGGRESSIVE"
            return "AGGRESSIVE", f"Hard Trigger: Very Low Top Confidence ({metrics.get('top_confidence'):.4f} < 0.38)"

        self.mode = "CONSERVATIVE"
        return "CONSERVATIVE", "Baseline (No triggers met)"

    def propagate_symbolic_mass(self, qmf: Dict[str, float], active_axioms: List[str], delta_val: float) -> Dict[str, float]:
        """Propagacja delty mas z tłumieniem Yukawa i cappingiem [0.1, 2.0]."""
        updated_qmf = qmf.copy()
        for idx, ax_id in enumerate(active_axioms):
            if ax_id not in updated_qmf:
                updated_qmf[ax_id] = 1.0
            r = float(idx + 1)
            yukawa = math.exp(-self.decay_mu * r) / r
            eff_delta = delta_val * self.damping * yukawa
            new_mass = updated_qmf[ax_id] * (1.0 + eff_delta)
            updated_qmf[ax_id] = max(0.1, min(2.0, new_mass))
        return updated_qmf

    def apply_daily_epistemic_decay(self, qmf: Dict[str, float],
                                     last_update_timestamp: float,
                                     current_timestamp: Optional[float] = None,
                                     decay_lambda: float = EPISTEMIC_MASS_LAMBDA) -> Dict[str, float]:
        """
        Stosuje dobowy zanik masy epistemicznej do wszystkich aksjomatów w QueryMassField.
        
        Formula: M(t) = M₀ · e^(-λ · Δt_days)
        
        Jeśli od ostatniej aktualizacji upłynęło np. 7 dni, masa każdego aksjomatu
        zostanie zredukowana o czynnik e^(-0.001 * 7) ≈ 0.993 (0.7% zaniku).
        
        Args:
            qmf: Bieżące pole mas (QueryMassField).
            last_update_timestamp: Unix timestamp ostatniej aktualizacji.
            current_timestamp: Bieżący Unix timestamp (domyślnie: now).
            decay_lambda: Współczynnik zaniku (domyślnie: 0.001/dzień).
            
        Returns:
            Zaktualizowane pole mas po zaniku.
        """
        if current_timestamp is None:
            current_timestamp = time.time()
        delta_days = max(0.0, (current_timestamp - last_update_timestamp) / 86400.0)
        if delta_days < 0.001:  # Mniej niż ~86 sekund — pomiń zanik
            return qmf
        decay_factor = math.exp(-decay_lambda * delta_days)
        return {ax: max(0.1, mass * decay_factor) for ax, mass in qmf.items()}

    def compute_coherence_index(self, qmf: Dict[str, float],
                                 friction_values: Optional[Dict[str, float]] = None) -> float:
        """
        Oblicza indeks spójności (Coherence Index) systemu aksjomatycznego.
        
        Formula: C = 1 - (ΣF_active / ΣM_active)
        
        Gdy tarcie (friction) rośnie względem masy, spójność maleje.
        Wartość C ∈ [0, 1], gdzie 1 = pełna spójność, 0 = pełna niespójność.
        
        Args:
            qmf: Bieżące pole mas aksjomatów.
            friction_values: Słownik tarcia per-aksjomat (domyślnie: 0 dla każdego).
            
        Returns:
            Coherence index w [0.0, 1.0].
        """
        if not qmf:
            return 1.0
        total_mass = sum(qmf.values())
        if total_mass < 0.001:
            return 0.0
        if friction_values is None:
            friction_values = {}
        total_friction = sum(friction_values.get(ax, 0.0) for ax in qmf)
        coherence = 1.0 - (total_friction / total_mass)
        return max(0.0, min(1.0, coherence))

    def should_invoke_symbolic(self, eev: EpistemicEmergenceVector, budget: 'SymbolicBudget', base_mass: float) -> bool:
        """
        Ocenia, czy należy wywołać solver symboliczny Z3 na podstawie wskaźników EEV i budżetu.
        Reguła bramkowania Fazy 0: base_mass > 0.65 i path_uncertainty (U_path) w przedziale [0.15, 0.55].
        """
        if budget.is_exhausted:
            return False
        
        # Bramkowanie Fazy 0 (ASMP Detailed Roadmap)
        if base_mass > 0.65 and 0.15 <= eev.U_path <= 0.55:
            return True
        return False

    def log_telemetry(self, claim: str, eev: EpistemicEmergenceVector, budget: 'SymbolicBudget', mode: str, reason: str) -> Dict[str, Any]:
        """Zapisuje telemetrię przejść wektora EEV oraz zużycia budżetu solvera symbolicznego."""
        log_data = {
            "timestamp": time.time(),
            "claim": claim,
            "eev": eev.to_array(),
            "budget_remaining_percent": budget.remaining_percent,
            "symbolic_calls_used": budget.calls_used,
            "mode": mode,
            "reason": reason
        }
        import logging
        logging.info(
            f"[ASMP Telemetry] Claim: '{claim}' | Mode: {mode} | Reason: {reason} | "
            f"EEV: [M_T={eev.M_T:.4f}, M_E={eev.M_E:.4f}, F={eev.F_XYZW:.4f}, D={eev.D_epistemic:.4f}, U={eev.U_path:.4f}] | "
            f"Budget Remaining: {budget.remaining_percent:.2%} | Calls: {budget.calls_used}"
        )
        return log_data


@dataclass
class SymbolicBudget:
    """
    SymbolicBudget śledzi zużycie zasobów obliczeniowych i limity wywołań solvera symbolicznego Z3.
    """
    max_calls: int = 7
    calls_used: int = 0
    initial_budget: float = 1.0
    budget_remaining: float = 1.0

    def consume(self, amount: float) -> None:
        """Zużywa określoną część budżetu obliczeniowego."""
        self.budget_remaining = max(0.0, self.budget_remaining - amount)

    def increment_calls(self) -> None:
        """Inkrementuje licznik wywołań solvera."""
        self.calls_used += 1

    @property
    def remaining_percent(self) -> float:
        return self.budget_remaining

    @property
    def is_exhausted(self) -> bool:
        return self.calls_used >= self.max_calls or self.budget_remaining <= 0.35

    def reset(self) -> None:
        self.calls_used = 0
        self.budget_remaining = self.initial_budget


class CommitmentRegistry:
    """
    Rejestr wcześniej użytych skrótów commitmentu OP_RETURN.
    Zapobiega potencjalnym kolizjom — gdy ucięty hash ma np. 80 bitów,
    istnieje niezerowe ryzyko dwóch różnych plików dających identyczny prefiks.

    Trwałość: SQLite ``.commitment_history.sqlite`` w katalogu konfiguracyjnym
    (WAL, jedna transakcja na ``check_and_register`` i jedna na migrację).
    Plik ``.commitment_history.json`` jest tylko jednorazowym źródłem migracji,
    gdy bazy sqlite jeszcze nie ma. Po migracji JSON nie jest zapisywany.
    """
    MAX_HISTORY = 10000  # Maksymalna liczba wpisów (rotacja FIFO)
    JSON_NAME = ".commitment_history.json"
    SQLITE_NAME = ".commitment_history.sqlite"

    def __init__(self, config_dir: Optional[str] = None):
        import os
        if config_dir is None:
            base = os.getenv('APPDATA') if (os.name == 'nt') else os.path.expanduser("~")
            if not base:
                base = os.path.expanduser("~")
            config_dir = os.path.join(base, ".TimechainWidget")
        self._config_dir = config_dir
        # history_path zostaje ścieżką JSON (tylko migracja). Zapis idzie do sqlite_path.
        self.history_path = os.path.join(config_dir, self.JSON_NAME)
        self.sqlite_path = os.path.join(config_dir, self.SQLITE_NAME)
        sqlite_existed = os.path.isfile(self.sqlite_path)
        self._conn = None
        self._open_db()
        if not sqlite_existed:
            self._migrate_json_once()

    def _open_db(self) -> None:
        import os
        import sqlite3
        os.makedirs(self._config_dir, exist_ok=True)
        # isolation_level=None: jawne BEGIN/COMMIT, jedna transakcja na batch.
        conn = sqlite3.connect(self.sqlite_path, isolation_level=None)
        conn.execute("PRAGMA journal_mode=WAL")
        conn.execute("PRAGMA synchronous=NORMAL")
        conn.execute(
            "CREATE TABLE IF NOT EXISTS commitments ("
            "id INTEGER PRIMARY KEY AUTOINCREMENT,"
            "commitment TEXT NOT NULL,"
            "seal_id TEXT NOT NULL,"
            "file TEXT NOT NULL DEFAULT '',"
            "timestamp REAL NOT NULL)"
        )
        conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_commitments_commitment "
            "ON commitments(commitment)"
        )
        self._conn = conn

    def close(self) -> None:
        conn = self.__dict__.get("_conn")
        if conn is not None:
            self._conn = None
            try:
                conn.close()
            except Exception:
                pass

    def __del__(self) -> None:
        try:
            self.close()
        except Exception:
            pass

    def _read_json_rows(self) -> List[Tuple[str, str, str, float]]:
        import json
        import os
        if not os.path.isfile(self.history_path):
            return []
        try:
            with open(self.history_path, "r", encoding="utf-8") as f:
                data = json.load(f)
        except Exception:
            return []
        if not isinstance(data, list):
            return []
        rows: List[Tuple[str, str, str, float]] = []
        for entry in data:
            if not isinstance(entry, dict):
                continue
            try:
                ts = float(entry.get("timestamp") or 0.0)
            except (TypeError, ValueError):
                ts = 0.0
            rows.append((
                str(entry.get("commitment", "")),
                str(entry.get("seal_id", "")),
                str(entry.get("file", "") or ""),
                ts,
            ))
        if len(rows) > self.MAX_HISTORY:
            rows = rows[-self.MAX_HISTORY:]
        return rows

    def _migrate_json_once(self) -> None:
        """Jedna transakcja. JSON nie jest potem używany do zapisu."""
        import logging
        rows = self._read_json_rows()
        if not rows or self._conn is None:
            return
        try:
            self._conn.execute("BEGIN IMMEDIATE")
            self._conn.executemany(
                "INSERT INTO commitments (commitment, seal_id, file, timestamp) "
                "VALUES (?, ?, ?, ?)",
                rows,
            )
            self._conn.execute("COMMIT")
        except Exception as e:
            try:
                self._conn.execute("ROLLBACK")
            except Exception:
                pass
            logging.warning(f"[CommitmentRegistry] Nie udało się zapisać historii: {e}")

    def check_and_register(self, commitment_short: str, seal_id: str, file_path: str = "") -> Dict[str, Any]:
        """
        Sprawdza, czy dany skrócony commitment (prefiks hasha) nie wystąpił już wcześniej.
        Jeśli nie — rejestruje go i zwraca {"collision": False}.
        Jeśli tak — zwraca {"collision": True, "previous_entry": {...}} z ostrzeżeniem.
        """
        import logging
        commitment_short = "" if commitment_short is None else str(commitment_short)
        previous: Optional[Dict[str, Any]] = None
        try:
            self._conn.execute("BEGIN IMMEDIATE")
            row = self._conn.execute(
                "SELECT commitment, seal_id, file, timestamp FROM commitments "
                "WHERE commitment = ? ORDER BY id ASC LIMIT 1",
                (commitment_short,),
            ).fetchone()
            if row is not None and hmac.compare_digest(str(row[0]), commitment_short):
                previous = {
                    "commitment": row[0],
                    "seal_id": row[1],
                    "file": row[2],
                    "timestamp": row[3],
                }
                self._conn.execute("ROLLBACK")
            else:
                self._conn.execute(
                    "INSERT INTO commitments (commitment, seal_id, file, timestamp) "
                    "VALUES (?, ?, ?, ?)",
                    (commitment_short, str(seal_id), str(file_path or ""), time.time()),
                )
                self._conn.execute(
                    "DELETE FROM commitments WHERE id NOT IN ("
                    "SELECT id FROM commitments ORDER BY id DESC LIMIT ?"
                    ")",
                    (self.MAX_HISTORY,),
                )
                self._conn.execute("COMMIT")
        except Exception as e:
            try:
                self._conn.execute("ROLLBACK")
            except Exception:
                pass
            logging.warning(f"[CommitmentRegistry] Nie udało się zapisać historii: {e}")
            return {"collision": False}

        if previous is not None:
            logging.warning(
                f"[CommitmentRegistry] ⚠️ KOLIZJA COMMITMENTU! "
                f"Skrócony hash '{commitment_short}' został już użyty w: "
                f"seal_id={previous.get('seal_id')}, plik={previous.get('file')}"
            )
            return {"collision": True, "previous_entry": previous}
        return {"collision": False}


def _z3_simulation_detail(exc: BaseException) -> str:
    """Flaga symulacji, gdy solver Z3 albo jego DLL nie jest dostępny.

    Notary Desk nie może tu rzucać: brak z3 to degradacja do symulacji, nie błąd pieczęci.
    """
    text = " ".join(str(exc).split())
    dllish = isinstance(exc, OSError) or "dll" in text.lower() or "libz3" in text.lower()
    if isinstance(exc, ImportError) and not dllish:
        return "Z3 Solver not installed (simulation)"
    if len(text) > 96:
        text = text[:93] + "..."
    if not text:
        text = type(exc).__name__
    return f"Z3 unavailable: {text} (simulation)"


def shadow_mode_comparison_runner(claim: str,
                                  paths: List[Path],
                                  base_masses: Dict[str, float],
                                  controller: AdaptiveSymbolicMassController) -> Dict[str, Any]:
    """
    Shadow Mode Comparison Runner (ASMP Faza 0).
    Równoległe uruchomienie pasywne i aktywne w celu analizy porównawczej:
      1. Baseline: Statyczne weryfikowanie bez dynamicznej modyfikacji mas.
      2. Active: ASMP z dynamicznym wstrzykiwaniem i propagacją zmian mas.
      
    Zwraca metryki porównawcze: confidence delta, spadek niepewności i koszt obliczeniowy.
    """
    budget = SymbolicBudget(max_calls=controller.max_z3_calls)
    u_initial = controller.calculate_path_uncertainty(paths)
    
    baseline_masses = base_masses.copy()
    active_masses = base_masses.copy()
    delta_magnitude = 0.0
    
    # Wyznaczenie średniej masy bazowej
    mean_base_mass = sum(active_masses.values()) / max(1, len(active_masses))
    
    # Krok 1: Ewaluacja bramkowania i symulacja wywołania solvera symbolicznego
    eev_initial = EpistemicEmergenceVector(M_E=mean_base_mass, U_path=u_initial)
    should_invoke = controller.should_invoke_symbolic(eev_initial, budget, base_mass=mean_base_mass)
    
    z3_details = ""
    if should_invoke:
        budget.increment_calls()
        try:
            # Import leniwy: brak z3/DLL nie może wywalić importu modułu ani Notary Desk.
            import z3
            solver = z3.Solver()
            z3_vars = {}
            for path in paths:
                for axiom in path.involved_axioms:
                    if axiom not in z3_vars:
                        z3_vars[axiom] = z3.Bool(axiom)
            
            for path in paths:
                path_expr = z3.And([z3_vars[ax] for ax in path.involved_axioms])
                is_contradictory = getattr(path, "is_contradictory", False) or any("contradict" in ax.lower() or "conflict" in ax.lower() for ax in path.involved_axioms)
                if is_contradictory:
                    solver.add(z3.Not(path_expr))
                else:
                    if path.confidence > 0.8:
                        solver.add(path_expr)
            
            check_res = solver.check()
            if check_res == z3.unsat:
                z3_details = "Z3 UNSAT (Contradiction found)"
                budget.consume(0.25)
            else:
                z3_details = "Z3 SAT (Axioms consistent)"
                budget.consume(0.18)
        except (ImportError, OSError) as exc:
            budget.consume(0.15)
            z3_details = _z3_simulation_detail(exc)
        except Exception as exc:
            low = f"{type(exc).__name__} {exc}".lower()
            if "dll" in low or "libz3" in low:
                budget.consume(0.15)
                z3_details = _z3_simulation_detail(exc)
            else:
                raise

    # Obliczenie high_mass_conflicts dla gating conditions
    high_mass_conflicts = 0
    axiom_contradict_paths = {} # axiom -> set of path_ids
    for path in paths:
        is_contradictory = getattr(path, "is_contradictory", False) or any("contradict" in axiom.lower() or "conflict" in axiom.lower() for axiom in path.involved_axioms)
        if is_contradictory and path.confidence > 0.7:
            for axiom in path.involved_axioms:
                if base_masses.get(axiom, 1.0) >= 0.75:
                    if axiom not in axiom_contradict_paths:
                        axiom_contradict_paths[axiom] = set()
                    axiom_contradict_paths[axiom].add(path.path_id)
    
    for axiom, path_ids in axiom_contradict_paths.items():
        if len(path_ids) >= 3:
            high_mass_conflicts += 1
        
    mode, reason = controller.evaluate_gating_conditions(eev_initial, {
        "symbolic_calls_used": budget.calls_used,
        "budget_remaining_percent": budget.remaining_percent,
        "high_mass_conflicts": high_mass_conflicts,
        "top_confidence": max([p.confidence for p in paths]) if paths else 0.0
    })
    
    # Krok 2: Propagacja mas wewnątrz ścieżek z przestrzennym tłumieniem Yukawa
    mode_factor = 0.75 if mode == "AGGRESSIVE" else 1.0
    for path in paths:
        # Sprawdzenie obecności sprzeczności
        is_contradictory = getattr(path, "is_contradictory", False) or any("contradict" in axiom.lower() or "conflict" in axiom.lower() for axiom in path.involved_axioms)
        verdict_strength = -1.0 if is_contradictory else 1.0
        
        # Obliczenie średniej masy bazowej dla całej ścieżki wnioskowania
        mean_bm = sum(active_masses.get(ax, 1.0) for ax in path.involved_axioms) / max(1, len(path.involved_axioms))
        # Równanie delty: delta = verdict * mean_mass^0.65 * confidence * mode_factor
        delta = verdict_strength * (mean_bm ** 0.65) * path.confidence * mode_factor
        delta_magnitude += abs(delta)
        
        active_masses = controller.propagate_symbolic_mass(active_masses, path.involved_axioms, delta)
            
    # Rekalculacja ścieżek i niepewności po propagacji
    adjusted_paths = []
    for p in paths:
        mean_mass = sum(active_masses.get(ax, 1.0) for ax in p.involved_axioms) / max(1, len(p.involved_axioms))
        new_conf = max(0.0, min(1.0, p.confidence * mean_mass))
        adjusted_paths.append(Path(p.path_id, new_conf, p.involved_axioms))
        
    u_final = controller.calculate_path_uncertainty(adjusted_paths)
    uncertainty_reduction = (u_initial - u_final) / max(0.001, u_initial)
    
    # Zapis telemetrii
    controller.log_telemetry(claim, eev_initial, budget, mode, reason)
    
    return {
        "claim": claim,
        "u_initial": u_initial,
        "u_final": u_final,
        "uncertainty_reduction_percent": max(0.0, uncertainty_reduction * 100.0),
        "z3_details": z3_details,
        "z3_calls_used": budget.calls_used,
        "budget_remaining_percent": budget.remaining_percent,
        "mass_adjustment_magnitude": delta_magnitude,
        "baseline_masses": baseline_masses,
        "active_masses": active_masses
    }


