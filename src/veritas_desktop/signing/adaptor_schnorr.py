# -*- coding: utf-8 -*-
"""BIP-340 Schnorr Adaptor Signatures on native `libsecp256k1` (`embit`).

License: Apache-2.0 (see LICENSE and NOTICE).

Implements mathematically exact BIP-340 Schnorr Adaptor Signatures:
  - `adaptor_presign_digest`  : Creates verifiable pre-signature `(R, s_tilde)` bound to
                                adaptor point `T = t * G` such that `R_eff = R + T` has even Y.
  - `adaptor_verify_digest`   : Verifies `s_tilde * G == R + e * P_even` where
                                `e = BIP0340/challenge(x(R + T) || P_x || msg32)`.
  - `adaptor_adapt`           : Completes `s = (s_tilde + t) mod n` -> standard 64 B BIP-340
                                signature `(x(R + T) || s)` verified directly by Bitcoin Taproot
                                / `libsecp256k1.schnorrsig_verify`.
  - `adaptor_extract`         : Atomically extracts witness secret `t = (s - s_tilde) mod n`
                                from `(presig, completed_sig64)` and verifies `t * G == T`.

Epistemic boundary:
  Adaptor signatures enforce atomic conditional execution / Fidelity Bond slashing / DLC
  settlement upon witness revelation `t`, NEVER semantic truth without a verified witness.
"""
from __future__ import annotations

import hashlib
import hmac
import secrets
from dataclasses import dataclass
from typing import Any, Dict, Mapping, Optional, Tuple

from embit.util import secp256k1

SECP256K1_N = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEBAAEDCE6AF48A03BBFD25E8CD0364141
ADAPTOR_SCHEMA_V1 = "veritas_adaptor_presig_v1"
ADAPTOR_EPISTEMIC_NOTICE = (
    "ADAPTOR_EXECUTION_BOUNDARY: A BIP-340 adaptor pre-signature binds conditional executability "
    "atomically to witness secret t (T = t*G). Settlement depends on the external oracle/protocol "
    "releasing t — never PoW depth alone (dM_verifiability / dM_irreversibility = 0)."
)


def bip340_tagged_hash(tag: str, data: bytes) -> bytes:
    """Compute exact BIP-340 / BIP-341 tagged hash: SHA256(SHA256(tag) || SHA256(tag) || data)."""
    t_hash = hashlib.sha256(tag.encode("utf-8")).digest()
    return hashlib.sha256(t_hash + t_hash + data).digest()


def _check_scalar(val: bytes, label: str) -> int:
    if not isinstance(val, (bytes, bytearray)) or len(val) != 32:
        raise ValueError(f"{label} must be 32 bytes.")
    num = int.from_bytes(val, "big")
    if num <= 0 or num >= SECP256K1_N:
        raise ValueError(f"{label} scalar out of range (must be in [1, n-1]).")
    return num


def _parse_compressed_point(point33: bytes, label: str):
    if not isinstance(point33, (bytes, bytearray)) or len(point33) != 33 or point33[0] not in (0x02, 0x03):
        raise ValueError(f"{label} must be a 33-byte compressed SEC secp256k1 point.")
    return secp256k1.ec_pubkey_parse(bytes(point33))


def _serialize_compressed(pub_obj) -> bytes:
    return bytes(secp256k1.ec_pubkey_serialize(pub_obj, secp256k1.EC_COMPRESSED))


def _pubkey_from_privkey_even_y(privkey32: bytes) -> Tuple[int, bytes, bytes]:
    """Return `(d_even, pubkey_xonly_32b, pubkey_compressed_33b)` with even Y per BIP-340."""
    d = _check_scalar(privkey32, "privkey")
    pub_obj = secp256k1.ec_pubkey_create(d.to_bytes(32, "big"))
    comp = _serialize_compressed(pub_obj)
    if comp[0] == 0x03:
        d = SECP256K1_N - d
        comp = b"\x02" + comp[1:]
    return d, comp[1:], comp


