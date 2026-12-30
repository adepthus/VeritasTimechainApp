# -*- coding: utf-8 -*-
"""BIP-341 Taproot MAST (TapLeaf / TapBranch / TapTweak) Commitment Engine.

License: Apache-2.0 (see LICENSE and NOTICE).

Compiles named executable Tapscript policy clauses into an exact BIP-341 MAST
Merkle tree (`0 B` on-chain footprint in the cooperative key-path spend; exact
Merkle inclusion proof + Taproot tweaked output key verification on dispute).
"""
from __future__ import annotations

import hashlib
import hmac
from dataclasses import dataclass
from typing import Any, Dict, List, Mapping, Optional, Sequence, Tuple

from embit.util import secp256k1

from .adaptor_schnorr import bip340_tagged_hash

TAPROOT_MAST_SCHEMA_V1 = "veritas_taproot_mast_v1"
TAPSCRIPT_LEAF_VERSION = 0xC0

# Minimal Bitcoin Tapscript opcodes used by deterministic policy leaf compiler
OP_DROP = 0x75
OP_EQUALVERIFY = 0x88
OP_SHA256 = 0xA8
OP_CHECKSIG = 0xAC
OP_CHECKSEQUENCEVERIFY = 0xB2


def _compact_size(n: int) -> bytes:
    if n < 0:
        raise ValueError("compact_size requires n >= 0")
    if n < 0xFD:
        return bytes([n])
    if n <= 0xFFFF:
        return b"\xfd" + n.to_bytes(2, "little")
    if n <= 0xFFFFFFFF:
        return b"\xfe" + n.to_bytes(4, "little")
    return b"\xff" + n.to_bytes(8, "little")


def _encode_script_num(n: int) -> bytes:
    if n == 0:
        return b"\x00"
    if 1 <= n <= 16:
        return bytes([0x50 + n])
    neg = n < 0
    abs_n = abs(n)
    out = bytearray()
    while abs_n:
        out.append(abs_n & 0xFF)
        abs_n >>= 8
    if out[-1] & 0x80:
        out.append(0x80 if neg else 0x00)
    elif neg:
        out[-1] |= 0x80
    return bytes([len(out)]) + bytes(out)


def _push_bytes(data: bytes) -> bytes:
    n = len(data)
    if n <= 75:
        return bytes([n]) + data
    if n <= 255:
        return b"\x4c" + bytes([n]) + data
    if n <= 65535:
        return b"\x4d" + n.to_bytes(2, "little") + data
    raise ValueError("Tapscript push too large")


def compile_policy_tapleaf(
    pubkey_xonly_hex: str,
    *,
    csv_delay_blocks: Optional[int] = None,
    hashlock_sha256_hex: Optional[str] = None,
) -> bytes:
    """Compile a deterministic BIP-342 Tapscript leaf for a policy execution branch.

    Supports optional relative timelock (`OP_CHECKSEQUENCEVERIFY OP_DROP`),
    optional SHA-256 hashlock (`OP_SHA256 <32B> OP_EQUALVERIFY`), and `<xonly_pk> OP_CHECKSIG`.
    """
    pk = bytes.fromhex(str(pubkey_xonly_hex or "").strip())
    if len(pk) != 32:
        raise ValueError("pubkey_xonly_hex must be 32 bytes (64 hex chars).")

    script = bytearray()
    if csv_delay_blocks is not None:
        if isinstance(csv_delay_blocks, bool) or not isinstance(csv_delay_blocks, int) or csv_delay_blocks < 1 or csv_delay_blocks > 65535:
            raise ValueError("csv_delay_blocks must be an integer in [1, 65535].")
        script.extend(_encode_script_num(csv_delay_blocks))
        script.append(OP_CHECKSEQUENCEVERIFY)
        script.append(OP_DROP)

    if hashlock_sha256_hex is not None:
        hl = bytes.fromhex(str(hashlock_sha256_hex).strip())
        if len(hl) != 32:
            raise ValueError("hashlock_sha256_hex must be 32 bytes (64 hex chars).")
        script.append(OP_SHA256)
        script.extend(_push_bytes(hl))
        script.append(OP_EQUALVERIFY)

    script.extend(_push_bytes(pk))
    script.append(OP_CHECKSIG)
    return bytes(script)


def tapleaf_hash(script_bytes: bytes, *, leaf_version: int = TAPSCRIPT_LEAF_VERSION) -> bytes:
    """Compute exact BIP-341 TapLeaf hash."""
    if not isinstance(script_bytes, (bytes, bytearray)) or len(script_bytes) == 0:
        raise ValueError("script_bytes must be non-empty bytes.")
    if not (0 <= leaf_version <= 0xFE) or (leaf_version & 1) != 0:
        raise ValueError("BIP-341 leaf_version must be an even byte (default 0xC0).")
    raw = bytes([leaf_version]) + _compact_size(len(script_bytes)) + bytes(script_bytes)
    return bip340_tagged_hash("TapLeaf", raw)


