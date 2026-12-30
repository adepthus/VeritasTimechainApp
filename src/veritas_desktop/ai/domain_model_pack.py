# -*- coding: utf-8 -*-
"""`veritas_domain_model_pack_v1` — Accountable Domain Model Packager & Fail-Closed Pre-Launch Gate.

License: Apache-2.0 (see LICENSE and NOTICE).

Packages any local domain AI model directory (GGUF, safetensors, LoRA adapters,
Ollama Modelfile, ONNX, tokenizers, system prompts, RAG data) into an offline-verifiable
accountability capsule without duplicating large weight files:
  1. `*.manifest.json`   — Deterministic `veritas_manifest_v1` (streaming SHA-256 of every file).
  2. `*.bundle.json`     — Signed `veritas_ai_bundle_v1` (BIP-340 v1 or Hybrid PQC v2
                           `SLH-DSA-SHA2-128s` / `ML-DSA-87`, canonical two-component `M_E`).
  3. `*.capability.json` — Signed `veritas_capability_v1` executable launch mandate pinning
                           `sha256_eq` on `model_manifest_root` (+ optional reviewer quorum,
                           block-height expiry, budget/quarantine guards, BIP-340 Adaptor,
                           and BIP-341 Taproot MAST Fidelity Bond commitment).
  4. `*.domain_pack.json`— Canonical pack index binding all three artifacts fail-closed.
  5. Optional `*.receipt.md` — One-page human-readable Accountability Receipt.

Pre-Launch Gate (`DomainModelGate.verify_and_arm`):
  Re-hashes the live model directory, verifies the signed bundle and capability against
  cross-artifact bindings and issuer pins, evaluates the deterministic non-Turing AST predicate,
  optionally unlocks a BIP-340 adaptor witness, logs a signed `AnteriorIterationLoop` Flight
  Recorder entry, and ONLY THEN arms / launches the model.

Epistemic boundary:
  Confers non-repudiable provenance & policy accountability — NEVER guarantees freedom from
  hallucinations, training bias, legal/clinical certification, or post-load RAM/GPU TOCTOU
  immunity (`dM_verifiability / dM_irreversibility = 0`; outputs start `UNVERIFIED`).
"""
from __future__ import annotations

import datetime
import hashlib
import hmac
import inspect
import json
import os
import secrets
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Dict, List, Mapping, Optional, Sequence, Tuple

from _veritas_lite_bridge import ensure_veritas_lite

ensure_veritas_lite()

from veritas_lite._json_strict import strict_json_load_file  # noqa: E402
from veritas_lite.veritas_ai_bundle import (  # noqa: E402
    build_ai_bundle,
    compute_bundle_digest,
    write_ai_bundle,
)
from veritas_lite.veritas_ai_receipt import build_receipt_markdown, write_receipt  # noqa: E402
from veritas_lite.veritas_ai_verify import verify_bundle_dict, verify_bundle_key_pins  # noqa: E402
from veritas_lite.veritas_iteration_loop import append_step_jsonl  # noqa: E402
from veritas_lite.veritas_manifest import (  # noqa: E402
    build_manifest,
    compare_manifests,
    load_manifest,
    write_manifest,
)

from veritas_desktop.signing.adaptor_schnorr import AdaptorPreSignature  # noqa: E402
from veritas_desktop.signing.executable_capability import (  # noqa: E402
    CapabilityEnforcer,
    CapabilityExecutionResult,
    build_executable_capability,
    compute_capability_digest,
)
from veritas_desktop.signing.taproot_mast import (  # noqa: E402
    TaprootMastCommitment,
    build_taproot_mast,
    compile_policy_tapleaf,
)

DOMAIN_PACK_SCHEMA_V1 = "veritas_domain_model_pack_v1"

DOMAIN_MODEL_ACCOUNTABILITY_NOTICE = (
    "ACCOUNTABILITY_NOT_INFALLIBILITY: veritas_domain_model_pack_v1 cryptographically binds "
    "publisher identity, exact model weights/LoRA/prompt hashes, domain execution mandate "
    "(veritas_capability_v1), and pre-launch Flight Recorder audit logs. It confers non-repudiable "
    "accountability — NEVER guarantees freedom from hallucinations, training bias, clinical/legal "
    "certification, or post-load RAM/GPU TOCTOU immunity (dM_verifiability / dM_irreversibility = 0; "
    "model outputs start UNVERIFIED)."
)

