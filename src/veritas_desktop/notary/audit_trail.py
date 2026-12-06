# -*- coding: utf-8 -*-
"""Desktop adapter over Single-Source-of-Truth `veritas_lite.audit_trail`.

License: Apache-2.0 (see LICENSE and NOTICE).

Inherits sidecar `.lock` serialization, fail-closed JSONL chain parsing, hash
computation (`_compute_entry_hash` / `_compute_legacy_entry_hash`), and BIP-340
verification from `veritas_lite.audit_trail.VeritasAuditTrail`, while preserving
desktop `AuditIntegrityResult`, `DEFAULT_LOG_PATH`, `veritas/audit-trail/v1`
Taproot/Nostr signing, and `AuditTrail` alias.
"""
from __future__ import annotations

import hashlib
import hmac
import json
import logging
import os
import sys
import time
from typing import Any, Dict, List, Optional, Tuple

from _veritas_lite_bridge import ensure_veritas_lite

ensure_veritas_lite()

from veritas_lite.audit_trail import (  # noqa: E402, F401
    AUDIT_SIG_SCHEME_V1,
    GENESIS_PREV_HASH,
    AuditTrailError,
    VeritasAuditTrail as _LiteAuditTrail,
    _sidecar_file_lock,
)


class AuditIntegrityResult(tuple):
    """(is_valid, verified_count, message) plus `.entries` per-line list."""

    def __new__(
        cls,
        is_valid: bool,
        verified_count: int,
        message: str,
        entries: Optional[List[Dict[str, Any]]] = None,
    ):
        obj = super().__new__(cls, (bool(is_valid), int(verified_count), str(message)))
        obj.entries = list(entries or [])
        return obj

    @property
    def is_valid(self) -> bool:
        return self[0]

    @property
    def verified_count(self) -> int:
        return self[1]

    @property
    def message(self) -> str:
        return self[2]