def _verify_raw_bip340(pubkey_xonly_32b: bytes, msg32: bytes, sig64: bytes) -> bool:
    if len(pubkey_xonly_32b) != 32 or len(msg32) != 32 or len(sig64) != 64:
        return False
    try:
        pub_even = secp256k1.ec_pubkey_parse(b"\x02" + bytes(pubkey_xonly_32b))
        xonly, _ = secp256k1.xonly_pubkey_from_pubkey(pub_even)
        return bool(secp256k1.schnorrsig_verify(bytes(sig64), bytes(msg32), xonly))
    except Exception:
        return False


def adaptor_point_from_secret(secret_t: bytes) -> bytes:
    """Compute compressed 33-byte secp256k1 adaptor point `T = t * G`."""
    t_int = _check_scalar(secret_t, "adaptor_secret")
    pub = secp256k1.ec_pubkey_create(t_int.to_bytes(32, "big"))
    return _serialize_compressed(pub)


def generate_adaptor_secret() -> Tuple[bytes, bytes]:
    """Generate a fresh CSPRNG adaptor witness `(secret_t_32b, adaptor_point_T_33b)`."""
    while True:
        cand = secrets.token_bytes(32)
        num = int.from_bytes(cand, "big")
        if 0 < num < SECP256K1_N:
            return cand, adaptor_point_from_secret(cand)


@dataclass(frozen=True)
class AdaptorPreSignature:
    """Verifiable BIP-340 Schnorr Adaptor Pre-Signature locked to adaptor point `T`."""

    pubkey_xonly_hex: str
    msg_digest_hex: str
    adaptor_point_hex: str
    nonce_point_hex: str
    effective_r_xonly_hex: str
    s_tilde_hex: str
    schema: str = ADAPTOR_SCHEMA_V1

    def to_dict(self) -> Dict[str, str]:
        return {
            "schema": self.schema,
            "pubkey_xonly_hex": self.pubkey_xonly_hex,
            "msg_digest_hex": self.msg_digest_hex,
            "adaptor_point_hex": self.adaptor_point_hex,
            "nonce_point_hex": self.nonce_point_hex,
            "effective_r_xonly_hex": self.effective_r_xonly_hex,
            "s_tilde_hex": self.s_tilde_hex,
        }

    @classmethod
    def from_dict(cls, doc: Mapping[str, Any]) -> "AdaptorPreSignature":
        if not isinstance(doc, Mapping) or doc.get("schema") != ADAPTOR_SCHEMA_V1:
            raise ValueError(f"Expected schema={ADAPTOR_SCHEMA_V1!r}.")
        return cls(
            pubkey_xonly_hex=str(doc["pubkey_xonly_hex"]).strip().lower(),
            msg_digest_hex=str(doc["msg_digest_hex"]).strip().lower(),
            adaptor_point_hex=str(doc["adaptor_point_hex"]).strip().lower(),
            nonce_point_hex=str(doc["nonce_point_hex"]).strip().lower(),
            effective_r_xonly_hex=str(doc["effective_r_xonly_hex"]).strip().lower(),
            s_tilde_hex=str(doc["s_tilde_hex"]).strip().lower(),
        )