DOMAIN_TEMPLATES: Dict[str, Dict[str, Any]] = {
    "local_gguf_lora": {
        "label": "Local GGUF / safetensors / LoRA (Ollama / llama.cpp)",
        "default_action": "model:launch_local_inference",
        "default_intent": "Launch verified local domain model weights and system prompt under publisher accountability",
        "default_max_uses": 100,
    },
    "finance_treasury": {
        "label": "Finance / Treasury / Audit Agent (limit + kworum M-of-N)",
        "default_action": "model:execute_treasury_policy",
        "default_intent": "Authorize domain treasury model strictly within satoshi cap and independent reviewer quorum",
        "default_max_uses": 1,
        "default_max_amount_sats": 50000,
        "default_min_reviewers": 2,
    },
    "robotics_control": {
        "label": "Robotics / Edge Control (manifest pin + anti-quarantine)",
        "default_action": "model:arm_edge_controller",
        "default_intent": "Arm edge robotics model only with intact weights and non-quarantined peer state (Layer 0 PLC independent)",
        "default_max_uses": 10,
        "default_peer_id": "robot-01",
    },
    "lab_bci_science": {
        "label": "Science / Lab / Sensor / BCI Analytics (input-hash bound)",
        "default_action": "model:analyze_verified_telemetry",
        "default_intent": "Run domain analytics model over verified sensor/BCI telemetry with explicit UNVERIFIED output framing",
        "default_max_uses": 50,
    },
}

_WEIGHT_EXTS = frozenset({".gguf", ".safetensors", ".bin", ".pt", ".pth", ".onnx", ".ckpt"})
_PROMPT_NAMES = frozenset({"system_prompt.txt", "system_prompt.md", "modelfile", "prompt.txt"})
_CONFIG_NAMES = frozenset({"config.json", "tokenizer.json", "tokenizer_config.json", "adapter_config.json"})


@dataclass(frozen=True)
class DomainModelPackResult:
    """Artifacts produced by packaging a domain AI model directory."""

    pack_path: str
    manifest_path: str
    bundle_path: str
    capability_path: str
    receipt_path: Optional[str]
    domain: str
    model_name: str
    model_version: str
    accountable_party: str
    model_manifest_root: str
    bundle_digest: str
    capability_digest: str
    capability_id: str
    issuer_pubkey: str
    issuer_pqc_pubkey: Optional[str]
    issuer_pqc_alg: Optional[str]
    taproot_output_pubkey_hex: Optional[str]
    file_count: int
    total_bytes: int
    inventory: Dict[str, List[str]]
    accountability_notice: str = DOMAIN_MODEL_ACCOUNTABILITY_NOTICE


@dataclass(frozen=True)
class DomainModelGateResult:
    """Fail-closed verdict of `DomainModelGate.verify_and_arm()`."""

    armed: bool
    pack_path: str
    model_dir: str
    domain: str
    model_name: str
    model_version: str
    model_manifest_root: str
    bundle_digest: str
    capability_digest: str
    errors: Tuple[str, ...]
    predicate_trace: Tuple[str, ...]
    capability_result: Optional[CapabilityExecutionResult] = None
    launch_output: Any = None
    flight_recorder_logged: bool = False
    completed_adaptor_sig_hex: Optional[str] = None
    taproot_output_pubkey_hex: Optional[str] = None
    accountability_notice: str = DOMAIN_MODEL_ACCOUNTABILITY_NOTICE


def _atomic_write_json(path: Path, doc: Mapping[str, Any], *, overwrite: bool = False) -> str:
    out_abs = path.expanduser().resolve()
    if out_abs.exists():
        if out_abs.is_dir():
            raise IsADirectoryError(f"Destination is a directory: {out_abs}")
        if not overwrite:
            raise FileExistsError(f"File already exists (overwrite=True required): {out_abs}")
    out_abs.parent.mkdir(parents=True, exist_ok=True)
    raw = (json.dumps(doc, ensure_ascii=False, indent=2, allow_nan=False) + "\n").encode("utf-8")
    tmp = out_abs.parent / f".{out_abs.name}.{secrets.token_hex(8)}.tmp"
    fd = os.open(str(tmp), os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o644)
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(raw)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(str(tmp), str(out_abs))
    except Exception:
        try:
            if tmp.exists():
                tmp.unlink()
        except OSError:
            pass
        raise
    return str(out_abs)


