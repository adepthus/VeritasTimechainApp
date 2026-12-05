# -*- coding: utf-8 -*-
"""
Veritas Protocol — Signature Utilities (BIP-340 Schnorr only)
=============================================================
Fail-closed helpers enforcing STRICT 64-byte BIP-340 Schnorr signatures.
Any DER (ECDSA) injection attempt (70/71/72 B) is rejected with ValueError.
"""
import hashlib

try:
    import veritas_core as _vc
    _RUST_CORE_AVAILABLE = True
except ImportError:
    try:
        import os, sys
        _rust_target = os.path.join(os.path.dirname(__file__), "crates", "veritas_core", "target", "release")
        if os.path.exists(_rust_target) and _rust_target not in sys.path:
            sys.path.insert(0, _rust_target)
        import veritas_core as _vc
        _RUST_CORE_AVAILABLE = True
    except Exception:
        _vc = None
        _RUST_CORE_AVAILABLE = False

# BIP-340: podpis Schnorra ma zawsze dokładnie 64 bajty (r || s po 32 B)
SCHNORR_SIGNATURE_LENGTH = 64


def assert_schnorr_signature(signature: bytes, context: str = "") -> bytes:
    """
    Waliduje, że `signature` jest dokładnie 64-bajtową sygnaturą Schnorra.

    Fail-closed:
      - TypeError  — gdy argument nie jest bytes/bytearray
      - ValueError — gdy długość != 64 B (w tym wszelkie formaty DER 70-72 B)

    Zwraca zweryfikowane bytes (dla wygody chainowania).
    """
    if not isinstance(signature, (bytes, bytearray)):
        raise TypeError(
            f"Sygnatura musi być bytes, otrzymano {type(signature).__name__}"
        )
    signature = bytes(signature)
    if len(signature) != SCHNORR_SIGNATURE_LENGTH:
        ctx = f" (kontekst: {context})" if context else ""
        raise ValueError(
            f"Oczekiwano 64-bajtowej sygnatury Schnorra{ctx}, "
            f"otrzymano {len(signature)} B — odrzucono (possible DER/ECDSA injection)."
        )
    return signature


def _sign_digest32(privkey, digest: bytes, context: str) -> bytes:
    raw_priv = None
    if isinstance(privkey, (bytes, bytearray)) and len(privkey) == 32:
        raw_priv = bytes(privkey)
    elif hasattr(privkey, "secret"):
        raw_priv = bytes(privkey.secret)

    if _RUST_CORE_AVAILABLE and _vc is not None and hasattr(_vc, "py_sign_schnorr") and raw_priv is not None:
        try:
            sig = _vc.py_sign_schnorr(raw_priv, digest)
            return assert_schnorr_signature(sig, context=context)
        except Exception:
            pass

    # P0.9: Fallback embit gdy rdzeń Rust jest niedostępny — opakuj surowe 32 B bytes w PrivateKey
    if isinstance(privkey, (bytes, bytearray)):
        if len(privkey) != 32:
            raise ValueError(
                f"Klucz prywatny musi mieć dokładnie 32 bajty, otrzymano {len(privkey)} B"
            )
        from embit import ec as _ec
        signer = _ec.PrivateKey(bytes(privkey))
    else:
        signer = privkey

    sig = signer.schnorr_sign(digest)
    serialized = sig.serialize() if hasattr(sig, "serialize") else bytes(sig)
    return assert_schnorr_signature(serialized, context=context)


def sign_schnorr(privkey, message: bytes) -> bytes:
    """
    Podpisuje SHA-256(message) kluczem prywatnym embit (ec.PrivateKey) lub Rust k256.

    Zwraca SUROWĄ 64-bajtową sygnaturę BIP-340 (nigdy DER).
    Obecny pakiet veritas_ai_bundle_v1 podpisuje napis hex, więc to haszowanie zostaje.
    """
    if not isinstance(message, (bytes, bytearray)):
        raise TypeError("message musi być bytes")
    digest = hashlib.sha256(bytes(message)).digest()
    return _sign_digest32(privkey, digest, "sign_schnorr")


def sign_schnorr_digest(privkey, digest: bytes) -> bytes:
    """BIP-340 nad surowym skrótem 32 B. Bez drugiego SHA-256. Tego używa format v1."""
    if not isinstance(digest, (bytes, bytearray)) or len(digest) != 32:
        raise ValueError("sign_schnorr_digest wymaga surowego skrótu 32 B")
    return _sign_digest32(privkey, bytes(digest), "sign_schnorr_digest")


def verify_schnorr(pubkey, message: bytes, signature: bytes) -> bool:
    """
    Weryfikuje 64-bajtową sygnaturę BIP-340 nad SHA-256(message).

    `pubkey` może być obiektem embit.ec.PublicKey albo surowymi 32 B x-only.
    Odrzuca DER (ValueError z assert_schnorr_signature propagowany).
    """
    if not isinstance(message, (bytes, bytearray)):
        raise TypeError("message musi być bytes")
    digest = hashlib.sha256(bytes(message)).digest()
    return _verify_digest32(pubkey, digest, signature, "verify_schnorr")


def verify_schnorr_digest(pubkey, digest: bytes, signature: bytes) -> bool:
    """Weryfikuje BIP-340 nad surowym skrótem 32 B. Bez drugiego SHA-256."""
    if not isinstance(digest, (bytes, bytearray)) or len(digest) != 32:
        raise ValueError("verify_schnorr_digest wymaga surowego skrótu 32 B")
    return _verify_digest32(pubkey, bytes(digest), signature, "verify_schnorr_digest")


def _verify_digest32(pubkey, digest: bytes, signature: bytes, context: str) -> bool:
    signature = assert_schnorr_signature(signature, context=context)
    # Szybka ścieżka Rust Native SIMD / k256
    raw_pub = None
    if isinstance(pubkey, (bytes, bytearray)):
        if len(pubkey) == 32:
            raw_pub = bytes(pubkey)
        elif len(pubkey) == 33:
            raw_pub = bytes(pubkey[1:])
    elif hasattr(pubkey, "xonly"):
        raw_pub = bytes(pubkey.xonly())
    elif hasattr(pubkey, "sec"):
        sec = pubkey.sec()
        if len(sec) == 33:
            raw_pub = bytes(sec[1:])

    if _RUST_CORE_AVAILABLE and _vc is not None and hasattr(_vc, "py_verify_schnorr") and raw_pub is not None:
        try:
            return bool(_vc.py_verify_schnorr(raw_pub, digest, signature))
        except Exception:
            pass

    # Lazy-import fallback dla embit
    from embit import ec

    if isinstance(pubkey, ec.PublicKey):
        pub = pubkey
    elif isinstance(pubkey, (bytes, bytearray)):
        pub_bytes = bytes(pubkey)
        if len(pub_bytes) == 32:
            pub = ec.PublicKey.from_xonly(pub_bytes)
        elif len(pub_bytes) == 33:
            pub = ec.PublicKey.parse(pub_bytes)
        else:
            return False
    else:
        pub = pubkey
    try:
        xonly = pub.xonly() if hasattr(pub, "xonly") else bytes(pub)
        pub_obj = pub if hasattr(pub, "schnorr_verify") else ec.PublicKey.from_xonly(xonly)
        from embit import ec as _ec
        sig_obj = _ec.SchnorrSig.parse(signature)
        return bool(pub_obj.schnorr_verify(sig_obj, digest))
    except Exception:
        return False
