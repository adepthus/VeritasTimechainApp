# -*- coding: utf-8 -*-
"""Headless controller & service layer for the Veritas Notary Widget.

License: Apache-2.0 (see LICENSE and NOTICE).

Hard architectural guarantees:
  - Zero GUI / Qt imports (100% testable without an event loop or display).
  - Zero duplicated cryptography, hashing, score math, or raw `json.load`/`json.loads`.
  - Every cryptographic & parsing operation delegates directly to `veritas_lite>=1.2.2,<2.0.0`.
  - Fail-closed outputs: never overwrites existing files without explicit `overwrite=True`,
    writes signing key files atomically with `0o600` on POSIX, and never leaks `privkey_hex`
    in `__repr__` or structured results.
"""
from __future__ import annotations

import inspect
import json
import os
import re
import secrets
import threading
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Mapping, Optional, Sequence, Tuple, Union

from _veritas_lite_bridge import ensure_veritas_lite

_MIN_VERSION = (1, 2, 2)
_MAX_MAJOR = 2

IRREVERSIBILITY_DISCLAIMER = "Indeks kosztu rewizji zapisu — NIE mierzy prawdy"
KEY_DOMAIN_NOTE = (
    "Domena klucza: bip340-untweaked-xonly (m/8374'/0'/<account>'/<role>/<index>). "
    "Ścieżka m/86' (bc1p...) służy wyłącznie do on-chain Fidelity Bond UTXO i nigdy nie "
    "jest używana do podpisywania bundli ani logów."
)
RFC3161_DISCLAIMER = (
    "Zewnętrzny most PKI/X.509 (Tier 3, poza rdzeniem bez-CA). Lokalna weryfikacja "
    "sprawdza wyłącznie zgodność bajtową MessageImprint SHA-256 — podpis X.509 TSA "
    "nie jest weryfikowany lokalnie."
)

_HEX64_RE = re.compile(r"^[0-9a-fA-F]{64}$")
_HEX128_RE = re.compile(r"^[0-9a-fA-F]{128}$")
_SHA256_PIN_CI_RE = re.compile(r"^sha256:[0-9a-fA-F]{64}$", re.IGNORECASE)
_PQC_ALG_SLH_DSA = "SLH-DSA-SHA2-128s"
_PQC_ALG_ML_DSA_87 = "ML-DSA-87"
_PQC_SK_BYTES = {
    _PQC_ALG_SLH_DSA: 64,
    _PQC_ALG_ML_DSA_87: 4896,
}
_PQC_KEY_PAIR_PROBE = b"veritas-notary-desktop/pqc-keypair-consistency-probe/v1"


class OperationCancelledError(RuntimeError):
    """Raised cleanly when a background operation is cancelled via `cancel_event`."""


def _parse_semver_tuple(version_str: str) -> Tuple[int, int, int]:
    match = re.match(r"^\s*(\d+)\.(\d+)\.(\d+)", str(version_str or ""))
    if not match:
        raise RuntimeError(f"Unparseable veritas_lite version string: {version_str!r}")
    return int(match.group(1)), int(match.group(2)), int(match.group(3))


def require_veritas_lite_v122():
    """Ensure Layer 1 `veritas_lite>=1.2.2,<2.0.0` is loaded and return the module."""
    mod = ensure_veritas_lite()
    ver_str = getattr(mod, "__version__", "")
    ver_tuple = _parse_semver_tuple(ver_str)
    if ver_tuple < _MIN_VERSION or ver_tuple[0] >= _MAX_MAJOR:
        raise RuntimeError(
            f"Veritas Notary Widget requires veritas-lite>=1.2.2,<2.0.0, found {ver_str!r}"
        )
    return mod


# Backward-compatible alias retained for legacy imports/tests.
require_veritas_lite_v113 = require_veritas_lite_v122


# Resolve Layer 1 engine once on module import and bind canonical primitives.
_vl = require_veritas_lite_v122()

from veritas_lite._json_strict import strict_json_load_file, strict_json_loads  # noqa: E402
from veritas_lite.audit_trail import VeritasAuditTrail  # noqa: E402
from veritas_lite.crypto_core import (  # noqa: E402
    KEY_TYPE_BIP340_UNTWEAKED,
    derive_veritas_signing_key,
    generate_signing_keypair,
    xonly_pubkey_from_privkey,
)
from veritas_lite.timestamp_engine import (  # noqa: E402
    EPOCH_MERKLE_SPEC,
    build_epoch_batch,
    build_rfc3161_timestamp_req,
    compute_file_sha256,
    verify_epoch_batch,
    verify_rfc3161_digest,
)
from veritas_lite.veritas_ai_bundle import (  # noqa: E402
    BUNDLE_SIG_SCHEME_V1,
    BUNDLE_SIG_SCHEME_V2,
    build_ai_bundle,
    compute_bundle_digest,
    write_ai_bundle,
)
from veritas_lite.veritas_ai_receipt import (  # noqa: E402
    build_receipt_markdown,
    write_receipt,
)
from veritas_lite.veritas_ai_verify import (  # noqa: E402
    classify_epistemic_mass,
    resolve_identity_pubkey,
    verify_bundle_dict,
    verify_bundle_key_pins,
)
from veritas_lite.veritas_check import check_file  # noqa: E402
from veritas_lite.veritas_engine import (  # noqa: E402
    UNVERIFIED_CONTENT_NOTICE,
    build_epoch_op_return_script,
)
from veritas_lite.veritas_iteration_loop import (  # noqa: E402
    load_chain_jsonl,
    verify_chain_jsonl,
)
from veritas_lite.veritas_manifest import (  # noqa: E402
    build_manifest,
    write_manifest,
)


def _check_cancel(cancel_event: Optional[threading.Event]) -> None:
    if cancel_event is not None and cancel_event.is_set():
        raise OperationCancelledError("Operacja została anulowana przez użytkownika.")


def _norm_opt_path(value: Optional[Union[str, os.PathLike]]) -> Optional[str]:
    """Normalize an optional str/PathLike into a stripped string or None."""
    if value is None:
        return None
    text = os.fspath(value)
    if isinstance(text, bytes):
        text = text.decode("utf-8", errors="surrogateescape")
    text = str(text).strip()
    return text or None


def _ensure_safe_output_path(path: Path, overwrite: bool) -> None:
    if path.exists():
        if path.is_dir():
            raise IsADirectoryError(f"Ścieżka docelowa jest katalogiem: {path}")
        if not overwrite:
            raise FileExistsError(
                f"Plik docelowy już istnieje (nadpisanie wymaga potwierdzenia): {path}"
            )


def _atomic_write_bytes(
    path: Path,
    payload: bytes,
    *,
    mode: int = 0o644,
    overwrite: bool = False,
) -> str:
    """Atomically write bytes via temp file in same directory + fsync + os.replace."""
    _ensure_safe_output_path(path, overwrite=overwrite)
    out_abs = path.resolve()
    parent = out_abs.parent
    parent.mkdir(parents=True, exist_ok=True)
    tmp_path = parent / f".{out_abs.name}.{secrets.token_hex(8)}.tmp"
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL
    try:
        fd = os.open(str(tmp_path), flags, mode)
        with os.fdopen(fd, "wb") as handle:
            handle.write(payload)
            handle.flush()
            os.fsync(handle.fileno())
        try:
            os.chmod(str(tmp_path), mode)
        except OSError:
            pass
        os.replace(str(tmp_path), str(out_abs))
    except Exception:
        try:
            if tmp_path.exists():
                tmp_path.unlink()
        except OSError:
            pass
        raise
    return str(out_abs)


def _atomic_write_json(
    path: Path,
    obj: Mapping[str, Any],
    *,
    mode: int = 0o644,
    overwrite: bool = False,
) -> str:
    raw = (json.dumps(obj, ensure_ascii=False, indent=2, allow_nan=False) + "\n").encode("utf-8")
    return _atomic_write_bytes(path, raw, mode=mode, overwrite=overwrite)


def _parse_privkey_hex(privkey_hex: str) -> bytes:
    raw = str(privkey_hex or "").strip()
    if raw.startswith("0x") or raw.startswith("0X"):
        raw = raw[2:]
    if not _HEX64_RE.match(raw):
        raise ValueError("Klucz prywatny musi mieć dokładnie 64 znaki szesnastkowe (32 bajty).")
    return bytes.fromhex(raw)


def _normalize_pqc_key_or_pin(value: Optional[str]) -> Optional[str]:
    """Normalize a PQC pubkey or pin while preserving exact Base64 case for ML-DSA-87."""
    if not isinstance(value, str):
        return None
    clean = value.strip()
    if not clean:
        return None
    if _HEX64_RE.fullmatch(clean):
        return clean.lower()
    if _SHA256_PIN_CI_RE.fullmatch(clean):
        return "sha256:" + clean.split(":", 1)[1].lower()
    return clean


def _parse_pqc_privkey_hex(pqc_privkey_hex: str, *, alg: Optional[str] = None) -> bytes:
    raw = str(pqc_privkey_hex or "").strip()
    if raw.startswith("0x") or raw.startswith("0X"):
        raw = raw[2:]
    if alg is not None:
        if alg not in _PQC_SK_BYTES:
            raise ValueError(f"Nieobsługiwany algorytm PQC={alg!r}.")
        expected_bytes = _PQC_SK_BYTES[alg]
        expected_hex = expected_bytes * 2
        if len(raw) != expected_hex or not re.fullmatch(r"[0-9a-fA-F]+", raw):
            raise ValueError(
                f"Klucz prywatny {alg} musi mieć dokładnie {expected_hex} znaków szesnastkowych ({expected_bytes} bajtów)."
            )
        return bytes.fromhex(raw)

    if _HEX128_RE.fullmatch(raw):
        return bytes.fromhex(raw)
    ml_hex_len = _PQC_SK_BYTES[_PQC_ALG_ML_DSA_87] * 2
    if len(raw) == ml_hex_len and re.fullmatch(r"[0-9a-fA-F]+", raw):
        return bytes.fromhex(raw)
    raise ValueError(
        "Klucz prywatny PQC musi mieć dokładnie 128 znaków hex (64 B SLH-DSA-SHA2-128s) "
        f"lub {ml_hex_len} znaków hex ({_PQC_SK_BYTES[_PQC_ALG_ML_DSA_87]} B ML-DSA-87)."
    )


def _infer_pqc_alg_from_privkey(sk_bytes: bytes) -> str:
    if len(sk_bytes) == _PQC_SK_BYTES[_PQC_ALG_SLH_DSA]:
        return _PQC_ALG_SLH_DSA
    if len(sk_bytes) == _PQC_SK_BYTES[_PQC_ALG_ML_DSA_87]:
        return _PQC_ALG_ML_DSA_87
    raise ValueError(f"Nieobsługiwany rozmiar klucza prywatnego PQC: {len(sk_bytes)} B.")


def _symmetric_unpinned_verifier_errors(
    bundle: Mapping[str, Any],
    *,
    eff_require_pqc: bool,
    expected_verifier_pubkeys: Optional[Union[Sequence[str], str]],
    expected_verifier_pqc_pubkeys: Optional[Union[Sequence[str], str]],
) -> List[str]:
    em = bundle.get("epistemic_mass") if isinstance(bundle, Mapping) else None
    verif = em.get("m_verifiability") if isinstance(em, Mapping) else None
    if not isinstance(verif, Mapping):
        return []
    v_state = str(verif.get("state") or "").strip().upper()
    if v_state not in ("CHALLENGED", "SETTLED_BY_ORACLE", "SETTLED_BY_CONSENSUS"):
        return []
    if expected_verifier_pubkeys is None and expected_verifier_pqc_pubkeys is None:
        return [
            f"UNPINNED_VERIFIER: m_verifiability.state={v_state} wymaga podania listy zaufanych "
            "kluczy weryfikatorów (expected_verifier_pubkeys / expected_verifier_pqc_pubkeys) "
            "lub jawnego allow_unpinned_verifiers=True"
        ]
    if eff_require_pqc and (
        expected_verifier_pubkeys is None or expected_verifier_pqc_pubkeys is None
    ):
        return [
            f"UNPINNED_VERIFIER: weryfikacja hybrydowa PQC dla stanu {v_state} wymaga OBU "
            "allowlist: expected_verifier_pubkeys oraz expected_verifier_pqc_pubkeys"
        ]
    return []