def _file_sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def inspect_model_directory(model_dir: str) -> Dict[str, Any]:
    """Deterministically inventory a local model directory using `veritas_manifest_v1`."""
    m_dir = Path(model_dir).expanduser().resolve()
    if not m_dir.is_dir():
        raise FileNotFoundError(f"Model directory does not exist: {m_dir}")
    manifest = build_manifest(str(m_dir))
    inventory: Dict[str, List[str]] = {
        "weights": [],
        "lora_adapters": [],
        "prompts": [],
        "configs": [],
        "other": [],
    }
    total_bytes = 0
    prompt_hashes: Dict[str, str] = {}

    for entry in manifest.get("files") or []:
        rel = str(entry.get("path") or "")
        size = int(entry.get("size") or 0)
        sha = str(entry.get("sha256") or "")
        total_bytes += size
        low = rel.lower()
        base = Path(rel).name.lower()
        ext = Path(rel).suffix.lower()

        if "lora" in low or "adapter_model" in base:
            inventory["lora_adapters"].append(rel)
        elif ext in _WEIGHT_EXTS:
            inventory["weights"].append(rel)
        elif base in _PROMPT_NAMES:
            inventory["prompts"].append(rel)
            prompt_hashes[rel] = sha
        elif base in _CONFIG_NAMES:
            inventory["configs"].append(rel)
        else:
            inventory["other"].append(rel)

    return {
        "manifest": manifest,
        "file_count": int(manifest.get("file_count") or 0),
        "total_bytes": total_bytes,
        "root_sha256": str(manifest["root_sha256"]),
        "inventory": inventory,
        "prompt_hashes": prompt_hashes,
    }


def build_domain_predicate(
    *,
    domain: str,
    model_manifest_root: str,
    system_prompt_sha256: Optional[str] = None,
    min_height: Optional[int] = None,
    max_height: Optional[int] = None,
    max_amount_sats: Optional[int] = None,
    reviewer_pubkeys: Optional[Sequence[str]] = None,
    min_reviewers: Optional[int] = None,
    peer_id: Optional[str] = None,
    adaptor_point_hex: Optional[str] = None,
    extra_clauses: Optional[Sequence[Mapping[str, Any]]] = None,
) -> Dict[str, Any]:
    """Build a deterministic non-Turing predicate AST hard-pinning `model_manifest_root` and domain rules."""
    if domain not in DOMAIN_TEMPLATES:
        raise ValueError(f"Unknown domain={domain!r}; supported: {sorted(DOMAIN_TEMPLATES.keys())}")

    clauses: List[Dict[str, Any]] = [
        {"op": "sha256_eq", "field": "model_manifest_root", "value": model_manifest_root.strip().lower()}
    ]
    if system_prompt_sha256:
        clauses.append(
            {"op": "sha256_eq", "field": "system_prompt_sha256", "value": system_prompt_sha256.strip().lower()}
        )
    if min_height is not None and max_height is not None:
        clauses.append(
            {"op": "height_between", "min_height": int(min_height), "max_height": int(max_height)}
        )
    if max_amount_sats is not None:
        clauses.append({"op": "lte", "field": "amount_sats", "value": int(max_amount_sats)})
    if reviewer_pubkeys:
        norm_rev = [str(pk).strip().lower() for pk in reviewer_pubkeys if str(pk).strip()]
        if norm_rev:
            ms = int(min_reviewers) if min_reviewers is not None else min(2, len(norm_rev))
            clauses.append({"op": "quorum_signed", "min_signers": ms, "allowed_pubkeys": norm_rev})
    if peer_id and str(peer_id).strip():
        clauses.append({"op": "not_quarantined", "peer_id": str(peer_id).strip()})
    if adaptor_point_hex and str(adaptor_point_hex).strip():
        clauses.append({"op": "adaptor_secret_matches", "adaptor_point_hex": str(adaptor_point_hex).strip().lower()})
    if extra_clauses:
        for c in extra_clauses:
            clauses.append(dict(c))

    if len(clauses) == 1:
        return clauses[0]
    return {"op": "and", "args": clauses}