def adaptor_presign_digest(
    privkey: bytes,
    msg32: bytes,
    adaptor_point: bytes,
    *,
    aux_rand: Optional[bytes] = None,
) -> AdaptorPreSignature:
    """Create a verifiable BIP-340 adaptor pre-signature over a 32-byte digest `msg32`."""
    if not isinstance(msg32, (bytes, bytearray)) or len(msg32) != 32:
        raise ValueError("msg32 must be exactly 32 bytes.")
    d_even, pub_x, _ = _pubkey_from_privkey_even_y(privkey)
    t_pub = _parse_compressed_point(adaptor_point, "adaptor_point")
    t_comp = _serialize_compressed(t_pub)
    aux = bytes(aux_rand) if aux_rand is not None else secrets.token_bytes(32)
    if len(aux) != 32:
        raise ValueError("aux_rand must be exactly 32 bytes.")

    # Hedged BIP-340-style nonce derivation binding (d_even, pub_x, T, msg32, aux, ctr)
    t_aux = bip340_tagged_hash("BIP0340/aux", aux)
    masked_d = bytes(a ^ b for a, b in zip(d_even.to_bytes(32, "big"), t_aux))

    for ctr in range(1, 256):
        k_hash = bip340_tagged_hash(
            "VeritasAdaptor/nonce",
            masked_d + pub_x + t_comp + bytes(msg32) + ctr.to_bytes(4, "big"),
        )
        k = int.from_bytes(k_hash, "big") % SECP256K1_N
        if k == 0:
            continue
        r_pub = secp256k1.ec_pubkey_create(k.to_bytes(32, "big"))
        try:
            r_eff_pub = secp256k1.ec_pubkey_combine(r_pub, t_pub)
        except Exception:
            continue
        r_eff_comp = _serialize_compressed(r_eff_pub)
        # Canonical even-Y requirement on R_eff = R + T guarantees unambiguous BIP-340 adaptation
        if r_eff_comp[0] != 0x02:
            continue

        r_eff_x = r_eff_comp[1:]
        e_bytes = bip340_tagged_hash("BIP0340/challenge", r_eff_x + pub_x + bytes(msg32))
        e = int.from_bytes(e_bytes, "big") % SECP256K1_N
        s_tilde = (k + e * d_even) % SECP256K1_N
        if s_tilde == 0:
            continue

        return AdaptorPreSignature(
            pubkey_xonly_hex=pub_x.hex(),
            msg_digest_hex=bytes(msg32).hex(),
            adaptor_point_hex=t_comp.hex(),
            nonce_point_hex=_serialize_compressed(r_pub).hex(),
            effective_r_xonly_hex=r_eff_x.hex(),
            s_tilde_hex=s_tilde.to_bytes(32, "big").hex(),
        )
    raise RuntimeError("Failed to sample valid even-Y adaptor nonce.")


def adaptor_verify_digest(
    pubkey_xonly: bytes,
    msg32: bytes,
    presig: AdaptorPreSignature,
) -> bool:
    """Verify a BIP-340 adaptor pre-signature without knowing the adaptor secret `t`."""
    try:
        if not isinstance(pubkey_xonly, (bytes, bytearray)) or len(pubkey_xonly) != 32:
            return False
        if not isinstance(msg32, (bytes, bytearray)) or len(msg32) != 32:
            return False
        pub_x = bytes(pubkey_xonly)
        if pub_x.hex() != presig.pubkey_xonly_hex.lower():
            return False
        if bytes(msg32).hex() != presig.msg_digest_hex.lower():
            return False

        p_even = secp256k1.ec_pubkey_parse(b"\x02" + pub_x)
        t_pub = _parse_compressed_point(bytes.fromhex(presig.adaptor_point_hex), "adaptor_point")
        r_pub = _parse_compressed_point(bytes.fromhex(presig.nonce_point_hex), "nonce_point")
        s_tilde = _check_scalar(bytes.fromhex(presig.s_tilde_hex), "s_tilde")

        r_eff_pub = secp256k1.ec_pubkey_combine(r_pub, t_pub)
        r_eff_comp = _serialize_compressed(r_eff_pub)
        if r_eff_comp[0] != 0x02:
            return False
        r_eff_x = r_eff_comp[1:]
        if r_eff_x.hex() != presig.effective_r_xonly_hex.lower():
            return False

        e_bytes = bip340_tagged_hash("BIP0340/challenge", r_eff_x + pub_x + bytes(msg32))
        e = int.from_bytes(e_bytes, "big") % SECP256K1_N

        # Check s_tilde * G == R + e * P_even
        lhs = _serialize_compressed(secp256k1.ec_pubkey_create(s_tilde.to_bytes(32, "big")))
        if e == 0:
            rhs = _serialize_compressed(r_pub)
        else:
            ep = secp256k1.ec_pubkey_parse(b"\x02" + pub_x)
            secp256k1.ec_pubkey_tweak_mul(ep, e.to_bytes(32, "big"))
            rhs = _serialize_compressed(secp256k1.ec_pubkey_combine(r_pub, ep))
        return hmac.compare_digest(lhs, rhs)
    except Exception:
        return False