def tapbranch_hash(a: bytes, b: bytes) -> bytes:
    """Compute exact BIP-341 lexicographically sorted TapBranch hash."""
    if len(a) != 32 or len(b) != 32:
        raise ValueError("TapBranch children must each be 32 bytes.")
    lo, hi = (a, b) if a <= b else (b, a)
    return bip340_tagged_hash("TapBranch", lo + hi)


def compute_taproot_output_key(
    internal_pubkey_xonly: bytes,
    merkle_root: Optional[bytes],
) -> Tuple[bytes, int, bytes]:
    """Compute BIP-341 tweaked Taproot output key `(output_xonly_32b, parity_bit, tweak_32b)`."""
    if not isinstance(internal_pubkey_xonly, (bytes, bytearray)) or len(internal_pubkey_xonly) != 32:
        raise ValueError("internal_pubkey_xonly must be 32 bytes.")
    if merkle_root is not None and (not isinstance(merkle_root, (bytes, bytearray)) or len(merkle_root) != 32):
        raise ValueError("merkle_root must be None or 32 bytes.")

    px = bytes(internal_pubkey_xonly)
    tweak = bip340_tagged_hash("TapTweak", px + (bytes(merkle_root) if merkle_root is not None else b""))
    pub = secp256k1.ec_pubkey_parse(b"\x02" + px)
    secp256k1.ec_pubkey_tweak_add(pub, tweak)
    comp = bytes(secp256k1.ec_pubkey_serialize(pub, secp256k1.EC_COMPRESSED))
    parity = 0 if comp[0] == 0x02 else 1
    return comp[1:], parity, tweak


@dataclass(frozen=True)
class TaprootMastLeaf:
    name: str
    leaf_version: int
    script_hex: str
    leaf_hash_hex: str
    merkle_path: Tuple[str, ...]

    def to_dict(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "leaf_version": self.leaf_version,
            "script_hex": self.script_hex,
            "leaf_hash_hex": self.leaf_hash_hex,
            "merkle_path": list(self.merkle_path),
        }

    @classmethod
    def from_dict(cls, d: Mapping[str, Any]) -> "TaprootMastLeaf":
        return cls(
            name=str(d["name"]),
            leaf_version=int(d.get("leaf_version", TAPSCRIPT_LEAF_VERSION)),
            script_hex=str(d["script_hex"]).strip().lower(),
            leaf_hash_hex=str(d["leaf_hash_hex"]).strip().lower(),
            merkle_path=tuple(str(x).strip().lower() for x in (d.get("merkle_path") or [])),
        )


@dataclass(frozen=True)
class TaprootMastCommitment:
    """BIP-341 Taproot MAST commitment binding multiple executable clauses into a single 32 B key Q."""

    internal_pubkey_xonly_hex: str
    merkle_root_hex: str
    output_pubkey_xonly_hex: str
    output_parity: int
    tweak_hex: str
    leaves: Tuple[TaprootMastLeaf, ...]
    schema: str = TAPROOT_MAST_SCHEMA_V1

    def to_dict(self) -> Dict[str, Any]:
        return {
            "schema": self.schema,
            "internal_pubkey_xonly_hex": self.internal_pubkey_xonly_hex,
            "merkle_root_hex": self.merkle_root_hex,
            "output_pubkey_xonly_hex": self.output_pubkey_xonly_hex,
            "output_parity": int(self.output_parity),
            "tweak_hex": self.tweak_hex,
            "leaves": [leaf.to_dict() for leaf in self.leaves],
        }

    @classmethod
    def from_dict(cls, d: Mapping[str, Any]) -> "TaprootMastCommitment":
        if not isinstance(d, Mapping) or d.get("schema") != TAPROOT_MAST_SCHEMA_V1:
            raise ValueError(f"Expected schema={TAPROOT_MAST_SCHEMA_V1!r}.")
        return cls(
            internal_pubkey_xonly_hex=str(d["internal_pubkey_xonly_hex"]).strip().lower(),
            merkle_root_hex=str(d["merkle_root_hex"]).strip().lower(),
            output_pubkey_xonly_hex=str(d["output_pubkey_xonly_hex"]).strip().lower(),
            output_parity=int(d["output_parity"]),
            tweak_hex=str(d["tweak_hex"]).strip().lower(),
            leaves=tuple(TaprootMastLeaf.from_dict(x) for x in (d.get("leaves") or [])),
        )


def _build_merkle_tree(leaf_hashes: Sequence[bytes]) -> Tuple[bytes, List[Tuple[bytes, ...]]]:
    """Build balanced binary TapBranch tree returning `(merkle_root, per_leaf_paths)`."""
    n = len(leaf_hashes)
    if n == 0:
        raise ValueError("MAST requires at least one Tapscript leaf.")
    if n == 1:
        return leaf_hashes[0], [()]

    # Track (node_hash, [member_leaf_indices]) bottom-up
    paths: List[List[bytes]] = [[] for _ in range(n)]
    level: List[Tuple[bytes, List[int]]] = [(h, [i]) for i, h in enumerate(leaf_hashes)]
    while len(level) > 1:
        nxt: List[Tuple[bytes, List[int]]] = []
        i = 0
        while i < len(level):
            if i + 1 < len(level):
                lh, l_idx = level[i]
                rh, r_idx = level[i + 1]
                for idx in l_idx:
                    paths[idx].append(rh)
                for idx in r_idx:
                    paths[idx].append(lh)
                nxt.append((tapbranch_hash(lh, rh), l_idx + r_idx))
                i += 2
            else:
                nxt.append(level[i])
                i += 1
        level = nxt
    return level[0][0], [tuple(p) for p in paths]