def package_domain_model(
    model_dir: str,
    output_dir: str,
    *,
    domain: str = "local_gguf_lora",
    model_name: str,
    model_version: str = "1.0.0",
    accountable_party: str,
    issuer_privkey: bytes,
    action: Optional[str] = None,
    intent: Optional[str] = None,
    hypothesis: Optional[str] = None,
    falsifier: Optional[str] = None,
    expires_at_height: Optional[int] = None,
    min_height: Optional[int] = None,
    max_uses: Optional[int] = None,
    max_amount_sats: Optional[int] = None,
    reviewer_pubkeys: Optional[Sequence[str]] = None,
    min_reviewers: Optional[int] = None,
    peer_id: Optional[str] = None,
    issuer_pqc_privkey: Optional[bytes] = None,
    issuer_pqc_pubkey: Optional[str] = None,
    issuer_pqc_alg: Optional[str] = None,
    adaptor_presig: Optional[AdaptorPreSignature] = None,
    adaptor_required: bool = True,
    attach_taproot_mast: bool = False,
    mast_csv_delay_blocks: int = 144,
    export_receipt: bool = True,
    overwrite: bool = False,
) -> DomainModelPackResult:
    """Freeze a domain AI model directory and issue its signed Accountability Pack."""
    if domain not in DOMAIN_TEMPLATES:
        raise ValueError(f"Unknown domain={domain!r}; supported: {sorted(DOMAIN_TEMPLATES.keys())}")
    clean_name = str(model_name or "").strip()
    clean_ver = str(model_version or "").strip()
    clean_party = str(accountable_party or "").strip()
    if not clean_name or not clean_ver or not clean_party:
        raise ValueError("model_name, model_version, and accountable_party must be non-empty.")

    tmpl = DOMAIN_TEMPLATES[domain]
    eff_action = str(action or tmpl["default_action"]).strip()
    eff_intent = str(intent or tmpl["default_intent"]).strip()
    eff_uses = int(max_uses) if max_uses is not None else int(tmpl["default_max_uses"])
    eff_max_sats = max_amount_sats
    if eff_max_sats is None and "default_max_amount_sats" in tmpl:
        eff_max_sats = int(tmpl["default_max_amount_sats"])
    eff_peer = peer_id
    if eff_peer is None and "default_peer_id" in tmpl:
        eff_peer = str(tmpl["default_peer_id"])

    inv_info = inspect_model_directory(model_dir)
    manifest = inv_info["manifest"]
    manifest_root = inv_info["root_sha256"]

    # Pick deterministic primary system prompt hash if one exists
    prompt_hashes: Dict[str, str] = inv_info["prompt_hashes"]
    primary_prompt_rel = sorted(prompt_hashes.keys())[0] if prompt_hashes else None
    primary_prompt_sha = prompt_hashes[primary_prompt_rel] if primary_prompt_rel else None

    safe_slug = "".join(ch if ch.isalnum() or ch in ("-", "_", ".") else "_" for ch in f"{clean_name}-{clean_ver}")
    out_root = Path(output_dir).expanduser().resolve()
    out_root.mkdir(parents=True, exist_ok=True)

    manifest_path = out_root / f"{safe_slug}.manifest.json"
    bundle_path = out_root / f"{safe_slug}.bundle.json"
    capability_path = out_root / f"{safe_slug}.capability.json"
    pack_path = out_root / f"{safe_slug}.domain_pack.json"
    receipt_path = (out_root / f"{safe_slug}.receipt.md") if export_receipt else None

    for dst in (manifest_path, bundle_path, capability_path, pack_path, receipt_path):
        if dst is not None and dst.exists() and not overwrite:
            raise FileExistsError(f"Destination already exists (overwrite=True required): {dst}")

    write_manifest(manifest, str(manifest_path))

    # Build signed veritas_ai_bundle_v1 over the frozen manifest file
    ai_claim = (
        f"Domain Model Pack [{domain}] {clean_name} v{clean_ver} | "
        f"accountable_party={clean_party} | root_sha256={manifest_root} | "
        f"{DOMAIN_MODEL_ACCOUNTABILITY_NOTICE}"
    )
    b_kwargs: Dict[str, Any] = {
        "content_path": str(manifest_path),
        "ai_claim": ai_claim,
        "sign_privkey": bytes(issuer_privkey),
        "sign_pqc_privkey": bytes(issuer_pqc_privkey) if issuer_pqc_privkey is not None else None,
        "pqc_pubkey": issuer_pqc_pubkey,
    }
    if issuer_pqc_alg is not None and "pqc_alg" in inspect.signature(build_ai_bundle).parameters:
        b_kwargs["pqc_alg"] = issuer_pqc_alg
    bundle = build_ai_bundle(**b_kwargs)
    write_ai_bundle(bundle, str(bundle_path))
    bundle_digest = compute_bundle_digest(bundle)

    sigs = bundle.get("signatures") if isinstance(bundle.get("signatures"), Mapping) else {}
    issuer_pub = str(sigs.get("pubkey") or "").strip().lower()
    issuer_pqc_pub = sigs.get("pqc_pubkey") if isinstance(sigs.get("pqc_pubkey"), str) else None
    issuer_pqc_alg_out = sigs.get("pqc_alg") if isinstance(sigs.get("pqc_alg"), str) else None

    # Optional Taproot MAST Fidelity Bond / Governance commitment bound to model_manifest_root
    mast_obj: Optional[TaprootMastCommitment] = None
    if attach_taproot_mast:
        mast_obj = build_taproot_mast(
            issuer_pub,
            [
                ("cooperative_release", compile_policy_tapleaf(issuer_pub)),
                ("bond_timeout_refund", compile_policy_tapleaf(issuer_pub, csv_delay_blocks=int(mast_csv_delay_blocks))),
                ("manifest_hashlock_slash", compile_policy_tapleaf(issuer_pub, hashlock_sha256_hex=manifest_root)),
            ],
        )

    predicate = build_domain_predicate(
        domain=domain,
        model_manifest_root=manifest_root,
        system_prompt_sha256=primary_prompt_sha,
        min_height=min_height,
        max_height=expires_at_height if (min_height is not None and expires_at_height is not None) else None,
        max_amount_sats=eff_max_sats,
        reviewer_pubkeys=reviewer_pubkeys,
        min_reviewers=min_reviewers,
        peer_id=eff_peer,
        adaptor_point_hex=adaptor_presig.adaptor_point_hex if adaptor_presig is not None else None,
    )

    cap_doc = build_executable_capability(
        action=eff_action,
        intent=eff_intent,
        predicate=predicate,
        issuer_privkey=bytes(issuer_privkey),
        hypothesis=hypothesis or f"Model {clean_name} v{clean_ver} matches signed manifest {manifest_root[:16]}... and domain guardrails",
        falsifier=falsifier or "Any weight/prompt bit-flip, expired height, missing quorum/witness, or replay blocks launch fail-closed",
        expires_at_height=expires_at_height,
        max_uses=eff_uses,
        issuer_pqc_privkey=bytes(issuer_pqc_privkey) if issuer_pqc_privkey is not None else None,
        issuer_pqc_pubkey=issuer_pqc_pub,
        issuer_pqc_alg=issuer_pqc_alg_out,
        adaptor_presig=adaptor_presig,
        adaptor_required=adaptor_required,
        taproot_mast=mast_obj,
    )
    cap_digest = compute_capability_digest(cap_doc)
    saved_cap = _atomic_write_json(capability_path, cap_doc, overwrite=overwrite)

    saved_receipt: Optional[str] = None
    if receipt_path is not None:
        saved_receipt = write_receipt(
            bundle,
            str(receipt_path),
            bundle_path=str(bundle_path),
            content_path=str(manifest_path),
            content_sha256_live=str(bundle.get("content_sha256") or ""),
        )

    pack_doc: Dict[str, Any] = {
        "schema": DOMAIN_PACK_SCHEMA_V1,
        "created_at_utc": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "domain": domain,
        "model_name": clean_name,
        "model_version": clean_ver,
        "accountable_party": clean_party,
        "issuer_pubkey": issuer_pub,
        "issuer_pqc_alg": issuer_pqc_alg_out,
        "issuer_pqc_pubkey": issuer_pqc_pub,
        "model_manifest_root": manifest_root,
        "primary_prompt_path": primary_prompt_rel,
        "primary_prompt_sha256": primary_prompt_sha,
        "file_count": inv_info["file_count"],
        "total_bytes": inv_info["total_bytes"],
        "inventory": inv_info["inventory"],
        "artifacts": {
            "manifest_file": manifest_path.name,
            "manifest_sha256": _file_sha256(manifest_path),
            "bundle_file": bundle_path.name,
            "bundle_digest": bundle_digest,
            "capability_file": capability_path.name,
            "capability_id": cap_doc["capability_id"],
            "capability_digest": cap_digest,
            "receipt_file": receipt_path.name if receipt_path is not None else None,
        },
        "taproot_output_pubkey_hex": mast_obj.output_pubkey_xonly_hex if mast_obj is not None else None,
        "accountability_notice": DOMAIN_MODEL_ACCOUNTABILITY_NOTICE,
    }
    saved_pack = _atomic_write_json(pack_path, pack_doc, overwrite=overwrite)

    return DomainModelPackResult(
        pack_path=saved_pack,
        manifest_path=str(manifest_path.resolve()),
        bundle_path=str(bundle_path.resolve()),
        capability_path=saved_cap,
        receipt_path=str(Path(saved_receipt).resolve()) if saved_receipt else None,
        domain=domain,
        model_name=clean_name,
        model_version=clean_ver,
        accountable_party=clean_party,
        model_manifest_root=manifest_root,
        bundle_digest=bundle_digest,
        capability_digest=cap_digest,
        capability_id=str(cap_doc["capability_id"]),
        issuer_pubkey=issuer_pub,
        issuer_pqc_pubkey=issuer_pqc_pub,
        issuer_pqc_alg=issuer_pqc_alg_out,
        taproot_output_pubkey_hex=mast_obj.output_pubkey_xonly_hex if mast_obj is not None else None,
        file_count=inv_info["file_count"],
        total_bytes=inv_info["total_bytes"],
        inventory=inv_info["inventory"],
    )