def _extract_epistemic_mass_view(bundle: Mapping[str, Any]) -> Optional["EpistemicMassView"]:
    em = bundle.get("epistemic_mass")
    if not isinstance(em, Mapping):
        return None
    irrev = em.get("m_irreversibility")
    verif = em.get("m_verifiability")
    if not isinstance(irrev, Mapping) or not isinstance(verif, Mapping):
        return None

    raw_score = irrev.get("score")
    score_val: Optional[float]
    if isinstance(raw_score, bool) or not isinstance(raw_score, (int, float)):
        score_val = None
    else:
        score_val = float(raw_score)

    def _safe_int(val: Any) -> int:
        if isinstance(val, bool) or not isinstance(val, int):
            return 0
        return val

    irrev_view = IrreversibilityView(
        score=score_val,
        confirmations_btc=_safe_int(irrev.get("confirmations_btc", 0)),
        fee_sats=_safe_int(irrev.get("fee_sats", 0)),
        fidelity_bond_sats=_safe_int(irrev.get("fidelity_bond_sats", 0)),
        params_version=str(irrev.get("params_version") or "brak"),
        disclaimer=IRREVERSIBILITY_DISCLAIMER,
    )

    state = str(verif.get("state") or "INVALID").strip()
    mechanism = str(verif.get("mechanism") or "none").strip()
    evidence_ref = str(verif.get("evidence_ref") or "none").strip()

    signers: List[str] = []
    for key_field in ("verifier_pubkeys", "quorum_pubkeys"):
        raw_list = verif.get(key_field)
        if isinstance(raw_list, list):
            for item in raw_list:
                if isinstance(item, str) and item.strip():
                    signers.append(item.strip().lower())
    chal_pk = verif.get("challenger_pubkey")
    if isinstance(chal_pk, str) and chal_pk.strip():
        signers.append(chal_pk.strip().lower())

    notice = str(verif.get("notice") or "").strip()
    if state == "UNVERIFIED" and not notice:
        notice = UNVERIFIED_CONTENT_NOTICE

    verif_view = VerifiabilityView(
        state=state,
        mechanism=mechanism,
        evidence_ref=evidence_ref,
        verified_signers=tuple(dict.fromkeys(signers)),
        notice=notice,
    )
    return EpistemicMassView(irreversibility=irrev_view, verifiability=verif_view)


@dataclass(frozen=True)
class IrreversibilityView:
    """Axis 1 of M_E: commitment revision-cost ordering index (NEVER semantic truth)."""

    score: Optional[float]
    confirmations_btc: int
    fee_sats: int
    fidelity_bond_sats: int
    params_version: str
    disclaimer: str = IRREVERSIBILITY_DISCLAIMER


@dataclass(frozen=True)
class VerifiabilityView:
    """Axis 2 of M_E: discrete external verification state."""

    state: str
    mechanism: str
    evidence_ref: str
    verified_signers: Tuple[str, ...]
    notice: str


@dataclass(frozen=True)
class EpistemicMassView:
    """Orthogonal two-axis M_E presentation model (scalar truth strictly forbidden)."""

    irreversibility: IrreversibilityView
    verifiability: VerifiabilityView


@dataclass(frozen=True)
class KeyInfo:
    """Public metadata for an untweaked BIP-340 signing key (never holds privkey_hex)."""

    pubkey_xonly: str
    key_type: str
    derivation_path: Optional[str] = None
    source_path: Optional[str] = None
    domain_note: str = KEY_DOMAIN_NOTE


@dataclass(frozen=True)
class PqcKeyInfo:
    """Public metadata for a FIPS 205 (SLH-DSA-SHA2-128s) or FIPS 204 (ML-DSA-87) signing key."""

    pqc_pubkey: str
    algorithm: str = _PQC_ALG_SLH_DSA
    backend_name: Optional[str] = None
    source_path: Optional[str] = None


@dataclass(frozen=True)
class SealResult:
    """Structured output of sealing a single file or frozen directory manifest."""

    target_path: str
    is_directory: bool
    manifest_path: Optional[str]
    manifest_file_count: Optional[int]
    manifest_root_sha256: Optional[str]
    bundle_path: str
    bundle_digest: str
    content_sha256: str
    content_blake2b: str
    seal_id: str
    signature_scheme: str
    signer_pubkey: Optional[str]
    receipt_path: Optional[str]
    receipt_markdown: Optional[str]
    epistemic_mass: EpistemicMassView
    pqc_pubkey: Optional[str] = None
    pqc_alg: Optional[str] = None


@dataclass(frozen=True)
class VerifyResult:
    """Fail-closed inspection verdict for a `veritas_ai_bundle_v1` file."""

    ok: bool
    verdict: str
    bundle_path: str
    content_path: Optional[str]
    errors: Tuple[str, ...]
    notes: Tuple[str, ...]
    warnings: Tuple[str, ...]
    epistemic_mass_status: str
    epistemic_mass: Optional[EpistemicMassView]
    bundle_digest: Optional[str]
    signature_scheme: Optional[str]
    signer_pubkey: Optional[str]
    check_v1_ok: Optional[bool]
    check_v1_reason: Optional[str]
    pqc_pubkey: Optional[str] = None
    pqc_alg: Optional[str] = None


@dataclass(frozen=True)
class BatchResult:
    """Result of building or verifying an RFC 6962 `veritas_epoch_batch_v1`."""

    batch_path: Optional[str]
    leaf_count: int
    merkle_spec: str
    merkle_root_sha256: str
    ots_target_digest_sha256: str
    op_return_hex: str
    op_return_bytes: int
    verified_ok: bool
    verify_errors: Tuple[str, ...]
    checked_leaf: Optional[str] = None
    leaf_included: Optional[bool] = None


@dataclass(frozen=True)
class Rfc3161Result:
    """Result of Tier 3 RFC 3161 `.tsq` generation or local imprint check."""

    action: str
    ok: bool
    file_sha256: str
    tsq_path: str
    note: str
    disclaimer: str = RFC3161_DISCLAIMER


@dataclass(frozen=True)
class ChainAuditResult:
    """Fail-closed audit result for `veritas_flight_recorder_v1` or `VeritasAuditTrail`."""

    chain_type: str
    path: str
    ok: bool
    verdict: str
    count: int
    message: str
    expected_pubkey: Optional[str]
    require_signatures: bool
    strict: bool
    preview_rows: Tuple[Dict[str, Any], ...]