class VeritasAuditTrail(_LiteAuditTrail):
    """Desktop on-chain audit trail extending `veritas_lite.audit_trail.VeritasAuditTrail`."""

    DEFAULT_LOG_PATH = os.path.expanduser("~/.TimechainWidget/audit_trail/veritas_onchain_audit.jsonl")

    def __init__(self, path: Optional[str] = None):
        super().__init__(path or self.DEFAULT_LOG_PATH)

    @classmethod
    def _compute_entry_hash(cls, entry_data: Dict[str, Any]) -> str:
        filtered = {k: v for k, v in entry_data.items() if k != "seal_fingerprint"}
        return _LiteAuditTrail._compute_entry_hash(filtered)

    @classmethod
    def _compute_legacy_entry_hash(cls, entry_data: Dict[str, Any]) -> str:
        filtered = {k: v for k, v in entry_data.items() if k != "seal_fingerprint"}
        return _LiteAuditTrail._compute_legacy_entry_hash(filtered)

    def _sign_entry(self, entry_hash: bytes, privkey) -> str:
        from signature_utils import sign_schnorr_digest

        if not isinstance(entry_hash, (bytes, bytearray)) or len(entry_hash) != 32:
            raise ValueError("entry_hash must be a raw 32-byte digest")
        return sign_schnorr_digest(privkey, bytes(entry_hash)).hex()

    def _verify_entry(self, entry: Dict[str, Any], pubkey, *, strict: bool = False) -> bool:
        from signature_utils import verify_schnorr, verify_schnorr_digest

        sig_hex = entry.get("signature", "") or entry.get("schnorr_signature", "")
        if not sig_hex or len(sig_hex) != 128:
            return False
        if entry.get("sig_scheme") == AUDIT_SIG_SCHEME_V1 or entry.get("scheme") == AUDIT_SIG_SCHEME_V1:
            pub_bytes = pubkey.xonly() if hasattr(pubkey, "xonly") else pubkey
            return _LiteAuditTrail._verify_entry(entry, pub_bytes, strict=strict)
        try:
            sig = bytes.fromhex(sig_hex)
            data = entry.get("data", "")
            if data:
                data_bytes = data.encode("utf-8") if isinstance(data, str) else data
                return bool(verify_schnorr(pubkey, data_bytes, sig))
            entry_hash = entry.get("entry_hash", "")
            if not entry_hash:
                return False
            digest = bytes.fromhex(entry_hash)
            if len(digest) != 32:
                return False
            return bool(verify_schnorr_digest(pubkey, digest, sig))
        except Exception:
            return False

    @classmethod
    def _last_from_bytes(
        cls,
        raw: bytes,
        *,
        strict: bool = False,
        require_signatures: bool = False,
    ) -> Tuple[int, str]:
        """Fail-closed JSONL chain & signature scan supporting desktop `prev_entry_hash` and L1 `prev_hash`."""
        last_seq = 0
        last_hash = GENESIS_PREV_HASH
        if not raw:
            return last_seq, last_hash
        try:
            text = raw.decode("utf-8")
        except UnicodeDecodeError as exc:
            raise AuditTrailError(f"Audit trail contains invalid UTF-8: {exc}") from exc

        expected_seq = 1
        for lineno, line in enumerate(text.splitlines(), start=1):
            stripped = line.strip()
            if not stripped:
                continue
            try:
                record = json.loads(stripped)
            except json.JSONDecodeError as exc:
                raise AuditTrailError(f"Line {lineno}: corrupt JSON ({exc})") from exc
            if not isinstance(record, dict):
                raise AuditTrailError(f"Line {lineno}: audit trail record must be a JSON object")
            seq = record.get("sequence")
            if type(seq) is not int or seq != expected_seq:
                raise AuditTrailError(f"Line {lineno}: expected sequence {expected_seq}, got {seq!r}")
            prev = record.get("prev_entry_hash") if "prev_entry_hash" in record else record.get("prev_hash")
            if prev != last_hash:
                raise AuditTrailError(f"Line {lineno}: prev_hash mismatch (broken chain)")
            eh = record.get("entry_hash")
            if not isinstance(eh, str) or len(eh) != 64:
                raise AuditTrailError(f"Line {lineno}: missing or invalid entry_hash")

            scheme_ok, record_scheme = cls._extract_scheme(record)
            if not scheme_ok:
                raise AuditTrailError(f"Line {lineno}: invalid or conflicting scheme/sig_scheme")

            pub_hex = str(record.get("signer_pubkey") or "").strip().lower()
            sig_hex = str(record.get("schnorr_signature") or record.get("signature") or "").strip().lower()
            has_sig = bool(sig_hex)
            has_pub = bool(pub_hex)

            legacy_hash = cls._compute_legacy_entry_hash(record)
            committed_hash = cls._compute_entry_hash(record) if (has_pub or record_scheme is not None) else legacy_hash
            hash_matched = False
            if has_pub or record_scheme is not None:
                if hmac.compare_digest(committed_hash, eh):
                    hash_matched = True
                elif not strict and record_scheme is None and hmac.compare_digest(legacy_hash, eh):
                    hash_matched = True
            elif hmac.compare_digest(legacy_hash, eh):
                hash_matched = True
            if not hash_matched:
                raise AuditTrailError(f"Line {lineno}: HASH_MISMATCH (entry_hash mismatch)")

            if (record_scheme is not None or has_pub) and not has_sig:
                raise AuditTrailError(f"Line {lineno}: signed metadata present without BIP-340 signature")
            if has_sig and not has_pub:
                raise AuditTrailError(f"Line {lineno}: BIP-340 signature present without signer_pubkey")
            if require_signatures and not has_sig:
                raise AuditTrailError(f"Line {lineno}: missing required BIP-340 signature")

            if has_sig:
                if record_scheme == AUDIT_SIG_SCHEME_V1:
                    try:
                        pub_bytes = bytes.fromhex(pub_hex)
                    except ValueError as exc:
                        raise AuditTrailError(f"Line {lineno}: invalid signer_pubkey hex") from exc
                    if len(pub_bytes) != 32 or not _LiteAuditTrail._verify_entry(record, pub_bytes, strict=True):
                        raise AuditTrailError(f"Line {lineno}: invalid BIP-340 Schnorr signature")
                elif record_scheme == "veritas/audit-trail/v1":
                    from identity_engine import verify_schnorr_signature

                    checked = verify_schnorr_signature(
                        pub_hex, bytes.fromhex(eh), sig_hex,
                        scheme=record_scheme, context="audit-trail",
                    )
                    if not checked[0]:
                        raise AuditTrailError(f"Line {lineno}: invalid BIP-340 Schnorr signature ({checked[1]})")
                elif record_scheme:
                    raise AuditTrailError(f"Line {lineno}: unsupported signature scheme {record_scheme!r}")
                else:
                    if strict:
                        raise AuditTrailError(f"Line {lineno}: legacy untagged signature rejected in strict mode")
                    from identity_engine import verify_schnorr_signature

                    checked = verify_schnorr_signature(pub_hex, bytes.fromhex(eh), sig_hex)
                    if not checked[0]:
                        raise AuditTrailError(f"Line {lineno}: invalid legacy BIP-340 Schnorr signature ({checked[1]})")

            last_seq = seq
            last_hash = eh
            expected_seq += 1
        return last_seq, last_hash

    @classmethod
    def get_last_entry_info(cls, log_path: Optional[str] = None) -> Tuple[int, str]:
        path = log_path or cls.DEFAULT_LOG_PATH
        if not os.path.exists(path) or os.path.getsize(path) == 0:
            return 0, GENESIS_PREV_HASH
        try:
            with open(path, "rb") as f:
                return cls._last_from_bytes(f.read(), strict=False)
        except Exception as e:
            logging.error(f"[Audit Trail] Błąd odczytu ostatniego wpisu: {e}")
            return 0, GENESIS_PREV_HASH

    @classmethod
    def _build_onchain_entry(
        cls,
        txid: str,
        seal_id: str,
        payload_hex: str,
        broadcast_method: str,
        event_type: str,
        identity_signer,
        last_seq: int,
        prev_hash: str,
    ) -> Dict[str, Any]:
        payload_text = ""
        if payload_hex:
            try:
                payload_text = bytes.fromhex(payload_hex).decode("utf-8", errors="replace")
            except Exception:
                payload_text = payload_hex

        base_entry_data = {
            "sequence": last_seq + 1,
            "timestamp_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "event_type": event_type,
            "txid": txid.strip().lower(),
            "seal_id": str(seal_id),
            "payload_hex": str(payload_hex),
            "payload_text": payload_text,
            "broadcast_method": broadcast_method,
            "prev_entry_hash": prev_hash,
        }

        try:
            from veritas_engine import seal_id_fingerprint_hex
            seal_fp = seal_id_fingerprint_hex(str(seal_id))
        except Exception:
            seal_fp = ""

        entry_data = dict(base_entry_data)
        if identity_signer:
            try:
                if hasattr(identity_signer, "taproot") and hasattr(identity_signer.taproot, "privkey"):
                    from identity_engine import sign_veritas_v1

                    cand_pub = identity_signer.taproot.xonly_pubkey_bytes.hex()
                    cand_scheme = "veritas/audit-trail/v1"
                    committed = dict(base_entry_data)
                    committed["signer_pubkey"] = cand_pub
                    committed["scheme"] = cand_scheme
                    cand_hash = cls._compute_entry_hash(committed)
                    sig = sign_veritas_v1(identity_signer.taproot, bytes.fromhex(cand_hash), "audit-trail")
                    entry_data["entry_hash"] = cand_hash
                    entry_data["seal_fingerprint"] = seal_fp
                    entry_data["signer_pubkey"] = cand_pub
                    entry_data["schnorr_signature"] = sig
                    entry_data["scheme"] = cand_scheme
                    return entry_data
                if hasattr(identity_signer, "nostr") and hasattr(identity_signer.nostr, "sign_event_hash"):
                    cand_pub = identity_signer.nostr.xonly_pubkey_bytes.hex()
                    committed = dict(base_entry_data)
                    committed["signer_pubkey"] = cand_pub
                    cand_hash = cls._compute_entry_hash(committed)
                    sig = identity_signer.nostr.sign_event_hash(bytes.fromhex(cand_hash))
                    entry_data["entry_hash"] = cand_hash
                    entry_data["seal_fingerprint"] = seal_fp
                    entry_data["signer_pubkey"] = cand_pub
                    entry_data["schnorr_signature"] = sig
                    return entry_data
                built = super()._build_onchain_entry(
                    txid, seal_id, payload_hex, broadcast_method, event_type,
                    identity_signer, last_seq, prev_hash,
                )
                built["seal_fingerprint"] = seal_fp
                return built
            except Exception as sig_err:
                logging.warning(f"[Audit Trail] Nie udało się złożyć podpisu na wpisie audytowym: {sig_err}")

        entry_data["entry_hash"] = cls._compute_legacy_entry_hash(base_entry_data)
        entry_data["seal_fingerprint"] = seal_fp
        return entry_data

    @classmethod
    def append_onchain_record(
        cls,
        txid: str,
        seal_id: str,
        payload_hex: str = "",
        broadcast_method: str = "bitcoin_core_rpc",
        event_type: str = "OP_RETURN_TIMESTAMP",
        identity_signer=None,
        log_path: Optional[str] = None,
        *,
        require_signatures: Optional[bool] = None,
    ) -> Dict[str, Any]:
        path = cls.ensure_dir(log_path)
        eff_require_sigs = bool(identity_signer) if require_signatures is None else bool(require_signatures)
        with _sidecar_file_lock(path):
            with open(path, "a+b") as f:
                f.seek(0)
                last_seq, prev_hash = cls._last_from_bytes(
                    f.read(),
                    strict=False,
                    require_signatures=eff_require_sigs,
                )
                entry_data = cls._build_onchain_entry(
                    txid, seal_id, payload_hex, broadcast_method, event_type,
                    identity_signer, last_seq, prev_hash,
                )
                line_to_write = (json.dumps(entry_data, ensure_ascii=False) + "\n").encode("utf-8")
                f.seek(0, os.SEEK_END)
                f.write(line_to_write)
                f.flush()
                os.fsync(f.fileno())

        if sys.platform != "win32":
            try:
                os.chmod(path, 0o600)
            except OSError:
                pass
        return entry_data

    @classmethod
    def verify_audit_trail_integrity(
        cls,
        log_path: Optional[str] = None,
        require_signatures: bool = False,
    ) -> AuditIntegrityResult:
        """Fail-closed desktop audit trail verification returning `AuditIntegrityResult`."""
        path = log_path or cls.DEFAULT_LOG_PATH
        if not os.path.exists(path) or os.path.getsize(path) == 0:
            return AuditIntegrityResult(True, 0, "Dziennik audytowy jest pusty (brak wpisów on-chain).", [])

        expected_prev_hash = GENESIS_PREV_HASH
        verified_count = 0
        entries: List[Dict[str, Any]] = []

        def _fail(line_num: int, seq: Any, status: str, detail: str, msg: str) -> AuditIntegrityResult:
            entries.append({
                "line": line_num,
                "sequence": seq,
                "hash_ok": status != "HASH_MISMATCH",
                "signature_status": status,
                "detail": detail,
            })
            return AuditIntegrityResult(False, verified_count, msg, entries)

        try:
            with open(path, "r", encoding="utf-8") as f:
                for line_num, raw_line in enumerate(f, 1):
                    line = raw_line.strip()
                    if not line:
                        continue
                    try:
                        record = json.loads(line)
                    except json.JSONDecodeError as je:
                        return _fail(line_num, None, "INVALID", str(je), f"❌ USZKODZONY JSON w linii {line_num}: {je}")

                    seq = record.get("sequence")
                    stored_prev_hash = record.get("prev_entry_hash")
                    stored_entry_hash = record.get("entry_hash")
                    if stored_prev_hash != expected_prev_hash:
                        return _fail(
                            line_num, seq, "HASH_MISMATCH", "prev_entry_hash",
                            f"❌ ZERWANY ŁAŃCUCH w linii {line_num} (Wpis #{seq})!\n"
                            f"Oczekiwano prev_hash: {expected_prev_hash}\nZnaleziono: {stored_prev_hash}",
                        )

                    pub_hex = record.get("signer_pubkey")
                    sig_hex = record.get("schnorr_signature")
                    scheme_ok, record_scheme = cls._extract_scheme(record)
                    if not scheme_ok:
                        return _fail(line_num, seq, "INVALID", str(record_scheme), f"❌ NIEPRAWIDŁOWY SCHEME PODPISU w linii {line_num}: {record_scheme}")
                    legacy_hash = cls._compute_legacy_entry_hash(record)
                    committed_hash = cls._compute_entry_hash(record) if pub_hex else legacy_hash

                    hash_matched = False
                    if pub_hex:
                        if hmac.compare_digest(committed_hash, str(stored_entry_hash)):
                            hash_matched = True
                        elif hmac.compare_digest(legacy_hash, str(stored_entry_hash)):
                            hash_matched = True
                    elif hmac.compare_digest(legacy_hash, str(stored_entry_hash)):
                        hash_matched = True

                    if not hash_matched:
                        return _fail(
                            line_num, seq, "HASH_MISMATCH", committed_hash,
                            f"❌ ZMODYFIKOWANA ZAWARTOŚĆ REKORDU w linii {line_num} (Wpis #{seq})!",
                        )

                    signature_status = "UNSIGNED"
                    detail = ""
                    if sig_hex and pub_hex:
                        try:
                            if record_scheme == AUDIT_SIG_SCHEME_V1:
                                ok = _LiteAuditTrail._verify_entry(record, bytes.fromhex(pub_hex), strict=True)
                                if not ok:
                                    return _fail(line_num, seq, "INVALID", "bad BIP-340", f"❌ NIEPRAWIDŁOWY PODPIS SCHNORRA w linii {line_num} (Wpis #{seq})!")
                                signature_status = "VERIFIED"
                                detail = AUDIT_SIG_SCHEME_V1
                            else:
                                from identity_engine import verify_schnorr_signature

                                if record_scheme == "veritas/audit-trail/v1":
                                    checked = verify_schnorr_signature(
                                        pub_hex, bytes.fromhex(stored_entry_hash), sig_hex,
                                        scheme=record_scheme, context="audit-trail",
                                    )
                                elif record_scheme:
                                    return _fail(line_num, seq, "INVALID", record_scheme, f"❌ NIEZNANY SCHEME PODPISU w linii {line_num}: {record_scheme}")
                                else:
                                    checked = verify_schnorr_signature(
                                        pub_hex, bytes.fromhex(stored_entry_hash), sig_hex
                                    )
                                valid, verify_detail = checked
                                if not valid:
                                    return _fail(line_num, seq, "INVALID", str(verify_detail), f"❌ NIEPRAWIDŁOWY PODPIS SCHNORRA w linii {line_num} (Wpis #{seq})!")
                                if getattr(checked, "legacy_scheme", ""):
                                    signature_status = "VERIFIED_LEGACY"
                                    detail = f"{verify_detail} [legacy:{checked.legacy_scheme}]"
                                else:
                                    signature_status = "VERIFIED"
                                    detail = str(verify_detail)
                        except Exception as v_err:
                            return _fail(
                                line_num, seq, "UNVERIFIABLE",
                                f"{type(v_err).__name__}: {v_err}",
                                f"❌ PODPIS NIEWERYFIKOWALNY w linii {line_num} (Wpis #{seq}): {v_err}",
                            )
                    elif sig_hex or pub_hex:
                        detail = "podpis bez klucza" if sig_hex else "klucz bez podpisu"
                        return _fail(line_num, seq, "INVALID", detail, f"❌ NIEKOMPLETNY PODPIS SCHNORRA w linii {line_num}: {detail}.")
                    elif require_signatures:
                        return _fail(line_num, seq, "UNSIGNED", "require_signatures=True", f"❌ BRAK WYMAGANEGO PODPISU SCHNORRA w linii {line_num} (require_signatures=True).")

                    entries.append({
                        "line": line_num,
                        "sequence": seq,
                        "hash_ok": True,
                        "signature_status": signature_status,
                        "detail": detail,
                    })
                    expected_prev_hash = stored_entry_hash
                    verified_count += 1

            return AuditIntegrityResult(
                True, verified_count,
                f"✅ ŁAŃCUCH AUDYTOWY NIENARUSZONY. Pomyślnie zweryfikowano {verified_count} wpisów on-chain.",
                entries,
            )
        except Exception as e:
            return AuditIntegrityResult(False, verified_count, f"❌ BŁĄD KRYTYCZNY WERYFIKACJI DZIENNIKA: {e}", entries)


AuditTrail = VeritasAuditTrail