class DomainModelGate:
    """Fail-closed Pre-Launch Gate enforcing manifest integrity, signatures, capability AST, and audit logging."""

    def __init__(
        self,
        *,
        require_pqc: bool = False,
        trusted_publisher_pubkeys: Optional[Sequence[str]] = None,
        trusted_publisher_pqc_pubkeys: Optional[Sequence[str]] = None,
    ) -> None:
        self.require_pqc = bool(require_pqc)
        self.trusted_publisher_pubkeys = (
            tuple(str(k).strip().lower() for k in trusted_publisher_pubkeys)
            if trusted_publisher_pubkeys is not None
            else None
        )
        self.trusted_publisher_pqc_pubkeys = (
            tuple(str(k).strip() for k in trusted_publisher_pqc_pubkeys)
            if trusted_publisher_pqc_pubkeys is not None
            else None
        )
        self._enforcer = CapabilityEnforcer(
            require_pqc=self.require_pqc,
            trusted_issuer_pubkeys=self.trusted_publisher_pubkeys,
            trusted_issuer_pqc_pubkeys=self.trusted_publisher_pqc_pubkeys,
        )

    def verify_and_arm(
        self,
        pack_path: str,
        model_dir: str,
        *,
        expected_action: Optional[str] = None,
        context: Optional[Mapping[str, Any]] = None,
        current_height: Optional[int] = None,
        witness_adaptor_secret: Optional[bytes] = None,
        flight_recorder_path: Optional[str] = None,
        launcher_privkey: Optional[bytes] = None,
        launch_handler: Optional[Callable[[Mapping[str, Any]], Any]] = None,
    ) -> DomainModelGateResult:
        """Verify live model weights, bundle, and capability mandate; log Flight Recorder; arm/launch."""
        p_path = Path(pack_path).expanduser().resolve()
        m_dir = Path(model_dir).expanduser().resolve()
        pack_dir = p_path.parent

        try:
            pack_doc = strict_json_load_file(p_path)
        except Exception as exc:
            return DomainModelGateResult(
                armed=False,
                pack_path=str(p_path),
                model_dir=str(m_dir),
                domain="",
                model_name="",
                model_version="",
                model_manifest_root="",
                bundle_digest="",
                capability_digest="",
                errors=(f"Cannot parse domain pack JSON: {exc}",),
                predicate_trace=(),
            )

        if not isinstance(pack_doc, dict) or pack_doc.get("schema") != DOMAIN_PACK_SCHEMA_V1:
            return DomainModelGateResult(
                armed=False,
                pack_path=str(p_path),
                model_dir=str(m_dir),
                domain="",
                model_name="",
                model_version="",
                model_manifest_root="",
                bundle_digest="",
                capability_digest="",
                errors=(f"Invalid domain pack schema (expected {DOMAIN_PACK_SCHEMA_V1!r}).",),
                predicate_trace=(),
            )

        domain = str(pack_doc.get("domain") or "")
        model_name = str(pack_doc.get("model_name") or "")
        model_version = str(pack_doc.get("model_version") or "")
        expected_root = str(pack_doc.get("model_manifest_root") or "").strip().lower()
        arts = pack_doc.get("artifacts") if isinstance(pack_doc.get("artifacts"), Mapping) else {}

        # Prevent path traversal in artifact filenames
        def _safe_sibling(name_val: Any, label: str) -> Path:
            if not isinstance(name_val, str) or not name_val or "/" in name_val or "\\" in name_val or ".." in name_val:
                raise ValueError(f"Unsafe artifact filename for {label}: {name_val!r}")
            return (pack_dir / name_val).resolve()

        errs: List[str] = []
        try:
            manifest_p = _safe_sibling(arts.get("manifest_file"), "manifest_file")
            bundle_p = _safe_sibling(arts.get("bundle_file"), "bundle_file")
            cap_p = _safe_sibling(arts.get("capability_file"), "capability_file")
            stored_manifest = load_manifest(str(manifest_p))
            bundle_doc = strict_json_load_file(bundle_p)
            cap_doc = strict_json_load_file(cap_p)
        except Exception as exc:
            return DomainModelGateResult(
                armed=False,
                pack_path=str(p_path),
                model_dir=str(m_dir),
                domain=domain,
                model_name=model_name,
                model_version=model_version,
                model_manifest_root=expected_root,
                bundle_digest=str(arts.get("bundle_digest") or ""),
                capability_digest=str(arts.get("capability_digest") or ""),
                errors=(f"Artifact load failed: {exc}",),
                predicate_trace=(),
            )

        # 1. Live directory re-hash & manifest diff (catches ANY 1-byte weight/LoRA/prompt tamper!)
        if not m_dir.is_dir():
            errs.append(f"Model directory not found: {m_dir}")
            live_root = ""
            live_prompt_sha: Optional[str] = None
        else:
            live_manifest = build_manifest(str(m_dir))
            live_root = str(live_manifest["root_sha256"]).lower()
            diff_errs = compare_manifests(live_manifest, stored_manifest)
            if diff_errs:
                errs.append(
                    "MODEL_WEIGHTS_TAMPERED: live directory differs from signed manifest: "
                    + "; ".join(str(d) for d in diff_errs)
                )
            if not hmac.compare_digest(live_root, expected_root):
                errs.append(f"MODEL_ROOT_MISMATCH: live={live_root} != pack={expected_root}")
            prim_rel = pack_doc.get("primary_prompt_path")
            live_prompt_sha = None
            if isinstance(prim_rel, str) and prim_rel:
                for fe in live_manifest.get("files") or []:
                    if fe.get("path") == prim_rel:
                        live_prompt_sha = str(fe.get("sha256") or "").lower()
                        break

        # 2. Verify signed bundle against manifest file (BIP-340 / Hybrid PQC + canonical M_E)
        eff_require_pqc = bool(self.require_pqc or self.trusted_publisher_pqc_pubkeys is not None)
        b_errs, _b_notes = verify_bundle_dict(
            bundle_doc,
            content_path=str(manifest_p),
            require_signature=True,
            require_envelope_signature=True,
            require_canonical_mass=True,
            require_pqc=eff_require_pqc,
        )
        errs.extend(b_errs)

        # Optional publisher pins on bundle
        if self.trusted_publisher_pubkeys is not None:
            b_pub = str((bundle_doc.get("signatures") or {}).get("pubkey") or "").strip().lower()
            if b_pub not in self.trusted_publisher_pubkeys:
                errs.append("PUBLISHER_PIN_MISMATCH: bundle signer pubkey not in trusted_publisher_pubkeys.")
        if self.trusted_publisher_pqc_pubkeys is not None:
            matched_pqc = False
            for pin in self.trusted_publisher_pqc_pubkeys:
                if not verify_bundle_key_pins(bundle_doc, expected_pqc_pubkey=pin):
                    matched_pqc = True
                    break
            if not matched_pqc:
                errs.append("PUBLISHER_PQC_PIN_MISMATCH: bundle PQC pubkey not in trusted_publisher_pqc_pubkeys.")

        # 3. Cross-artifact anti-transplant binding checks
        actual_bundle_digest = compute_bundle_digest(bundle_doc)
        if actual_bundle_digest != str(arts.get("bundle_digest") or "").strip().lower():
            errs.append("PACK_BUNDLE_DIGEST_MISMATCH: bundle file does not match domain_pack index.")
        actual_cap_digest = compute_capability_digest(cap_doc)
        if actual_cap_digest != str(arts.get("capability_digest") or "").strip().lower():
            errs.append("PACK_CAPABILITY_DIGEST_MISMATCH: capability file does not match domain_pack index.")
        bundle_signer = str((bundle_doc.get("signatures") or {}).get("pubkey") or "").strip().lower()
        cap_issuer = str(cap_doc.get("issuer_pubkey") or "").strip().lower()
        if bundle_signer and cap_issuer and bundle_signer != cap_issuer:
            errs.append("CROSS_ARTIFACT_ISSUER_MISMATCH: bundle signer != capability issuer.")

        if errs:
            return DomainModelGateResult(
                armed=False,
                pack_path=str(p_path),
                model_dir=str(m_dir),
                domain=domain,
                model_name=model_name,
                model_version=model_version,
                model_manifest_root=expected_root,
                bundle_digest=actual_bundle_digest,
                capability_digest=actual_cap_digest,
                errors=tuple(dict.fromkeys(errs)),
                predicate_trace=(),
            )

        # 4. Execute CapabilityEnforcer with live verified model hashes injected into context
        eval_ctx: Dict[str, Any] = dict(context or {})
        eval_ctx["model_manifest_root"] = live_root
        if live_prompt_sha is not None:
            eval_ctx["system_prompt_sha256"] = live_prompt_sha
        eval_ctx["model_name"] = model_name
        eval_ctx["model_version"] = model_version
        eval_ctx["domain"] = domain

        eff_action = expected_action or str(cap_doc.get("action") or "")

        def _armed_runner(verified_ctx: Mapping[str, Any]) -> Any:
            if launch_handler is not None:
                return launch_handler(verified_ctx)
            return {
                "armed": True,
                "model_name": model_name,
                "model_version": model_version,
                "model_manifest_root": live_root,
            }

        cap_res = self._enforcer.execute(
            cap_doc,
            expected_action=eff_action,
            context=eval_ctx,
            handler=_armed_runner,
            current_height=current_height,
            witness_adaptor_secret=witness_adaptor_secret,
        )
        if not cap_res.executed:
            return DomainModelGateResult(
                armed=False,
                pack_path=str(p_path),
                model_dir=str(m_dir),
                domain=domain,
                model_name=model_name,
                model_version=model_version,
                model_manifest_root=live_root,
                bundle_digest=actual_bundle_digest,
                capability_digest=actual_cap_digest,
                errors=cap_res.errors,
                predicate_trace=cap_res.predicate_trace,
                capability_result=cap_res,
            )

        # 5. Optional Flight Recorder accountability log
        fr_logged = False
        if flight_recorder_path:
            append_step_jsonl(
                str(Path(flight_recorder_path).expanduser().resolve()),
                hypothesis=str(cap_doc.get("hypothesis") or f"Arm domain model {model_name} v{model_version}"),
                falsifier=str(cap_doc.get("falsifier") or "Manifest tamper or capability failure blocks launch"),
                input_sha256=live_root,
                procedure_sha256=actual_cap_digest,
                output_sha256=actual_bundle_digest,
                privkey=bytes(launcher_privkey) if launcher_privkey is not None else None,
            )
            fr_logged = True

        return DomainModelGateResult(
            armed=True,
            pack_path=str(p_path),
            model_dir=str(m_dir),
            domain=domain,
            model_name=model_name,
            model_version=model_version,
            model_manifest_root=live_root,
            bundle_digest=actual_bundle_digest,
            capability_digest=actual_cap_digest,
            errors=(),
            predicate_trace=cap_res.predicate_trace,
            capability_result=cap_res,
            launch_output=cap_res.handler_output,
            flight_recorder_logged=fr_logged,
            completed_adaptor_sig_hex=cap_res.completed_adaptor_sig_hex,
            taproot_output_pubkey_hex=cap_res.taproot_output_pubkey_hex,
        )