class NotaryController:
    """Thin, fail-closed controller delegating 100% of crypto & parsing to `veritas_lite>=1.2.2`."""

    def __init__(self) -> None:
        self.engine_version: str = require_veritas_lite_v122().__version__

    def supported_pqc_algorithms(self) -> Tuple[str, ...]:
        """Return PQC signature algorithms supported by the active `veritas_lite` core."""
        from veritas_lite import pqc_core

        return tuple(getattr(pqc_core, "PQC_SUPPORTED_ALGS", (_PQC_ALG_SLH_DSA,)))

    def pqc_pubkey_fingerprint(self, pqc_pubkey: str, *, alg: Optional[str] = None) -> str:
        """Compute canonical `'sha256:<64-lower-hex>'` compact pin for a PQC pubkey."""
        from veritas_lite import pqc_core
        from veritas_lite.veritas_iteration_loop import sha256_hex

        norm = _normalize_pqc_key_or_pin(pqc_pubkey)
        if not norm:
            raise ValueError("Pusty pqc_pubkey.")
        if _SHA256_PIN_CI_RE.fullmatch(norm):
            return norm
        fp_fn = getattr(pqc_core, "pqc_pubkey_fingerprint", None)
        if callable(fp_fn):
            return str(fp_fn(norm, alg=alg))
        # veritas-lite 1.2.2 fallback (SLH-DSA-SHA2-128s 64-lower-hex)
        raw, err = pqc_core.validate_pqc_pubkey_hex(norm)
        if err or raw is None:
            raise ValueError(f"Nieprawidłowy pqc_pubkey: {err}")
        return "sha256:" + sha256_hex(raw)

    def qr_scanner_available(self) -> bool:
        """Return True when optional OpenCV QR scanner (`cv2` + `numpy`) is available."""
        from veritas_desktop.signing.airgap_qr import qr_scanner_available

        return bool(qr_scanner_available())

    def scan_qr_image(self, image_path: str) -> Dict[str, Any]:
        """Decode QR code(s) from an image file and classify for Veritas Verify / Air-Gap PSBT."""
        from veritas_desktop.signing.airgap_qr import (
            AirGapQRFrameCollector,
            classify_veritas_qr_payload,
            decode_qr_from_image_file,
        )

        decoded = decode_qr_from_image_file(str(Path(image_path).expanduser().resolve()))
        if not decoded:
            raise ValueError("Nie wykryto żadnego kodu QR na wskazanym obrazie.")
        collector = AirGapQRFrameCollector()
        last_status: Dict[str, Any] = {}
        for item in decoded:
            last_status = collector.add_frame(item)
            if last_status.get("complete"):
                break
        if not last_status.get("complete") or not last_status.get("payload"):
            return {
                "complete": False,
                "collected": last_status.get("collected", 0),
                "total": last_status.get("total", 0),
                "missing": last_status.get("missing", []),
                "raw_frames": decoded,
                "classified": None,
            }
        payload = str(last_status["payload"])
        return {
            "complete": True,
            "collected": last_status.get("collected", 1),
            "total": last_status.get("total", 1),
            "payload": payload,
            "classified": classify_veritas_qr_payload(payload),
        }

    def harvest_camera_entropy(
        self,
        *,
        camera_index: int = 0,
        frame_count: int = 8,
        frame_provider=None,
        cancel_event: Optional[threading.Event] = None,
    ) -> Dict[str, Any]:
        """Harvest auxiliary CMOS differential noise from camera mixed with OS CSPRNG via HKDF-SHA512."""
        from veritas_desktop.signing.entropy_engine import harvest_camera_entropy_seed

        _check_cancel(cancel_event)
        res = harvest_camera_entropy_seed(
            camera_index=camera_index,
            frame_count=frame_count,
            requested_bytes=32,
            frame_provider=frame_provider,
        )
        _check_cancel(cancel_event)
        return res

    def seal_live_camera_capture(
        self,
        out_stream_path: str,
        *,
        stream_id: str,
        privkey_hex: str,
        pqc_privkey_hex: Optional[str] = None,
        pqc_pubkey: Optional[str] = None,
        pqc_alg: Optional[str] = None,
        camera_index: int = 0,
        max_frames: int = 5,
        interval_s: float = 0.15,
        checkpoint_interval: int = 5,
        anchor_after_block_hash: Optional[str] = None,
        ring_buffer_size: Optional[int] = None,
        embed_payload: bool = False,
        also_write_bundle: bool = True,
        ai_claim: str = "",
        overwrite: bool = False,
        frame_provider=None,
        cancel_event: Optional[threading.Event] = None,
    ):
        """Capture camera frames into a signed `VERITAS-STREAM-V1` (with EOS & Analog Hole notice)."""
        from veritas_desktop.notary.live_capture import (
            LiveSealedCaptureSession,
            capture_camera_frames_cv2,
        )

        _check_cancel(cancel_event)
        priv_bytes = _parse_privkey_hex(privkey_hex)
        pqc_priv_bytes: Optional[bytes] = None
        eff_pqc_alg: Optional[str] = pqc_alg
        if pqc_privkey_hex is not None and pqc_privkey_hex.strip():
            pqc_priv_bytes = _parse_pqc_privkey_hex(pqc_privkey_hex, alg=pqc_alg)
            if eff_pqc_alg is None:
                eff_pqc_alg = _infer_pqc_alg_from_privkey(pqc_priv_bytes)
        norm_pqc_pub = _normalize_pqc_key_or_pin(pqc_pubkey)

        frames = capture_camera_frames_cv2(
            camera_index=camera_index,
            max_frames=max_frames,
            interval_s=interval_s,
            frame_provider=frame_provider,
        )
        _check_cancel(cancel_event)
        session = LiveSealedCaptureSession(
            stream_id,
            source_kind="camera_frames",
            privkey=priv_bytes,
            pqc_privkey=pqc_priv_bytes,
            pqc_pubkey=norm_pqc_pub,
            pqc_alg=eff_pqc_alg,
            checkpoint_interval=checkpoint_interval,
            anchor_after_block_hash=anchor_after_block_hash,
            ring_buffer_size=ring_buffer_size,
        )
        for jpeg_bytes, w, h in frames:
            _check_cancel(cancel_event)
            session.ingest_camera_frame(
                jpeg_bytes,
                mime="image/jpeg",
                width=w,
                height=h,
                embed_payload=embed_payload,
            )
        _check_cancel(cancel_event)
        return session.freeze_and_seal(
            out_stream_path,
            also_write_bundle=also_write_bundle,
            ai_claim=ai_claim,
            overwrite=overwrite,
        )

    def seal_sensor_telemetry_file(
        self,
        sensor_jsonl_path: str,
        out_stream_path: str,
        *,
        stream_id: str,
        sensor_id: str = "sensor-0",
        privkey_hex: str,
        pqc_privkey_hex: Optional[str] = None,
        pqc_pubkey: Optional[str] = None,
        pqc_alg: Optional[str] = None,
        checkpoint_interval: int = 8,
        anchor_after_block_hash: Optional[str] = None,
        ring_buffer_size: Optional[int] = None,
        also_write_bundle: bool = True,
        ai_claim: str = "",
        overwrite: bool = False,
        cancel_event: Optional[threading.Event] = None,
    ):
        """Strictly parse external sensor telemetry JSONL and seal as `VERITAS-STREAM-V1`."""
        from veritas_desktop.notary.live_capture import (
            LiveSealedCaptureSession,
            parse_sensor_jsonl_lines,
        )

        _check_cancel(cancel_event)
        src = Path(sensor_jsonl_path).expanduser().resolve()
        if not src.is_file():
            raise FileNotFoundError(f"Plik telemetrii sensora nie istnieje: {src}")
        priv_bytes = _parse_privkey_hex(privkey_hex)
        pqc_priv_bytes: Optional[bytes] = None
        eff_pqc_alg: Optional[str] = pqc_alg
        if pqc_privkey_hex is not None and pqc_privkey_hex.strip():
            pqc_priv_bytes = _parse_pqc_privkey_hex(pqc_privkey_hex, alg=pqc_alg)
            if eff_pqc_alg is None:
                eff_pqc_alg = _infer_pqc_alg_from_privkey(pqc_priv_bytes)
        norm_pqc_pub = _normalize_pqc_key_or_pin(pqc_pubkey)

        with open(src, "r", encoding="utf-8") as fh:
            samples = parse_sensor_jsonl_lines(fh)
        _check_cancel(cancel_event)

        session = LiveSealedCaptureSession(
            stream_id,
            source_kind="sensor_telemetry",
            privkey=priv_bytes,
            pqc_privkey=pqc_priv_bytes,
            pqc_pubkey=norm_pqc_pub,
            pqc_alg=eff_pqc_alg,
            checkpoint_interval=checkpoint_interval,
            anchor_after_block_hash=anchor_after_block_hash,
            ring_buffer_size=ring_buffer_size,
        )
        for sample in samples:
            _check_cancel(cancel_event)
            session.ingest_sensor_sample(sample, sensor_id=sensor_id)
        _check_cancel(cancel_event)
        return session.freeze_and_seal(
            out_stream_path,
            also_write_bundle=also_write_bundle,
            ai_claim=ai_claim,
            overwrite=overwrite,
        )

    def seal_serial_sensor_capture(
        self,
        port: str,
        out_stream_path: str,
        *,
        stream_id: str,
        sensor_id: str = "serial-sensor",
        baudrate: int = 115200,
        max_samples: int = 16,
        timeout_s: float = 2.0,
        privkey_hex: str,
        pqc_privkey_hex: Optional[str] = None,
        pqc_pubkey: Optional[str] = None,
        pqc_alg: Optional[str] = None,
        checkpoint_interval: int = 8,
        anchor_after_block_hash: Optional[str] = None,
        ring_buffer_size: Optional[int] = None,
        also_write_bundle: bool = True,
        ai_claim: str = "",
        overwrite: bool = False,
        cancel_event: Optional[threading.Event] = None,
    ):
        """Read newline-delimited JSON samples from a Serial/COM sensor and seal as `VERITAS-STREAM-V1`."""
        from veritas_desktop.notary.live_capture import (
            LiveSealedCaptureSession,
            read_serial_sensor_lines,
        )

        _check_cancel(cancel_event)
        priv_bytes = _parse_privkey_hex(privkey_hex)
        pqc_priv_bytes: Optional[bytes] = None
        eff_pqc_alg: Optional[str] = pqc_alg
        if pqc_privkey_hex is not None and pqc_privkey_hex.strip():
            pqc_priv_bytes = _parse_pqc_privkey_hex(pqc_privkey_hex, alg=pqc_alg)
            if eff_pqc_alg is None:
                eff_pqc_alg = _infer_pqc_alg_from_privkey(pqc_priv_bytes)
        norm_pqc_pub = _normalize_pqc_key_or_pin(pqc_pubkey)

        samples = read_serial_sensor_lines(
            port,
            baudrate=baudrate,
            max_samples=max_samples,
            timeout_s=timeout_s,
        )
        _check_cancel(cancel_event)
        session = LiveSealedCaptureSession(
            stream_id,
            source_kind="sensor_telemetry",
            privkey=priv_bytes,
            pqc_privkey=pqc_priv_bytes,
            pqc_pubkey=norm_pqc_pub,
            pqc_alg=eff_pqc_alg,
            checkpoint_interval=checkpoint_interval,
            anchor_after_block_hash=anchor_after_block_hash,
            ring_buffer_size=ring_buffer_size,
        )
        for sample in samples:
            _check_cancel(cancel_event)
            session.ingest_sensor_sample(sample, sensor_id=sensor_id)
        _check_cancel(cancel_event)
        return session.freeze_and_seal(
            out_stream_path,
            also_write_bundle=also_write_bundle,
            ai_claim=ai_claim,
            overwrite=overwrite,
        )

    # ── BCI / EEG (BrainFlow + Synthetic Fallback) & Mind Machine / AVS ───────
    def bci_brainflow_available(self) -> bool:
        """Return True iff optional `brainflow` library is installed."""
        from veritas_desktop.notary.bci_adapter import brainflow_available

        return bool(brainflow_available())

    def bci_profiles(self) -> Dict[str, Dict[str, Any]]:
        """Return available BCI board profiles (`synthetic`, `muse_2`, `muse_s`, `openbci_*`)."""
        from veritas_desktop.notary.bci_adapter import BCI_BOARD_PROFILES

        return {k: dict(v) for k, v in BCI_BOARD_PROFILES.items()}

    def sample_bci_preview(
        self,
        *,
        profile: str = "synthetic",
        epochs: int = 3,
        window_s: float = 0.5,
        synthetic_mode: str = "alpha_relax",
        serial_port: str = "",
        mac_address: str = "",
        seed: Optional[int] = None,
        cancel_event: Optional[threading.Event] = None,
    ) -> List[Dict[str, Any]]:
        """Capture privacy-preserving spectral EEG epoch summaries without writing to disk."""
        from veritas_desktop.notary.bci_adapter import BciSession

        if epochs < 1 or epochs > 200:
            raise ValueError("epochs musi należeć do zakresu [1, 200].")
        _check_cancel(cancel_event)
        out: List[Dict[str, Any]] = []
        with BciSession(
            profile=profile,
            serial_port=serial_port,
            mac_address=mac_address,
            synthetic_mode=synthetic_mode,
            seed=seed,
        ) as sess:
            for _ in range(int(epochs)):
                _check_cancel(cancel_event)
                ep = sess.read_epoch(window_s=window_s, realtime_sleep=False)
                out.append(ep.to_telemetry_dict())
        return out

    def seal_bci_session(
        self,
        out_stream_path: str,
        *,
        stream_id: str,
        privkey_hex: str,
        profile: str = "synthetic",
        epochs: int = 4,
        window_s: float = 0.5,
        synthetic_mode: str = "alpha_relax",
        serial_port: str = "",
        mac_address: str = "",
        pqc_privkey_hex: Optional[str] = None,
        pqc_pubkey: Optional[str] = None,
        pqc_alg: Optional[str] = None,
        checkpoint_interval: int = 4,
        anchor_after_block_hash: Optional[str] = None,
        also_write_bundle: bool = True,
        ai_claim: str = "",
        overwrite: bool = False,
        seed: Optional[int] = None,
        cancel_event: Optional[threading.Event] = None,
    ):
        """Capture BCI/EEG band-power epochs (biometric-safe summaries) into `VERITAS-STREAM-V1`."""
        from veritas_desktop.notary.bci_adapter import BCI_EPISTEMIC_NOTICE, BciSession
        from veritas_desktop.notary.live_capture import LiveSealedCaptureSession

        if epochs < 1 or epochs > 1000:
            raise ValueError("epochs musi należeć do zakresu [1, 1000].")
        _check_cancel(cancel_event)
        priv_bytes = _parse_privkey_hex(privkey_hex)
        pqc_priv_bytes: Optional[bytes] = None
        eff_pqc_alg: Optional[str] = pqc_alg
        if pqc_privkey_hex is not None and pqc_privkey_hex.strip():
            pqc_priv_bytes = _parse_pqc_privkey_hex(pqc_privkey_hex, alg=pqc_alg)
            if eff_pqc_alg is None:
                eff_pqc_alg = _infer_pqc_alg_from_privkey(pqc_priv_bytes)
        norm_pqc_pub = _normalize_pqc_key_or_pin(pqc_pubkey)

        session = LiveSealedCaptureSession(
            stream_id,
            source_kind="bci_eeg",
            privkey=priv_bytes,
            pqc_privkey=pqc_priv_bytes,
            pqc_pubkey=norm_pqc_pub,
            pqc_alg=eff_pqc_alg,
            checkpoint_interval=checkpoint_interval,
            anchor_after_block_hash=anchor_after_block_hash,
        )
        with BciSession(
            profile=profile,
            serial_port=serial_port,
            mac_address=mac_address,
            synthetic_mode=synthetic_mode,
            seed=seed,
        ) as bci:
            for _ in range(int(epochs)):
                _check_cancel(cancel_event)
                ep = bci.read_epoch(window_s=window_s, realtime_sleep=False)
                session.ingest_sensor_sample(
                    ep.to_telemetry_dict(),
                    sensor_id=f"bci:{profile}",
                )
        _check_cancel(cancel_event)
        eff_claim = (
            f"{ai_claim.strip()} | {BCI_EPISTEMIC_NOTICE}"
            if ai_claim and ai_claim.strip()
            else f"BCI EEG spectral session ({profile}, {epochs} epochs) | {BCI_EPISTEMIC_NOTICE}"
        )
        return session.freeze_and_seal(
            out_stream_path,
            also_write_bundle=also_write_bundle,
            ai_claim=eff_claim,
            overwrite=overwrite,
        )

    def avs_presets(self) -> Dict[str, Dict[str, Any]]:
        """Return built-in Mind Machine / AVS audio entrainment presets."""
        from veritas_desktop.workbench.avs_mind_machine import AVS_PRESETS

        return {k: dict(v) for k, v in AVS_PRESETS.items()}

    def render_avs_session(
        self,
        out_wav_path: str,
        *,
        preset: Optional[str] = None,
        mode: str = "binaural",
        carrier_hz: float = 220.0,
        beat_start_hz: float = 10.0,
        beat_end_hz: float = 10.0,
        duration_s: float = 10.0,
        sample_rate: int = 44100,
        ambient_noise_gain: float = 0.04,
        enable_audiostrobe: bool = False,
        audiostrobe_alternate_eyes: bool = False,
        photosensitive_acknowledged: bool = False,
        also_seal_bundle: bool = False,
        privkey_hex: Optional[str] = None,
        pqc_privkey_hex: Optional[str] = None,
        pqc_pubkey: Optional[str] = None,
        pqc_alg: Optional[str] = None,
        ai_claim: str = "",
        overwrite: bool = False,
        cancel_event: Optional[threading.Event] = None,
    ) -> Dict[str, Any]:
        """Synthesize a deterministic AVS WAV session (AudioStrobe gated fail-closed) and optionally seal it."""
        from veritas_desktop.workbench.avs_mind_machine import (
            AvsSessionConfig,
            config_from_preset,
            export_avs_wav,
        )

        _check_cancel(cancel_event)
        if preset:
            cfg = config_from_preset(
                preset,
                duration_s=duration_s,
                sample_rate=sample_rate,
                enable_audiostrobe=enable_audiostrobe,
                audiostrobe_alternate_eyes=audiostrobe_alternate_eyes,
                photosensitive_acknowledged=photosensitive_acknowledged,
            )
        else:
            cfg = AvsSessionConfig(
                mode=mode,
                carrier_hz=carrier_hz,
                beat_start_hz=beat_start_hz,
                beat_end_hz=beat_end_hz,
                duration_s=duration_s,
                sample_rate=sample_rate,
                ambient_noise_gain=ambient_noise_gain,
                enable_audiostrobe=enable_audiostrobe,
                audiostrobe_alternate_eyes=audiostrobe_alternate_eyes,
                photosensitive_acknowledged=photosensitive_acknowledged,
            )
        render_res = export_avs_wav(cfg, out_wav_path, overwrite=overwrite)
        _check_cancel(cancel_event)

        seal_res = None
        if also_seal_bundle:
            eff_claim = ai_claim.strip() or (
                f"AVS Mind Machine session ({render_res.mode}, "
                f"{render_res.beat_start_hz:.1f}->{render_res.beat_end_hz:.1f} Hz, "
                f"AudioStrobe={'ON' if render_res.audiostrobe_enabled else 'OFF'})"
            )
            seal_res = self.seal_target(
                render_res.wav_path,
                output_dir=str(Path(render_res.wav_path).parent),
                ai_claim=eff_claim,
                privkey_hex=privkey_hex,
                pqc_privkey_hex=pqc_privkey_hex,
                pqc_pubkey=pqc_pubkey,
                pqc_alg=pqc_alg,
                export_receipt=False,
                overwrite=overwrite,
                cancel_event=cancel_event,
            )

        return {
            "render": render_res,
            "seal": seal_res,
        }

    # ── Executable Signatures: veritas_capability_v1 + BIP-340 Adaptor + Taproot MAST ──
    def generate_adaptor_witness(self) -> Tuple[str, str]:
        """Generate a fresh CSPRNG BIP-340 adaptor witness `(secret_t_hex, point_T_hex)`."""
        from veritas_desktop.signing.adaptor_schnorr import generate_adaptor_secret

        t_bytes, pt_bytes = generate_adaptor_secret()
        return t_bytes.hex(), pt_bytes.hex()

    def create_adaptor_presignature(
        self,
        privkey_hex: str,
        message_utf8: str,
        adaptor_point_hex: str,
    ) -> Dict[str, Any]:
        """Create a verifiable BIP-340 adaptor pre-signature over SHA-256(message_utf8)."""
        from veritas_desktop.signing.adaptor_schnorr import adaptor_presign_message

        priv = _parse_privkey_hex(privkey_hex)
        pt = bytes.fromhex(str(adaptor_point_hex or "").strip())
        ps = adaptor_presign_message(priv, str(message_utf8).encode("utf-8"), pt)
        return ps.to_dict()

    def adapt_and_extract_presignature(
        self,
        presig_dict: Mapping[str, Any],
        adaptor_secret_hex: str,
        *,
        message_utf8: str,
    ) -> Dict[str, str]:
        """Adapt pre-signature with secret `t` into a valid BIP-340 sig and prove extraction of `t`."""
        from veritas_desktop.signing.adaptor_schnorr import (
            AdaptorPreSignature,
            adaptor_adapt,
            adaptor_extract_message,
        )

        ps = AdaptorPreSignature.from_dict(presig_dict)
        secret_b = _parse_privkey_hex(adaptor_secret_hex)
        sig64 = adaptor_adapt(ps, secret_b)
        extracted = adaptor_extract_message(
            ps,
            sig64,
            pubkey_xonly=bytes.fromhex(ps.pubkey_xonly_hex),
            message=str(message_utf8).encode("utf-8"),
        )
        return {
            "completed_bip340_sig_hex": sig64.hex(),
            "extracted_secret_hex": extracted.hex(),
        }

    def build_taproot_policy_mast(
        self,
        internal_pubkey_hex: str,
        clauses: Sequence[Mapping[str, Any]],
    ) -> Dict[str, Any]:
        """Compile named Tapscript policy clauses into a verified BIP-341 Taproot MAST commitment."""
        from veritas_desktop.signing.taproot_mast import (
            build_taproot_mast,
            compile_policy_tapleaf,
            verify_taproot_mast_commitment,
        )

        leaves: List[Tuple[str, bytes]] = []
        for idx, clause in enumerate(clauses):
            name = str(clause.get("name") or f"clause_{idx}")
            pk = str(clause.get("pubkey_xonly") or internal_pubkey_hex).strip()
            csv_d = clause.get("csv_delay_blocks")
            hl = clause.get("hashlock_sha256")
            script = compile_policy_tapleaf(
                pk,
                csv_delay_blocks=int(csv_d) if csv_d is not None else None,
                hashlock_sha256_hex=str(hl).strip() if hl else None,
            )
            leaves.append((name, script))

        mast = build_taproot_mast(internal_pubkey_hex, leaves)
        ok, errs = verify_taproot_mast_commitment(mast)
        if not ok:
            raise RuntimeError("Błąd wewnętrznej weryfikacji BIP-341 MAST: " + "; ".join(errs))
        return mast.to_dict()

    def issue_executable_capability(
        self,
        *,
        action: str,
        intent: str,
        predicate: Mapping[str, Any],
        privkey_hex: str,
        hypothesis: str = "Execution preconditions satisfied deterministically",
        falsifier: str = "Any predicate, signature, expiry, replay, or L1 witness mismatch fails closed",
        expires_at_height: Optional[int] = None,
        max_uses: int = 1,
        pqc_privkey_hex: Optional[str] = None,
        pqc_pubkey: Optional[str] = None,
        pqc_alg: Optional[str] = None,
        adaptor_presig_dict: Optional[Mapping[str, Any]] = None,
        adaptor_required: bool = True,
        taproot_mast_dict: Optional[Mapping[str, Any]] = None,
        out_path: Optional[str] = None,
        overwrite: bool = False,
    ) -> Dict[str, Any]:
        """Issue and sign a `veritas_capability_v1` executable mandate (optionally persisted atomically)."""
        from veritas_desktop.signing.adaptor_schnorr import AdaptorPreSignature
        from veritas_desktop.signing.executable_capability import build_executable_capability
        from veritas_desktop.signing.taproot_mast import TaprootMastCommitment

        priv = _parse_privkey_hex(privkey_hex)
        pqc_priv: Optional[bytes] = None
        eff_alg = pqc_alg
        if pqc_privkey_hex is not None and pqc_privkey_hex.strip():
            pqc_priv = _parse_pqc_privkey_hex(pqc_privkey_hex, alg=pqc_alg)
            if eff_alg is None:
                eff_alg = _infer_pqc_alg_from_privkey(pqc_priv)

        ps = AdaptorPreSignature.from_dict(adaptor_presig_dict) if adaptor_presig_dict else None
        mast = TaprootMastCommitment.from_dict(taproot_mast_dict) if taproot_mast_dict else None

        doc = build_executable_capability(
            action=action,
            intent=intent,
            predicate=predicate,
            issuer_privkey=priv,
            hypothesis=hypothesis,
            falsifier=falsifier,
            expires_at_height=expires_at_height,
            max_uses=max_uses,
            issuer_pqc_privkey=pqc_priv,
            issuer_pqc_pubkey=_normalize_pqc_key_or_pin(pqc_pubkey),
            issuer_pqc_alg=eff_alg,
            adaptor_presig=ps,
            adaptor_required=adaptor_required,
            taproot_mast=mast,
        )
        if out_path:
            _atomic_write_json(Path(out_path).expanduser(), doc, mode=0o644, overwrite=overwrite)
        return doc

    def verify_and_execute_capability(
        self,
        capability: Mapping[str, Any],
        *,
        expected_action: str,
        context: Mapping[str, Any],
        handler=None,
        current_height: Optional[int] = None,
        witness_adaptor_secret_hex: Optional[str] = None,
        require_pqc: bool = False,
        trusted_issuer_pubkeys: Optional[Sequence[str]] = None,
        trusted_issuer_pqc_pubkeys: Optional[Sequence[str]] = None,
    ):
        """Verify and fail-closed execute a `veritas_capability_v1` mandate with audit trace."""
        from veritas_desktop.signing.executable_capability import CapabilityEnforcer

        enforcer = CapabilityEnforcer(
            require_pqc=require_pqc,
            trusted_issuer_pubkeys=trusted_issuer_pubkeys,
            trusted_issuer_pqc_pubkeys=trusted_issuer_pqc_pubkeys,
        )
        secret_b = (
            _parse_privkey_hex(witness_adaptor_secret_hex)
            if isinstance(witness_adaptor_secret_hex, str) and witness_adaptor_secret_hex.strip()
            else None
        )
        eff_handler = handler or (lambda ctx: {"authorized_action": expected_action, "context_keys": sorted(ctx.keys())})
        return enforcer.execute(
            capability,
            expected_action=expected_action,
            context=context,
            handler=eff_handler,
            current_height=current_height,
            witness_adaptor_secret=secret_b,
        )

    # ── Accountable Domain Model Packager & Fail-Closed Pre-Launch Gate ───────
    def domain_model_templates(self) -> Dict[str, Dict[str, Any]]:
        """Return built-in domain accountability templates (`local_gguf_lora`, `finance_treasury`, etc.)."""
        from veritas_desktop.ai.domain_model_pack import DOMAIN_TEMPLATES

        return {k: dict(v) for k, v in DOMAIN_TEMPLATES.items()}

    def package_domain_model(
        self,
        model_dir: str,
        output_dir: str,
        *,
        domain: str = "local_gguf_lora",
        model_name: str,
        model_version: str = "1.0.0",
        accountable_party: str,
        privkey_hex: str,
        action: Optional[str] = None,
        intent: Optional[str] = None,
        expires_at_height: Optional[int] = None,
        min_height: Optional[int] = None,
        max_uses: Optional[int] = None,
        max_amount_sats: Optional[int] = None,
        reviewer_pubkeys: Optional[Sequence[str]] = None,
        min_reviewers: Optional[int] = None,
        peer_id: Optional[str] = None,
        pqc_privkey_hex: Optional[str] = None,
        pqc_pubkey: Optional[str] = None,
        pqc_alg: Optional[str] = None,
        adaptor_presig_dict: Optional[Mapping[str, Any]] = None,
        adaptor_required: bool = True,
        attach_taproot_mast: bool = False,
        export_receipt: bool = True,
        overwrite: bool = False,
        cancel_event: Optional[threading.Event] = None,
    ):
        """Freeze a domain AI model directory (GGUF/LoRA/prompt) into a signed Accountability Pack."""
        from veritas_desktop.ai.domain_model_pack import package_domain_model
        from veritas_desktop.signing.adaptor_schnorr import AdaptorPreSignature

        _check_cancel(cancel_event)
        priv = _parse_privkey_hex(privkey_hex)
        pqc_priv: Optional[bytes] = None
        eff_alg = pqc_alg
        if pqc_privkey_hex is not None and pqc_privkey_hex.strip():
            pqc_priv = _parse_pqc_privkey_hex(pqc_privkey_hex, alg=pqc_alg)
            if eff_alg is None:
                eff_alg = _infer_pqc_alg_from_privkey(pqc_priv)
        ps = AdaptorPreSignature.from_dict(adaptor_presig_dict) if adaptor_presig_dict else None
        res = package_domain_model(
            model_dir,
            output_dir,
            domain=domain,
            model_name=model_name,
            model_version=model_version,
            accountable_party=accountable_party,
            issuer_privkey=priv,
            action=action,
            intent=intent,
            expires_at_height=expires_at_height,
            min_height=min_height,
            max_uses=max_uses,
            max_amount_sats=max_amount_sats,
            reviewer_pubkeys=reviewer_pubkeys,
            min_reviewers=min_reviewers,
            peer_id=peer_id,
            issuer_pqc_privkey=pqc_priv,
            issuer_pqc_pubkey=_normalize_pqc_key_or_pin(pqc_pubkey),
            issuer_pqc_alg=eff_alg,
            adaptor_presig=ps,
            adaptor_required=adaptor_required,
            attach_taproot_mast=attach_taproot_mast,
            export_receipt=export_receipt,
            overwrite=overwrite,
        )
        _check_cancel(cancel_event)
        return res

    def verify_and_arm_domain_model(
        self,
        pack_path: str,
        model_dir: str,
        *,
        expected_action: Optional[str] = None,
        context: Optional[Mapping[str, Any]] = None,
        current_height: Optional[int] = None,
        witness_adaptor_secret_hex: Optional[str] = None,
        require_pqc: bool = False,
        trusted_publisher_pubkeys: Optional[Sequence[str]] = None,
        trusted_publisher_pqc_pubkeys: Optional[Sequence[str]] = None,
        flight_recorder_path: Optional[str] = None,
        launcher_privkey_hex: Optional[str] = None,
        launch_handler=None,
        cancel_event: Optional[threading.Event] = None,
    ):
        """Run the fail-closed Pre-Launch Gate verifying live model weights, signatures, and capability AST."""
        from veritas_desktop.ai.domain_model_pack import DomainModelGate

        _check_cancel(cancel_event)
        gate = DomainModelGate(
            require_pqc=require_pqc,
            trusted_publisher_pubkeys=trusted_publisher_pubkeys,
            trusted_publisher_pqc_pubkeys=trusted_publisher_pqc_pubkeys,
        )
        secret_b = (
            _parse_privkey_hex(witness_adaptor_secret_hex)
            if isinstance(witness_adaptor_secret_hex, str) and witness_adaptor_secret_hex.strip()
            else None
        )
        launcher_sk = (
            _parse_privkey_hex(launcher_privkey_hex)
            if isinstance(launcher_privkey_hex, str) and launcher_privkey_hex.strip()
            else None
        )
        res = gate.verify_and_arm(
            pack_path,
            model_dir,
            expected_action=expected_action,
            context=context,
            current_height=current_height,
            witness_adaptor_secret=secret_b,
            flight_recorder_path=flight_recorder_path,
            launcher_privkey=launcher_sk,
            launch_handler=launch_handler,
        )
        _check_cancel(cancel_event)
        return res

    def pqc_backend_name(self, *, alg: str = _PQC_ALG_SLH_DSA) -> Optional[str]:
        """Return active NIST FIPS 205 / FIPS 204 backend name for `alg`, or None if unavailable."""
        from veritas_lite.pqc_core import get_pqc_backend

        if "alg" in inspect.signature(get_pqc_backend).parameters:
            backend = get_pqc_backend(alg=alg)
        elif alg == _PQC_ALG_SLH_DSA:
            backend = get_pqc_backend()
        else:
            return None
        return backend.name if backend is not None else None

    def generate_pqc_keypair(self, *, alg: str = _PQC_ALG_SLH_DSA) -> Tuple[str, str]:
        """Generate a PQC keypair (`SLH-DSA-SHA2-128s` or `ML-DSA-87`) as `(pqc_pubkey, pqc_privkey_hex)`."""
        from veritas_lite import pqc_core

        if "alg" in inspect.signature(pqc_core.get_pqc_backend).parameters:
            backend = pqc_core.get_pqc_backend(alg=alg)
        elif alg == _PQC_ALG_SLH_DSA:
            backend = pqc_core.get_pqc_backend()
        else:
            raise ValueError(
                f"Algorytm {alg!r} wymaga veritas-lite>=1.3.0 (aktywna wersja: {self.engine_version})."
            )
        if backend is None:
            raise RuntimeError(
                f"{pqc_core.PQC_BACKEND_UNAVAILABLE}: zainstaluj opcjonalny pakiet veritas-lite[pqc] lub veritas-lite[pqc-pycryptodome]."
            )
        pk_bytes, sk_bytes = backend.keygen()
        encode_fn = getattr(pqc_core, "encode_pqc_pubkey", None)
        if callable(encode_fn):
            pub_str = encode_fn(pk_bytes, alg=alg)
        else:
            pub_str = pk_bytes.hex()
        return pub_str, sk_bytes.hex()

    # ── A. Seal / Notarize (File or Directory) ────────────────────────────────
    def seal_target(
        self,
        target_path: str,
        *,
        output_dir: Optional[str] = None,
        ai_claim: str = "",
        privkey_hex: Optional[str] = None,
        pqc_privkey_hex: Optional[str] = None,
        pqc_pubkey: Optional[str] = None,
        pqc_alg: Optional[str] = None,
        export_receipt: bool = False,
        overwrite: bool = False,
        cancel_event: Optional[threading.Event] = None,
    ) -> SealResult:
        """Freeze a directory (`veritas_manifest_v1`) or single file into a signed `veritas_ai_bundle_v1`."""
        _check_cancel(cancel_event)
        target = Path(target_path).expanduser().resolve()
        if not target.exists():
            raise FileNotFoundError(f"Ścieżka źródłowa nie istnieje: {target}")

        out_root = Path(output_dir).expanduser().resolve() if output_dir else target.parent
        out_root.mkdir(parents=True, exist_ok=True)

        priv_bytes: Optional[bytes] = None
        if privkey_hex is not None and privkey_hex.strip():
            priv_bytes = _parse_privkey_hex(privkey_hex)

        pqc_priv_bytes: Optional[bytes] = None
        eff_pqc_alg: Optional[str] = pqc_alg
        if pqc_privkey_hex is not None and pqc_privkey_hex.strip():
            pqc_priv_bytes = _parse_pqc_privkey_hex(pqc_privkey_hex, alg=pqc_alg)
            if eff_pqc_alg is None:
                eff_pqc_alg = _infer_pqc_alg_from_privkey(pqc_priv_bytes)
        norm_pqc_pub = _normalize_pqc_key_or_pin(pqc_pubkey)

        is_dir = target.is_dir()
        manifest_path: Optional[Path] = None
        manifest_file_count: Optional[int] = None
        manifest_root: Optional[str] = None

        if is_dir:
            base_name = target.name or "directory"
            manifest_path = out_root / f"{base_name}.manifest.json"
            bundle_path = out_root / f"{base_name}.bundle.json"
            receipt_path = out_root / f"{base_name}.receipt.md" if export_receipt else None
        else:
            manifest_path = None
            bundle_path = out_root / f"{target.name}.bundle.json"
            receipt_path = out_root / f"{target.name}.receipt.md" if export_receipt else None

        # Pre-check all destination paths before writing any file (atomic fail-closed UX).
        if manifest_path is not None:
            _ensure_safe_output_path(manifest_path, overwrite=overwrite)
        _ensure_safe_output_path(bundle_path, overwrite=overwrite)
        if receipt_path is not None:
            _ensure_safe_output_path(receipt_path, overwrite=overwrite)

        _check_cancel(cancel_event)
        if is_dir:
            manifest = build_manifest(str(target))
            _check_cancel(cancel_event)
            write_manifest(manifest, str(manifest_path))
            manifest_file_count = int(manifest["file_count"])
            manifest_root = str(manifest["root_sha256"])
            content_for_bundle = manifest_path
        else:
            content_for_bundle = target

        _check_cancel(cancel_event)
        bundle_kwargs: Dict[str, Any] = {
            "content_path": str(content_for_bundle),
            "ai_claim": ai_claim or "",
            "sign_privkey": priv_bytes,
            "sign_pqc_privkey": pqc_priv_bytes,
            "pqc_pubkey": norm_pqc_pub,
        }
        if eff_pqc_alg is not None:
            if "pqc_alg" in inspect.signature(build_ai_bundle).parameters:
                bundle_kwargs["pqc_alg"] = eff_pqc_alg
            elif eff_pqc_alg != _PQC_ALG_SLH_DSA:
                raise ValueError(
                    f"Algorytm {eff_pqc_alg!r} wymaga veritas-lite>=1.3.0 (aktywna wersja: {self.engine_version})."
                )
        bundle = build_ai_bundle(**bundle_kwargs)
        _check_cancel(cancel_event)
        write_ai_bundle(bundle, str(bundle_path))

        b_digest = compute_bundle_digest(bundle)
        sigs = bundle.get("signatures") if isinstance(bundle.get("signatures"), Mapping) else {}
        sig_scheme = str(sigs.get("scheme") or ("unsigned" if not sigs.get("schnorr_hex") else "legacy"))
        signer_pub = str(sigs.get("pubkey") or "").strip().lower() or None
        pqc_pub = _normalize_pqc_key_or_pin(sigs.get("pqc_pubkey"))
        res_pqc_alg = str(sigs.get("pqc_alg") or "").strip() or None

        receipt_md: Optional[str] = None
        receipt_out_str: Optional[str] = None
        if receipt_path is not None:
            _check_cancel(cancel_event)
            receipt_md = build_receipt_markdown(
                bundle,
                bundle_path=str(bundle_path),
                content_path=str(content_for_bundle),
                content_sha256_live=str(bundle.get("content_sha256") or ""),
            )
            receipt_out_str = write_receipt(
                bundle,
                str(receipt_path),
                bundle_path=str(bundle_path),
                content_path=str(content_for_bundle),
                content_sha256_live=str(bundle.get("content_sha256") or ""),
            )

        em_view = _extract_epistemic_mass_view(bundle)
        if em_view is None:
            raise RuntimeError("Nieprawidłowa struktura epistemic_mass zwrócona przez veritas_lite.")

        seal_obj = bundle.get("seal") if isinstance(bundle.get("seal"), Mapping) else {}
        return SealResult(
            target_path=str(target),
            is_directory=is_dir,
            manifest_path=str(manifest_path) if manifest_path is not None else None,
            manifest_file_count=manifest_file_count,
            manifest_root_sha256=manifest_root,
            bundle_path=str(bundle_path),
            bundle_digest=b_digest,
            content_sha256=str(bundle.get("content_sha256") or ""),
            content_blake2b=str(bundle.get("content_blake2b") or ""),
            seal_id=str(seal_obj.get("seal_id") or ""),
            signature_scheme=sig_scheme,
            signer_pubkey=signer_pub,
            receipt_path=receipt_out_str,
            receipt_markdown=receipt_md,
            epistemic_mass=em_view,
            pqc_pubkey=pqc_pub,
            pqc_alg=res_pqc_alg,
        )

    # ── B. Verify / Audit (Fail-Closed Inspector) ─────────────────────────────
    def verify_bundle(
        self,
        bundle_path: str,
        *,
        content_path: Optional[str] = None,
        require_signature: bool = True,
        require_envelope_signature: bool = True,
        require_canonical_mass: bool = True,
        require_pqc: bool = False,
        expected_pubkey: Optional[str] = None,
        expected_pqc_pubkey: Optional[str] = None,
        expected_verifier_pubkeys: Optional[Union[Sequence[str], str]] = None,
        expected_verifier_pqc_pubkeys: Optional[Union[Sequence[str], str]] = None,
        allow_unpinned_verifiers: bool = True,
        run_check_v1: bool = False,
        cancel_event: Optional[threading.Event] = None,
    ) -> VerifyResult:
        """Strictly parse and fail-closed verify a `veritas_ai_bundle_v1` JSON file."""
        _check_cancel(cancel_event)
        b_path = Path(os.fspath(bundle_path)).expanduser().resolve()
        c_path_str: Optional[str] = None
        norm_content = _norm_opt_path(content_path)
        if norm_content is not None:
            c_path_str = str(Path(norm_content).expanduser().resolve())

        exp_pk = (
            expected_pubkey.strip().lower()
            if isinstance(expected_pubkey, str) and expected_pubkey.strip()
            else None
        )
        exp_pqc_pk = _normalize_pqc_key_or_pin(expected_pqc_pubkey)
        eff_require_pqc = bool(
            require_pqc
            or exp_pqc_pk is not None
            or expected_verifier_pqc_pubkeys is not None
        )
        eff_require_sig = bool(require_signature or exp_pk is not None)

        def _run_check_file() -> Tuple[bool, Optional[str]]:
            cf_params = inspect.signature(check_file).parameters
            cf_kwargs: Dict[str, Any] = {"require_pqc": eff_require_pqc}
            if "expected_pubkey" in cf_params:
                cf_kwargs["expected_pubkey"] = exp_pk
            if "expected_pqc_pubkey" in cf_params:
                cf_kwargs["expected_pqc_pubkey"] = exp_pqc_pk
            if "expected_verifier_pubkeys" in cf_params:
                cf_kwargs["expected_verifier_pubkeys"] = expected_verifier_pubkeys
            if "expected_verifier_pqc_pubkeys" in cf_params:
                cf_kwargs["expected_verifier_pqc_pubkeys"] = expected_verifier_pqc_pubkeys
            if "allow_unpinned_verifiers" in cf_params:
                cf_kwargs["allow_unpinned_verifiers"] = bool(allow_unpinned_verifiers)
            return check_file(str(b_path), **cf_kwargs)

        try:
            bundle = strict_json_load_file(b_path)
        except (OSError, json.JSONDecodeError, ValueError) as exc:
            check_ok: Optional[bool] = False if run_check_v1 else None
            check_reason: Optional[str] = None
            if run_check_v1:
                check_ok, check_reason = _run_check_file()
            return VerifyResult(
                ok=False,
                verdict="FAIL",
                bundle_path=str(b_path),
                content_path=c_path_str,
                errors=(f"Błąd ścisłego parsowania JSON: {exc}",),
                notes=(),
                warnings=(),
                epistemic_mass_status="INVALID",
                epistemic_mass=None,
                bundle_digest=None,
                signature_scheme=None,
                signer_pubkey=None,
                check_v1_ok=check_ok,
                check_v1_reason=check_reason,
            )

        _check_cancel(cancel_event)
        if not isinstance(bundle, dict):
            check_ok = False if run_check_v1 else None
            check_reason = "SCHEMA" if run_check_v1 else None
            return VerifyResult(
                ok=False,
                verdict="FAIL",
                bundle_path=str(b_path),
                content_path=c_path_str,
                errors=("Bundle JSON musi być obiektem.",),
                notes=(),
                warnings=(),
                epistemic_mass_status="INVALID",
                epistemic_mass=None,
                bundle_digest=None,
                signature_scheme=None,
                signer_pubkey=None,
                check_v1_ok=check_ok,
                check_v1_reason=check_reason,
            )

        vb_params = inspect.signature(verify_bundle_dict).parameters
        vb_kwargs: Dict[str, Any] = {
            "content_path": c_path_str,
            "require_signature": eff_require_sig,
            "require_envelope_signature": bool(require_envelope_signature),
            "require_canonical_mass": bool(require_canonical_mass),
            "require_pqc": eff_require_pqc,
        }
        if "expected_verifier_pubkeys" in vb_params:
            vb_kwargs["expected_verifier_pubkeys"] = expected_verifier_pubkeys
        if "expected_verifier_pqc_pubkeys" in vb_params:
            vb_kwargs["expected_verifier_pqc_pubkeys"] = expected_verifier_pqc_pubkeys
        if "allow_unpinned_verifiers" in vb_params:
            vb_kwargs["allow_unpinned_verifiers"] = bool(allow_unpinned_verifiers)

        errs, notes = verify_bundle_dict(bundle, **vb_kwargs)

        if any(
            pin is not None
            for pin in (
                exp_pk,
                exp_pqc_pk,
                expected_verifier_pubkeys,
                expected_verifier_pqc_pubkeys,
            )
        ):
            for p_err in verify_bundle_key_pins(
                bundle,
                expected_pubkey=exp_pk,
                expected_pqc_pubkey=exp_pqc_pk,
                expected_verifier_pubkeys=expected_verifier_pubkeys,
                expected_verifier_pqc_pubkeys=expected_verifier_pqc_pubkeys,
            ):
                if p_err not in errs:
                    errs.append(p_err)

        if not allow_unpinned_verifiers and not any("UNPINNED_VERIFIER" in e for e in errs):
            errs.extend(
                _symmetric_unpinned_verifier_errors(
                    bundle,
                    eff_require_pqc=eff_require_pqc,
                    expected_verifier_pubkeys=expected_verifier_pubkeys,
                    expected_verifier_pqc_pubkeys=expected_verifier_pqc_pubkeys,
                )
            )

        warnings: List[str] = []
        sigs = bundle.get("signatures") if isinstance(bundle.get("signatures"), Mapping) else {}
        sig_scheme: Optional[str] = None
        signer_pub: Optional[str] = None
        pqc_pub: Optional[str] = None
        pqc_alg_val: Optional[str] = None
        if isinstance(sigs, Mapping):
            raw_scheme = str(sigs.get("scheme") or "").strip()
            has_sig_hex = bool(sigs.get("schnorr_hex"))
            if has_sig_hex and not raw_scheme:
                sig_scheme = "legacy-content-sha256"
                warnings.append(
                    "OSTRZEŻENIE LEGACY: podpis obejmuje wyłącznie content_sha256 (brak schematu "
                    f"{BUNDLE_SIG_SCHEME_V1} / {BUNDLE_SIG_SCHEME_V2}); pola ai_claim/identity/seal nie są objęte pełną kopertą."
                )
            elif raw_scheme:
                sig_scheme = raw_scheme
            else:
                sig_scheme = "unsigned"
            pk_val = str(sigs.get("pubkey") or "").strip().lower()
            signer_pub = pk_val or None
            pqc_pub = _normalize_pqc_key_or_pin(sigs.get("pqc_pubkey"))
            pqc_alg_val = str(sigs.get("pqc_alg") or "").strip() or None

        for note in notes:
            if "legacy" in note.lower() and note not in warnings:
                warnings.append(note)

        if signer_pub is None and isinstance(bundle.get("identity"), Mapping):
            ident_pk, ident_errs = resolve_identity_pubkey(bundle.get("identity"))
            if not ident_errs and ident_pk:
                signer_pub = ident_pk
        if pqc_pub is None and isinstance(bundle.get("identity"), Mapping):
            pqc_pub = _normalize_pqc_key_or_pin(bundle.get("identity", {}).get("pqc_pubkey"))
        if pqc_alg_val is None and isinstance(bundle.get("identity"), Mapping):
            pqc_alg_val = str(bundle.get("identity", {}).get("pqc_alg") or "").strip() or None

        try:
            b_digest: Optional[str] = compute_bundle_digest(bundle)
        except (ValueError, TypeError):
            b_digest = None

        em_status = classify_epistemic_mass(bundle)
        em_view = _extract_epistemic_mass_view(bundle)

        check_ok_val: Optional[bool] = None
        check_reason_val: Optional[str] = None
        if run_check_v1:
            _check_cancel(cancel_event)
            check_ok_val, check_reason_val = _run_check_file()
            if check_ok_val and not allow_unpinned_verifiers:
                unpin_errs = _symmetric_unpinned_verifier_errors(
                    bundle,
                    eff_require_pqc=eff_require_pqc,
                    expected_verifier_pubkeys=expected_verifier_pubkeys,
                    expected_verifier_pqc_pubkeys=expected_verifier_pqc_pubkeys,
                )
                if unpin_errs:
                    check_ok_val = False
                    check_reason_val = "UNPINNED_VERIFIER"
            if not check_ok_val:
                errs = list(errs) + [f"CHECK-V1 FAIL: {check_reason_val or 'SCHEMA'}"]

        errs = list(dict.fromkeys(errs))
        ok = len(errs) == 0
        return VerifyResult(
            ok=ok,
            verdict="OK" if ok else "FAIL",
            bundle_path=str(b_path),
            content_path=c_path_str,
            errors=tuple(errs),
            notes=tuple(notes),
            warnings=tuple(warnings),
            epistemic_mass_status=em_status,
            epistemic_mass=em_view,
            bundle_digest=b_digest,
            signature_scheme=sig_scheme,
            signer_pubkey=signer_pub,
            check_v1_ok=check_ok_val,
            check_v1_reason=check_reason_val,
            pqc_pubkey=pqc_pub,
            pqc_alg=pqc_alg_val,
        )

    # ── D. Key Manager (Hard Domain Separation m/8374' vs m/86') ──────────────
    def generate_keypair(self) -> Tuple[KeyInfo, str]:
        """Generate a fresh CSPRNG untweaked BIP-340 signing keypair via `veritas_lite`."""
        doc = generate_signing_keypair()
        info = KeyInfo(
            pubkey_xonly=str(doc["pubkey_xonly"]).lower(),
            key_type=str(doc["key_type"]),
            derivation_path=None,
            source_path=None,
            domain_note=KEY_DOMAIN_NOTE,
        )
        return info, str(doc["privkey_hex"]).lower()

    def derive_keypair(
        self,
        seed_hex: str,
        *,
        account: int = 0,
        role: int = 0,
        index: int = 0,
    ) -> Tuple[KeyInfo, str]:
        """Derive a domain-separated untweaked BIP-340 key at `m/8374'/0'/<account>'/<role>/<index>`."""
        raw = str(seed_hex or "").strip()
        if raw.startswith("0x") or raw.startswith("0X"):
            raw = raw[2:]
        try:
            seed_bytes = bytes.fromhex(raw)
        except ValueError as exc:
            raise ValueError(f"Nieprawidłowy seed hex: {exc}") from exc

        doc = derive_veritas_signing_key(
            seed_bytes,
            account=account,
            role=role,
            index=index,
            include_secret=True,
        )
        info = KeyInfo(
            pubkey_xonly=str(doc["pubkey_xonly"]).lower(),
            key_type=str(doc["key_type"]),
            derivation_path=str(doc.get("path") or ""),
            source_path=None,
            domain_note=KEY_DOMAIN_NOTE,
        )
        return info, str(doc["privkey_hex"]).lower()

    def save_key_file(
        self,
        key_info: KeyInfo,
        privkey_hex: str,
        out_path: str,
        *,
        overwrite: bool = False,
    ) -> str:
        """Atomically persist a `bip340-untweaked-xonly` key file with `0o600` permissions on POSIX."""
        if key_info.key_type != KEY_TYPE_BIP340_UNTWEAKED:
            raise ValueError(
                f"Nieobsługiwany key_type={key_info.key_type!r}; dozwolony wyłącznie {KEY_TYPE_BIP340_UNTWEAKED!r}."
            )
        priv_bytes = _parse_privkey_hex(privkey_hex)
        derived_pub = xonly_pubkey_from_privkey(priv_bytes).hex()
        if derived_pub != key_info.pubkey_xonly.strip().lower():
            raise ValueError("Niespójność klucza: pubkey_xonly nie odpowiada privkey_hex.")

        payload: Dict[str, Any] = {
            "key_type": KEY_TYPE_BIP340_UNTWEAKED,
            "pubkey_xonly": derived_pub,
            "privkey_hex": priv_bytes.hex(),
        }
        if key_info.derivation_path:
            payload["path"] = key_info.derivation_path

        return _atomic_write_json(
            Path(out_path).expanduser(),
            payload,
            mode=0o600,
            overwrite=overwrite,
        )

    def load_key_file(self, path: str) -> Tuple[KeyInfo, str]:
        """Strictly load a key JSON, rejecting alias mismatches, bad key_type, or bad privkey."""
        key_path = Path(path).expanduser().resolve()
        doc = strict_json_load_file(key_path)
        if not isinstance(doc, dict):
            raise ValueError("Plik klucza musi być obiektem JSON.")

        raw_kt = doc.get("key_type")
        if raw_kt is not None and str(raw_kt).strip() != KEY_TYPE_BIP340_UNTWEAKED:
            raise ValueError(
                f"Odrzucono klucz o key_type={raw_kt!r} (wymagany {KEY_TYPE_BIP340_UNTWEAKED!r}; "
                "klucze m/86' Taproot nie mogą podpisywać bundli)."
            )

        resolved_pub, ident_errs = resolve_identity_pubkey(doc)
        if ident_errs:
            raise ValueError("; ".join(ident_errs))

        priv_hex = doc.get("privkey_hex")
        if not isinstance(priv_hex, str) or not priv_hex.strip():
            raise ValueError("Plik klucza nie zawiera pola privkey_hex.")
        priv_bytes = _parse_privkey_hex(priv_hex)
        derived_pub = xonly_pubkey_from_privkey(priv_bytes).hex()

        if resolved_pub is not None and resolved_pub != derived_pub:
            raise ValueError(
                f"Niespójność klucza: pubkey_xonly ({resolved_pub[:16]}...) != klucz wynikający z privkey_hex ({derived_pub[:16]}...)."
            )

        path_val = doc.get("path") if doc.get("path") is not None else doc.get("derivation_path")
        derivation_path = str(path_val).strip() if isinstance(path_val, str) and path_val.strip() else None
        for candidate_path in (doc.get("path"), doc.get("derivation_path")):
            if isinstance(candidate_path, str):
                cp = candidate_path.strip().lower()
                if cp.startswith("m/86'") or cp.startswith("86'") or "/86'/" in cp:
                    raise ValueError(
                        "Odrzucono ścieżkę m/86': klucze BIP-86 służą wyłącznie do Fidelity Bond UTXO, nie do podpisywania."
                    )

        info = KeyInfo(
            pubkey_xonly=derived_pub,
            key_type=KEY_TYPE_BIP340_UNTWEAKED,
            derivation_path=derivation_path,
            source_path=str(key_path),
            domain_note=KEY_DOMAIN_NOTE,
        )
        return info, priv_bytes.hex()

    def _verify_pqc_keypair_consistency(
        self,
        *,
        alg: str,
        pqc_pubkey: str,
        sk_bytes: bytes,
    ) -> str:
        """Validate `pqc_pubkey` encoding and prove consistency with `sk_bytes` fail-closed."""
        from veritas_lite import pqc_core

        if alg == _PQC_ALG_SLH_DSA:
            derived_pub = sk_bytes[32:].hex()
            norm_pub = _normalize_pqc_key_or_pin(pqc_pubkey)
            if norm_pub != derived_pub:
                raise ValueError(
                    "Niespójność klucza PQC: pqc_pubkey nie odpowiada pqc_privkey_hex."
                )
            return derived_pub

        validate_pk = getattr(pqc_core, "validate_pqc_pubkey", None)
        if not callable(validate_pk):
            raise ValueError(
                f"Algorytm {alg!r} wymaga veritas-lite>=1.3.0 (aktywna wersja: {self.engine_version})."
            )
        norm_pub = _normalize_pqc_key_or_pin(pqc_pubkey)
        pk_bytes, pk_err = validate_pk(norm_pub, alg=alg)
        if pk_err or pk_bytes is None or norm_pub is None:
            raise ValueError(f"Nieprawidłowy pqc_pubkey dla {alg}: {pk_err}")

        derive_fn = getattr(pqc_core, "derive_pqc_pubkey_from_privkey", None)
        derived_raw = derive_fn(sk_bytes, alg=alg) if callable(derive_fn) else None
        if derived_raw is not None:
            derived_pub = pqc_core.encode_pqc_pubkey(derived_raw, alg=alg)
            if derived_pub != norm_pub:
                raise ValueError(
                    f"Niespójność klucza PQC ({alg}): pqc_pubkey nie odpowiada pqc_privkey_hex."
                )
            return derived_pub

        backend = pqc_core.get_pqc_backend(alg=alg)
        if backend is not None:
            probe_sig = backend.sign(sk_bytes, _PQC_KEY_PAIR_PROBE)
            if not backend.verify(pk_bytes, _PQC_KEY_PAIR_PROBE, probe_sig):
                raise ValueError(
                    f"Niespójność klucza PQC ({alg}): pqc_pubkey nie weryfikuje podpisu z pqc_privkey_hex."
                )
        return norm_pub

    def save_pqc_key_file(
        self,
        pqc_key_info: PqcKeyInfo,
        pqc_privkey_hex: str,
        out_path: str,
        *,
        overwrite: bool = False,
    ) -> str:
        """Atomically persist a FIPS 205 (`SLH-DSA-SHA2-128s`) or FIPS 204 (`ML-DSA-87`) key file (`0o600`)."""
        from veritas_lite.pqc_core import validate_pqc_alg

        alg = str(pqc_key_info.algorithm or "").strip()
        alg_err = validate_pqc_alg(alg)
        if alg_err:
            raise ValueError(f"Nieobsługiwany algorytm PQC={alg!r}: {alg_err}")

        sk_bytes = _parse_pqc_privkey_hex(pqc_privkey_hex, alg=alg)
        canonical_pub = self._verify_pqc_keypair_consistency(
            alg=alg,
            pqc_pubkey=pqc_key_info.pqc_pubkey,
            sk_bytes=sk_bytes,
        )

        payload: Dict[str, Any] = {
            "key_type": alg.lower(),
            "pqc_alg": alg,
            "pqc_pubkey": canonical_pub,
            "pqc_privkey_hex": sk_bytes.hex(),
        }
        return _atomic_write_json(
            Path(out_path).expanduser(),
            payload,
            mode=0o600,
            overwrite=overwrite,
        )

    def load_pqc_key_file(self, path: str) -> Tuple[PqcKeyInfo, str]:
        """Strictly load a FIPS 205 (`SLH-DSA-SHA2-128s`) or FIPS 204 (`ML-DSA-87`) key JSON, rejecting mismatches."""
        from veritas_lite import pqc_core

        key_path = Path(path).expanduser().resolve()
        doc = strict_json_load_file(key_path)
        if not isinstance(doc, dict):
            raise ValueError("Plik klucza PQC musi być obiektem JSON.")

        raw_alg = doc.get("pqc_alg")
        alg_err = pqc_core.validate_pqc_alg(raw_alg)
        if alg_err:
            raise ValueError(f"Odrzucono plik klucza PQC: {alg_err}")
        alg = str(raw_alg)
        expected_kt = alg.lower()

        raw_kt = doc.get("key_type")
        if raw_kt is not None and str(raw_kt).strip().lower() != expected_kt:
            raise ValueError(
                f"Odrzucono klucz o key_type={raw_kt!r} (wymagany {expected_kt!r})."
            )

        priv_hex = doc.get("pqc_privkey_hex")
        if not isinstance(priv_hex, str) or not priv_hex.strip():
            raise ValueError("Plik klucza PQC nie zawiera pola pqc_privkey_hex.")
        sk_bytes = _parse_pqc_privkey_hex(priv_hex, alg=alg)

        file_pub = doc.get("pqc_pubkey")
        if alg == _PQC_ALG_SLH_DSA:
            derived_pub = sk_bytes[32:].hex()
            if file_pub is not None:
                _, pk_err = pqc_core.validate_pqc_pubkey_hex(file_pub)
                if pk_err:
                    raise ValueError(f"Nieprawidłowy pqc_pubkey w pliku: {pk_err}")
                if str(file_pub) != derived_pub:
                    raise ValueError(
                        f"Niespójność klucza PQC: pqc_pubkey ({str(file_pub)[:16]}...) != klucz wynikający z pqc_privkey_hex ({derived_pub[:16]}...)."
                    )
            canonical_pub = derived_pub
        else:
            if file_pub is None:
                derive_fn = getattr(pqc_core, "derive_pqc_pubkey_from_privkey", None)
                derived_raw = derive_fn(sk_bytes, alg=alg) if callable(derive_fn) else None
                if derived_raw is None:
                    raise ValueError(
                        f"Plik klucza {alg} nie zawiera pola pqc_pubkey (wymagane do weryfikacji spójności)."
                    )
                canonical_pub = pqc_core.encode_pqc_pubkey(derived_raw, alg=alg)
            else:
                canonical_pub = self._verify_pqc_keypair_consistency(
                    alg=alg,
                    pqc_pubkey=str(file_pub),
                    sk_bytes=sk_bytes,
                )

        info = PqcKeyInfo(
            pqc_pubkey=canonical_pub,
            algorithm=alg,
            backend_name=self.pqc_backend_name(alg=alg),
            source_path=str(key_path),
        )
        return info, sk_bytes.hex()

    # ── E1. Epoch Batching & Anchoring (Tier 1 OTS / Tier 2 VRT1 / Tier 3 RFC3161) ──
    def create_epoch_batch(
        self,
        *,
        chain_path: Optional[str] = None,
        bundle_paths: Sequence[str] = (),
        leaf_digests: Sequence[str] = (),
        epoch_label: str = "",
        require_signatures: bool = True,
        require_envelope_signature: bool = True,
        require_canonical_mass: bool = True,
        require_pqc: bool = False,
        out_path: Optional[str] = None,
        overwrite: bool = False,
        cancel_event: Optional[threading.Event] = None,
    ) -> BatchResult:
        """Build, verify, and optionally save an RFC 6962 `veritas_epoch_batch_v1` with `37 B` `VRT1` OP_RETURN."""
        _check_cancel(cancel_event)
        if out_path:
            _ensure_safe_output_path(Path(out_path).expanduser(), overwrite=overwrite)

        clean_chain = _norm_opt_path(chain_path)
        clean_bundles = [str(Path(os.fspath(p)).expanduser().resolve()) for p in bundle_paths if _norm_opt_path(p)]
        clean_digests = [str(d).strip() for d in leaf_digests if str(d).strip()]

        batch_doc = build_epoch_batch(
            chain_path=str(Path(clean_chain).expanduser().resolve()) if clean_chain else None,
            bundle_paths=clean_bundles,
            leaf_digests=clean_digests,
            epoch_label=epoch_label,
            require_signatures=bool(require_signatures),
            require_envelope_signature=bool(require_envelope_signature),
            require_canonical_mass=bool(require_canonical_mass),
            require_pqc=bool(require_pqc),
        )
        _check_cancel(cancel_event)

        ok, errs = verify_epoch_batch(batch_doc)
        if not ok:
            raise ValueError(f"Wewnętrzna weryfikacja batcha nie powiodła się: {'; '.join(errs)}")

        root_hex = str(batch_doc["merkle_root_sha256"])
        op_return_script = build_epoch_op_return_script(root_hex, dual_combiner=False)
        op_return_hex = op_return_script.hex()
        if op_return_hex != str(batch_doc.get("sovereign_op_return_hex") or "").lower():
            raise RuntimeError("Niespójność skryptu VRT1 OP_RETURN względem merkle_root_sha256.")

        saved_path: Optional[str] = None
        if out_path:
            saved_path = _atomic_write_json(
                Path(out_path).expanduser(),
                batch_doc,
                mode=0o644,
                overwrite=overwrite,
            )

        return BatchResult(
            batch_path=saved_path,
            leaf_count=int(batch_doc["leaf_count"]),
            merkle_spec=str(batch_doc.get("merkle_spec") or EPOCH_MERKLE_SPEC),
            merkle_root_sha256=root_hex,
            ots_target_digest_sha256=str(batch_doc["ots_target_digest_sha256"]),
            op_return_hex=op_return_hex,
            op_return_bytes=len(op_return_script),
            verified_ok=True,
            verify_errors=(),
        )

    def verify_epoch_batch_file(
        self,
        batch_path: str,
        *,
        expected_leaf_sha256: Optional[str] = None,
        cancel_event: Optional[threading.Event] = None,
    ) -> BatchResult:
        """Strictly load and fail-closed verify an epoch batch JSON and optional leaf inclusion."""
        _check_cancel(cancel_event)
        b_path = Path(batch_path).expanduser().resolve()
        exp_leaf = (
            expected_leaf_sha256.strip().lower()
            if isinstance(expected_leaf_sha256, str) and expected_leaf_sha256.strip()
            else None
        )
        try:
            batch_doc = strict_json_load_file(b_path)
        except (OSError, json.JSONDecodeError, ValueError) as exc:
            return BatchResult(
                batch_path=str(b_path),
                leaf_count=0,
                merkle_spec="",
                merkle_root_sha256="",
                ots_target_digest_sha256="",
                op_return_hex="",
                op_return_bytes=0,
                verified_ok=False,
                verify_errors=(f"Błąd ścisłego parsowania JSON: {exc}",),
                checked_leaf=exp_leaf,
                leaf_included=False if exp_leaf else None,
            )

        _check_cancel(cancel_event)
        ok, errs = verify_epoch_batch(batch_doc, expected_leaf_sha256=exp_leaf)
        is_dict = isinstance(batch_doc, dict)
        op_hex = str(batch_doc.get("sovereign_op_return_hex") or "") if is_dict else ""
        op_bytes = len(op_hex) // 2 if len(op_hex) % 2 == 0 else 0

        return BatchResult(
            batch_path=str(b_path),
            leaf_count=int(batch_doc.get("leaf_count") or 0) if is_dict and isinstance(batch_doc.get("leaf_count"), int) else 0,
            merkle_spec=str(batch_doc.get("merkle_spec") or "") if is_dict else "",
            merkle_root_sha256=str(batch_doc.get("merkle_root_sha256") or "") if is_dict else "",
            ots_target_digest_sha256=str(batch_doc.get("ots_target_digest_sha256") or "") if is_dict else "",
            op_return_hex=op_hex,
            op_return_bytes=op_bytes,
            verified_ok=ok,
            verify_errors=tuple(errs),
            checked_leaf=exp_leaf,
            leaf_included=(ok if exp_leaf is not None else None),
        )

    def generate_rfc3161_request(
        self,
        file_path: str,
        out_tsq_path: str,
        *,
        nonce: Optional[int] = None,
        overwrite: bool = False,
        cancel_event: Optional[threading.Event] = None,
    ) -> Rfc3161Result:
        """Generate a DER RFC 3161 `.tsq` request via `veritas_lite.timestamp_engine`."""
        _check_cancel(cancel_event)
        src = Path(file_path).expanduser().resolve()
        if not src.is_file():
            raise FileNotFoundError(f"Plik źródłowy nie istnieje: {src}")
        dst = Path(out_tsq_path).expanduser()
        _ensure_safe_output_path(dst, overwrite=overwrite)

        digest_hex = compute_file_sha256(str(src))
        _check_cancel(cancel_event)
        tsq_bytes = build_rfc3161_timestamp_req(bytes.fromhex(digest_hex), nonce=nonce)
        saved = _atomic_write_bytes(dst, tsq_bytes, mode=0o644, overwrite=overwrite)
        return Rfc3161Result(
            action="generate_tsq",
            ok=True,
            file_sha256=digest_hex,
            tsq_path=saved,
            note=f"Wygenerowano żądanie ASN.1 DER TimeStampReq ({len(tsq_bytes)} B).",
            disclaimer=RFC3161_DISCLAIMER,
        )

    def verify_rfc3161_token(
        self,
        tsr_path: str,
        file_path: str,
        *,
        cancel_event: Optional[threading.Event] = None,
    ) -> Rfc3161Result:
        """Verify byte-level SHA-256 MessageImprint of a `.tsr`/`.tsq` against `file_path`."""
        _check_cancel(cancel_event)
        token_p = Path(tsr_path).expanduser().resolve()
        file_p = Path(file_path).expanduser().resolve()
        if not token_p.is_file():
            raise FileNotFoundError(f"Plik RFC 3161 nie istnieje: {token_p}")
        if not file_p.is_file():
            raise FileNotFoundError(f"Plik źródłowy nie istnieje: {file_p}")

        digest_hex = compute_file_sha256(str(file_p))
        _check_cancel(cancel_event)
        tsr_bytes = token_p.read_bytes()
        ok, note = verify_rfc3161_digest(tsr_bytes, bytes.fromhex(digest_hex))
        return Rfc3161Result(
            action="verify_imprint",
            ok=bool(ok),
            file_sha256=digest_hex,
            tsq_path=str(token_p),
            note=note,
            disclaimer=RFC3161_DISCLAIMER,
        )

    # ── E2. Chain Auditor (Flight Recorder & Audit Trail) ─────────────────────
    def audit_flight_recorder(
        self,
        chain_path: str,
        *,
        require_signatures: bool = True,
        expected_pubkey: Optional[str] = None,
        cancel_event: Optional[threading.Event] = None,
    ) -> ChainAuditResult:
        """Fail-closed audit of a `veritas_flight_recorder_v1` JSONL file.

        In `veritas-lite>=1.1.3`, supplying `expected_pubkey` enforces valid BIP-340
        signatures fail-closed even when `require_signatures=False`.
        """
        _check_cancel(cancel_event)
        c_path = Path(chain_path).expanduser().resolve()
        exp_pk = (
            expected_pubkey.strip().lower()
            if isinstance(expected_pubkey, str) and expected_pubkey.strip()
            else None
        )
        ok, count, msg = verify_chain_jsonl(
            str(c_path),
            require_signatures=bool(require_signatures),
            expected_pubkey=exp_pk,
        )
        _check_cancel(cancel_event)
        rows: List[Dict[str, Any]] = []
        if ok:
            try:
                for step in load_chain_jsonl(str(c_path)):
                    rows.append(
                        {
                            "index": step.index,
                            "verifiability": step.verifiability,
                            "signed": bool(step.schnorr_signature),
                            "signer_pubkey": step.signer_pubkey or "",
                            "rolling_hash": step.rolling_hash,
                            "hypothesis": step.hypothesis,
                        }
                    )
            except Exception:
                rows = []
        return ChainAuditResult(
            chain_type="flight_recorder",
            path=str(c_path),
            ok=bool(ok),
            verdict="OK" if ok else "FAIL",
            count=int(count),
            message=str(msg),
            expected_pubkey=exp_pk,
            require_signatures=bool(require_signatures),
            strict=True,
            preview_rows=tuple(rows),
        )

    def audit_trail_chain(
        self,
        log_path: str,
        *,
        require_signatures: bool = True,
        expected_pubkey: Optional[str] = None,
        strict: bool = True,
        cancel_event: Optional[threading.Event] = None,
    ) -> ChainAuditResult:
        """Fail-closed audit of a `VeritasAuditTrail` JSONL file."""
        _check_cancel(cancel_event)
        l_path = Path(log_path).expanduser().resolve()
        exp_pk = (
            expected_pubkey.strip().lower()
            if isinstance(expected_pubkey, str) and expected_pubkey.strip()
            else None
        )
        res = VeritasAuditTrail.verify_audit_chain(
            str(l_path),
            require_signatures=bool(require_signatures),
            expected_pubkey=exp_pk,
            strict=bool(strict),
        )
        _check_cancel(cancel_event)
        rows: List[Dict[str, Any]] = []
        if res.is_valid and l_path.is_file():
            try:
                with open(l_path, "r", encoding="utf-8") as handle:
                    for raw_line in handle:
                        stripped = raw_line.strip()
                        if not stripped:
                            continue
                        rec = strict_json_loads(stripped)
                        if isinstance(rec, dict):
                            rows.append(
                                {
                                    "sequence": rec.get("sequence"),
                                    "event_type": rec.get("event_type", ""),
                                    "signed": bool(rec.get("schnorr_signature") or rec.get("signature")),
                                    "signer_pubkey": rec.get("signer_pubkey", ""),
                                    "entry_hash": rec.get("entry_hash", ""),
                                    "seal_id": rec.get("seal_id", ""),
                                }
                            )
            except Exception:
                rows = []
        return ChainAuditResult(
            chain_type="audit_trail",
            path=str(l_path),
            ok=bool(res.is_valid),
            verdict="OK" if res.is_valid else "FAIL",
            count=int(res.verified_count),
            message=str(res.message),
            expected_pubkey=exp_pk,
            require_signatures=bool(require_signatures),
            strict=bool(strict),
            preview_rows=tuple(rows),
        )

    def audit_stream_file(
        self,
        stream_path: str,
        *,
        require_eos: bool = True,
        require_pqc: bool = False,
        expected_pubkey: Optional[str] = None,
        expected_pqc_pubkey: Optional[str] = None,
        cancel_event: Optional[threading.Event] = None,
    ) -> ChainAuditResult:
        """Fail-closed audit of a `VERITAS-STREAM-V1` JSON document via `veritas_lite.stream`."""
        from veritas_lite.stream import STREAM_EPISTEMIC_NOTICE, verify_stream

        _check_cancel(cancel_event)
        s_path = Path(stream_path).expanduser().resolve()
        exp_pk = (
            expected_pubkey.strip().lower()
            if isinstance(expected_pubkey, str) and expected_pubkey.strip()
            else None
        )
        exp_pqc_pk = _normalize_pqc_key_or_pin(expected_pqc_pubkey)
        try:
            doc = strict_json_load_file(s_path)
        except (OSError, json.JSONDecodeError, ValueError) as exc:
            return ChainAuditResult(
                chain_type="veritas_stream_v1",
                path=str(s_path),
                ok=False,
                verdict="FAIL",
                count=0,
                message=f"Błąd ścisłego parsowania JSON: {exc}",
                expected_pubkey=exp_pk,
                require_signatures=True,
                strict=bool(require_eos),
                preview_rows=(),
            )

        _check_cancel(cancel_event)
        ok, errs = verify_stream(
            doc,
            require_eos=bool(require_eos),
            require_pqc=bool(require_pqc),
            expected_pubkey=exp_pk,
            expected_pqc_pubkey=exp_pqc_pk,
        )
        _check_cancel(cancel_event)

        rows: List[Dict[str, Any]] = []
        chunk_count = len(doc.get("chunks") or []) if isinstance(doc, Mapping) and isinstance(doc.get("chunks"), list) else 0
        checkpoints = doc.get("checkpoints") if isinstance(doc, Mapping) and isinstance(doc.get("checkpoints"), list) else []
        for idx, cp in enumerate(checkpoints):
            if not isinstance(cp, Mapping):
                continue
            scheme = str(cp.get("scheme") or "")
            sig_label = f"{scheme} + PQC" if cp.get("pqc_sig") else scheme
            rows.append(
                {
                    "index": cp.get("seq", idx),
                    "verifiability": "EOS" if cp.get("is_eos") else f"CHECKPOINT ({sig_label})",
                    "signed": bool(cp.get("schnorr_hex")),
                    "signer_pubkey": str(cp.get("pubkey") or ""),
                    "rolling_hash": str(cp.get("tree_root") or ""),
                }
            )

        msg = (
            f"OK: {chunk_count} fragmentów, {len(checkpoints)} punktów kontrolnych ({STREAM_EPISTEMIC_NOTICE})"
            if ok
            else "; ".join(errs)
        )
        return ChainAuditResult(
            chain_type="veritas_stream_v1",
            path=str(s_path),
            ok=bool(ok),
            verdict="OK" if ok else "FAIL",
            count=chunk_count,
            message=msg,
            expected_pubkey=exp_pk,
            require_signatures=True,
            strict=bool(require_eos),
            preview_rows=tuple(rows),
        )

    def verify_equivocation_proof_file(
        self,
        proof_path: str,
        *,
        require_pqc: bool = False,
        cancel_event: Optional[threading.Event] = None,
    ) -> ChainAuditResult:
        """Fail-closed verification of a `veritas_equivocation_proof_v1` JSON (anti-framing)."""
        from veritas_lite.stream import verify_equivocation_proof

        _check_cancel(cancel_event)
        p_path = Path(proof_path).expanduser().resolve()
        try:
            doc = strict_json_load_file(p_path)
        except (OSError, json.JSONDecodeError, ValueError) as exc:
            return ChainAuditResult(
                chain_type="veritas_equivocation_proof_v1",
                path=str(p_path),
                ok=False,
                verdict="FAIL",
                count=0,
                message=f"Błąd ścisłego parsowania JSON: {exc}",
                expected_pubkey=None,
                require_signatures=True,
                strict=True,
                preview_rows=(),
            )

        _check_cancel(cancel_event)
        ok, errs = verify_equivocation_proof(doc, require_pqc=bool(require_pqc))
        _check_cancel(cancel_event)

        rows: List[Dict[str, Any]] = []
        violation = ""
        proof_len = 0
        if isinstance(doc, Mapping):
            violation = str(doc.get("violation") or "")
            cp_raw = doc.get("consistency_proof")
            if isinstance(cp_raw, list):
                proof_len = len(cp_raw)
            for label in ("checkpoint_a", "checkpoint_b"):
                cp = doc.get(label)
                if isinstance(cp, Mapping):
                    rows.append(
                        {
                            "index": cp.get("seq", ""),
                            "verifiability": f"{label} ({violation or 'EQUIVOCATION'})",
                            "signed": bool(cp.get("schnorr_hex")),
                            "signer_pubkey": str(cp.get("pubkey") or ""),
                            "rolling_hash": str(cp.get("tree_root") or ""),
                        }
                    )

        msg = (
            f"DOWÓD EKWIWOKACJI POTWIERDZONY: violation={violation}, proof_nodes={proof_len}"
            if ok
            else "; ".join(errs)
        )
        return ChainAuditResult(
            chain_type="veritas_equivocation_proof_v1",
            path=str(p_path),
            ok=bool(ok),
            verdict="OK" if ok else "FAIL",
            count=len(rows),
            message=msg,
            expected_pubkey=None,
            require_signatures=True,
            strict=True,
            preview_rows=tuple(rows),
        )