def build_taproot_mast(
    internal_pubkey_xonly_hex: str,
    leaves: Sequence[Tuple[str, bytes]],
    *,
    leaf_version: int = TAPSCRIPT_LEAF_VERSION,
) -> TaprootMastCommitment:
    """Build a BIP-341 Taproot MAST commitment from named `(clause_name, tapscript_bytes)` pairs."""
    pk_bytes = bytes.fromhex(str(internal_pubkey_xonly_hex or "").strip())
    if len(pk_bytes) != 32:
        raise ValueError("internal_pubkey_xonly_hex must be 64 hex chars.")
    if not leaves:
        raise ValueError("leaves must contain at least one (name, script_bytes) entry.")

    seen_names = set()
    norm_entries: List[Tuple[str, bytes, bytes]] = []
    for name, script in leaves:
        cname = str(name or "").strip()
        if not cname or cname in seen_names:
            raise ValueError(f"Invalid or duplicate MAST leaf name: {name!r}")
        seen_names.add(cname)
        lh = tapleaf_hash(bytes(script), leaf_version=leaf_version)
        norm_entries.append((cname, bytes(script), lh))

    merkle_root, paths = _build_merkle_tree([e[2] for e in norm_entries])
    out_xonly, parity, tweak = compute_taproot_output_key(pk_bytes, merkle_root)

    leaf_objs = tuple(
        TaprootMastLeaf(
            name=cname,
            leaf_version=leaf_version,
            script_hex=script.hex(),
            leaf_hash_hex=lh.hex(),
            merkle_path=tuple(p.hex() for p in path),
        )
        for (cname, script, lh), path in zip(norm_entries, paths)
    )
    return TaprootMastCommitment(
        internal_pubkey_xonly_hex=pk_bytes.hex(),
        merkle_root_hex=merkle_root.hex(),
        output_pubkey_xonly_hex=out_xonly.hex(),
        output_parity=parity,
        tweak_hex=tweak.hex(),
        leaves=leaf_objs,
    )


def verify_taproot_mast_commitment(commitment: TaprootMastCommitment) -> Tuple[bool, List[str]]:
    """Fail-closed offline verification of every MAST leaf inclusion path and tweaked output key Q."""
    errs: List[str] = []
    try:
        pk_bytes = bytes.fromhex(commitment.internal_pubkey_xonly_hex)
        m_root = bytes.fromhex(commitment.merkle_root_hex)
        out_pk = bytes.fromhex(commitment.output_pubkey_xonly_hex)
        tweak_b = bytes.fromhex(commitment.tweak_hex)
    except ValueError as exc:
        return False, [f"Malformed hex in TaprootMastCommitment: {exc}"]

    if len(pk_bytes) != 32 or len(m_root) != 32 or len(out_pk) != 32 or len(tweak_b) != 32:
        errs.append("All BIP-341 keys/roots/tweaks must be 32 bytes.")
        return False, errs
    if not commitment.leaves:
        errs.append("MAST commitment contains no leaves.")
        return False, errs

    for leaf in commitment.leaves:
        try:
            script_b = bytes.fromhex(leaf.script_hex)
            expected_lh = tapleaf_hash(script_b, leaf_version=leaf.leaf_version)
        except Exception as exc:
            errs.append(f"Leaf {leaf.name!r}: invalid Tapscript/version ({exc})")
            continue
        if expected_lh.hex() != leaf.leaf_hash_hex:
            errs.append(f"Leaf {leaf.name!r}: leaf_hash mismatch")
            continue
        cur = expected_lh
        bad_path = False
        for sibling_hex in leaf.merkle_path:
            try:
                sib = bytes.fromhex(sibling_hex)
                if len(sib) != 32:
                    raise ValueError("sibling not 32 B")
                cur = tapbranch_hash(cur, sib)
            except Exception as exc:
                errs.append(f"Leaf {leaf.name!r}: malformed merkle_path ({exc})")
                bad_path = True
                break
        if not bad_path and not hmac.compare_digest(cur, m_root):
            errs.append(f"Leaf {leaf.name!r}: Merkle path does not reconstruct merkle_root")

    try:
        calc_out, calc_parity, calc_tweak = compute_taproot_output_key(pk_bytes, m_root)
    except Exception as exc:
        errs.append(f"TapTweak computation error: {exc}")
        return False, errs

    if not hmac.compare_digest(calc_tweak, tweak_b):
        errs.append("TapTweak digest mismatch")
    if not hmac.compare_digest(calc_out, out_pk):
        errs.append("Tweaked Taproot output key Q mismatch")
    if calc_parity != commitment.output_parity:
        errs.append(f"Tweaked Taproot output parity mismatch ({calc_parity} != {commitment.output_parity})")

    return len(errs) == 0, errs