def adaptor_adapt(presig: AdaptorPreSignature, adaptor_secret: bytes) -> bytes:
    """Adapt pre-signature using witness secret `t` (`t*G == T`), returning a valid 64 B BIP-340 signature."""
    t_int = _check_scalar(adaptor_secret, "adaptor_secret")
    expected_t_comp = bytes.fromhex(presig.adaptor_point_hex)
    actual_t_comp = adaptor_point_from_secret(t_int.to_bytes(32, "big"))
    if not hmac.compare_digest(actual_t_comp, expected_t_comp):
        raise ValueError("Adaptor secret t does not match presig adaptor_point T (t*G != T).")

    pub_x = bytes.fromhex(presig.pubkey_xonly_hex)
    msg32 = bytes.fromhex(presig.msg_digest_hex)
    if not adaptor_verify_digest(pub_x, msg32, presig):
        raise ValueError("Cannot adapt an invalid adaptor pre-signature.")

    s_tilde = _check_scalar(bytes.fromhex(presig.s_tilde_hex), "s_tilde")
    s_final = (s_tilde + t_int) % SECP256K1_N
    if s_final == 0:
        raise ValueError("Degenerate zero signature scalar s == 0.")

    sig64 = bytes.fromhex(presig.effective_r_xonly_hex) + s_final.to_bytes(32, "big")
    if not _verify_raw_bip340(pub_x, msg32, sig64):
        raise RuntimeError("Adapted BIP-340 signature failed libsecp256k1 verification.")
    return sig64


def adaptor_extract(
    presig: AdaptorPreSignature,
    completed_sig64: bytes,
    *,
    pubkey_xonly: Optional[bytes] = None,
    msg32: Optional[bytes] = None,
) -> bytes:
    """Atomically extract 32-byte witness secret `t` from `(presig, completed_sig64)`."""
    if not isinstance(completed_sig64, (bytes, bytearray)) or len(completed_sig64) != 64:
        raise ValueError("completed_sig64 must be exactly 64 bytes.")
    eff_pub = bytes(pubkey_xonly) if pubkey_xonly is not None else bytes.fromhex(presig.pubkey_xonly_hex)
    eff_msg = bytes(msg32) if msg32 is not None else bytes.fromhex(presig.msg_digest_hex)

    if not adaptor_verify_digest(eff_pub, eff_msg, presig):
        raise ValueError("Adaptor pre-signature is invalid.")
    if not _verify_raw_bip340(eff_pub, eff_msg, bytes(completed_sig64)):
        raise ValueError("Completed BIP-340 signature is invalid.")
    if not hmac.compare_digest(bytes(completed_sig64[:32]), bytes.fromhex(presig.effective_r_xonly_hex)):
        raise ValueError("Completed signature R.x does not match adaptor pre-signature R_eff.x.")

    s_final = _check_scalar(bytes(completed_sig64[32:]), "s_final")
    s_tilde = _check_scalar(bytes.fromhex(presig.s_tilde_hex), "s_tilde")
    t_cand = (s_final - s_tilde) % SECP256K1_N
    if t_cand == 0:
        raise ValueError("Extracted adaptor secret is zero.")
    t_bytes = t_cand.to_bytes(32, "big")
    if not hmac.compare_digest(adaptor_point_from_secret(t_bytes), bytes.fromhex(presig.adaptor_point_hex)):
        raise ValueError("Extracted secret t does not match adaptor point T.")
    return t_bytes


def adaptor_presign_message(
    privkey: bytes,
    message: bytes,
    adaptor_point: bytes,
    *,
    aux_rand: Optional[bytes] = None,
) -> AdaptorPreSignature:
    """Create adaptor pre-signature over `SHA-256(message)` (compatible with `veritas_lite.crypto_core.verify_schnorr`)."""
    return adaptor_presign_digest(
        privkey, hashlib.sha256(bytes(message)).digest(), adaptor_point, aux_rand=aux_rand
    )


def adaptor_verify_message(pubkey_xonly: bytes, message: bytes, presig: AdaptorPreSignature) -> bool:
    """Verify adaptor pre-signature over `SHA-256(message)`."""
    return adaptor_verify_digest(pubkey_xonly, hashlib.sha256(bytes(message)).digest(), presig)


def adaptor_extract_message(
    presig: AdaptorPreSignature,
    completed_sig64: bytes,
    *,
    pubkey_xonly: bytes,
    message: bytes,
) -> bytes:
    """Extract witness secret `t` for an adaptor signature over `SHA-256(message)`."""
    return adaptor_extract(
        presig,
        completed_sig64,
        pubkey_xonly=pubkey_xonly,
        msg32=hashlib.sha256(bytes(message)).digest(),
    )
