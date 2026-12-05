# -*- coding: utf-8 -*-
"""
Veritas BIP-47 PayNym → Taproot (bc1p) payment bridge.

Classic Samourai BIP-47 produces P2PKH. Dual-chain Veritas requires bc1p.
Nowa płatność (`derive_paynym_payment_*`, domyślnie w `resolve_destination_to_bc1p`)
daje adres, którego skalar zna odbiorca. `derive_paynym_taproot_*` to legacy-shared:
obie strony mają ten sam klucz i służy tylko odzyskowi starych środków.

Address = P2TR(xonly(priv*G)) where
  shared = ECDH(our_bip47_priv, their_payment_code_pub)
  priv   = HMAC-SHA256(b"Veritas/BIP47/P2TR/v1", shared || index_u32be) as scalar
"""
from __future__ import annotations

import hashlib
import hmac
import logging
from typing import Any, Dict, Optional, Tuple

logger = logging.getLogger(__name__)

DOMAIN = b"Veritas/BIP47/P2TR/v1"


def _payment_code_payload(payment_code: str) -> bytes:
    """Decode Base58Check PayNym / BIP47 payload (80 B canonical, tolerate 81 B quirk)."""
    from embit import base58

    raw = base58.decode_check(payment_code.strip())
    if not raw or raw[0] != 0x47:
        # rare: leading pad before 0x47
        if len(raw) >= 81 and raw[1] == 0x47:
            raw = raw[1:]
        else:
            raise ValueError("Prefix BIP47 != 0x47")
    if len(raw) == 80:
        return raw
    if len(raw) == 81 and raw[2] == 0x00 and raw[3] in (2, 3):
        # seen on some PM8… strings: extra 0x00 before compressed pubkey
        return raw[0:2] + raw[3:36] + raw[36:68] + raw[68:81][:13]
    if len(raw) == 81 and raw[-1] == 0x00:
        return raw[:80]
    raise ValueError(f"Nieprawidlowa dlugosc Payment Code ({len(raw)} B).")


def is_paynym_payment_code(text: str) -> bool:
    """80 B, bajt 0 = 0x47. Prefiks PM8 jest częsty; kody z tego drzewa
    potrafią zaczynać się inaczej i nadal są kodem płatności."""
    t = (text or "").strip()
    if len(t) < 20:
        return False
    try:
        raw = _payment_code_payload(t)
        return len(raw) == 80 and raw[0] == 0x47 and raw[2] in (2, 3)
    except Exception:
        return False


def parse_payment_code(payment_code: str) -> Tuple[bytes, bytes]:
    """Return (compressed_pubkey_33, chain_code_32)."""
    raw = _payment_code_payload(payment_code)
    if len(raw) != 80 or raw[0] != 0x47:
        raise ValueError("Nieprawidlowy BIP47 Payment Code (oczekiwano 80 B, prefix 0x47).")
    return raw[2:35], raw[35:67]


def _ecdh_shared_point_bytes(our_priv_secret: bytes, their_pub_sec: bytes) -> bytes:
    from embit import ec

    recipient_pubkey = ec.PublicKey.parse(their_pub_sec)
    raw_rec_pub = ec.secp256k1.ec_pubkey_parse(recipient_pubkey.sec())
    ec.secp256k1.ec_pubkey_tweak_mul(raw_rec_pub, our_priv_secret)
    return bytes(ec.secp256k1.ec_pubkey_serialize(raw_rec_pub))


def compute_shared_secret(our_priv_secret: bytes, their_payment_code: str) -> bytes:
    """SHA256(compressed ECDH point) — matches identity_engine.BIP47IdentityProfile."""
    their_pub, _cc = parse_payment_code(their_payment_code)
    point = _ecdh_shared_point_bytes(our_priv_secret, their_pub)
    return hashlib.sha256(point).digest()


def _scalar_from_shared(shared: bytes, index: int) -> bytes:
    idx = int(index)
    if idx < 0 or idx > 0x7FFFFFFF:
        raise ValueError("index BIP47 poza zakresem")
    material = hmac.new(DOMAIN, shared + idx.to_bytes(4, "big"), hashlib.sha256).digest()
    # Ensure valid secp256k1 scalar (non-zero, < n) — simple retry with counter
    from embit import ec

    n = ec.secp256k1.ORDER if hasattr(ec.secp256k1, "ORDER") else None
    candidate = material
    for c in range(16):
        if int.from_bytes(candidate, "big") == 0:
            candidate = hashlib.sha256(candidate + bytes([c])).digest()
            continue
        try:
            # PrivateKey will validate
            _ = ec.PrivateKey(candidate)
            return candidate
        except Exception:
            candidate = hashlib.sha256(candidate + bytes([c])).digest()
    raise ValueError("Nie udalo sie wyprowadzic skalarnego klucza PayNym→Taproot.")


def derive_paynym_taproot_privkey(our_priv_secret: bytes, their_payment_code: str, index: int = 0):
    """Wspólny skalar v1. Alice(pcB) i Bob(pcA) dostają ten sam klucz.

    Zostawione bez zmiany matematyki, żeby dało się wydać środki z adresów
    policzonych przed rozdzieleniem płatności do odbiorcy.
    """
    from embit import ec

    logger.warning(
        "legacy-shared: derive_paynym_taproot_privkey index=%s — wspólny skalar, tylko odzysk",
        index,
    )
    shared = compute_shared_secret(our_priv_secret, their_payment_code)
    return ec.PrivateKey(_scalar_from_shared(shared, index))


def legacy_shared_privkey(our_priv_secret: bytes, their_payment_code: str, index: int = 0):
    """Jawna nazwa wspólnego skalara v1."""
    return derive_paynym_taproot_privkey(our_priv_secret, their_payment_code, index)


_NETWORK_ALIASES = {
    "main": "main",
    "mainnet": "main",
    "bitcoin": "main",
    "test": "test",
    "testnet": "test",
    "signet": "signet",
    "regtest": "regtest",
}


def _network_key(network: str) -> str:
    key = _NETWORK_ALIASES.get(str(network or "").strip().lower())
    if not key:
        raise ValueError(f"Nieznana sieć: {network!r}")
    return key


def _p2tr_address(pub, network: str = "main") -> str:
    """Adres P2TR wewnętrznego klucza. Nieznana sieć rzuca wyjątek.

    Do wydania służy priv.taproot_tweak(b\"\"), nie sam skalar wewnętrzny.
    """
    from embit.networks import NETWORKS
    from embit.script import p2tr

    key = _network_key(network)
    return p2tr(pub).address(NETWORKS[key])


def derive_paynym_taproot_address(
    our_priv_secret: bytes,
    their_payment_code: str,
    index: int = 0,
    network: str = "main",
) -> str:
    """Adres wspólny v1. Skalar bez zmian.

    Wcześniej network=\"test\" i tak zwracał bc1p (mainnet): gałąź testnet
    nic nie robiła. Adres skopiowany wtedy jest adresem mainnet. Nowe
    wywołanie z network=\"test\" zwraca tb1p dla tego samego klucza.
    """
    priv = derive_paynym_taproot_privkey(our_priv_secret, their_payment_code, index)
    return _p2tr_address(priv.get_public_key(), network)


def legacy_shared_address(
    our_priv_secret: bytes,
    their_payment_code: str,
    index: int = 0,
    network: str = "main",
) -> str:
    """Odzyskanie środków wysłanych na adres wspólny v1."""
    return derive_paynym_taproot_address(
        our_priv_secret, their_payment_code, index=index, network=network
    )


def _shared_x(our_priv_secret: bytes, their_pub_sec: bytes) -> bytes:
    point = _ecdh_shared_point_bytes(our_priv_secret, their_pub_sec)
    if len(point) < 33:
        raise ValueError("ECDH nie zwrócił punktu")
    return point[1:33]


def _payment_tweak(chain_code: bytes, shared_x: bytes, index: int) -> bytes:
    """BIP-47: pierwsze 32 B HMAC-SHA512(chain_code, Sx || index)."""
    idx = int(index)
    if idx < 0 or idx > 0x7FFFFFFF:
        raise ValueError("index BIP47 poza zakresem")
    if len(chain_code) != 32 or len(shared_x) != 32:
        raise ValueError("chain code albo Sx nie ma 32 bajtów")
    tweak = hmac.new(chain_code, shared_x + idx.to_bytes(4, "big"), hashlib.sha512).digest()[:32]
    from embit import ec

    if not ec.secp256k1.ec_seckey_verify(tweak):
        raise ValueError("Przesunięcie BIP-47 nie jest poprawnym skalarem")
    return tweak


def _pubkey_add(pub_sec: bytes, tweak: bytes):
    from embit import ec

    raw = ec.secp256k1.ec_pubkey_parse(pub_sec)
    added = ec.secp256k1.ec_pubkey_add(raw, tweak)
    sec = ec.secp256k1.ec_pubkey_serialize(added)
    return ec.PublicKey.parse(sec)


_SECP_N = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEBAAEDCE6AF48A03BBFD25E8CD0364141


def derive_paynym_payment_privkey(
    recipient_priv_secret: bytes,
    sender_payment_code: str,
    recipient_payment_code: str,
    index: int = 0,
):
    """Klucz wydania odbiorcy: d = b + HMAC(cB, Sx || i). Nadawca go nie zna."""
    from embit import ec

    sender_pub, _sender_cc = parse_payment_code(sender_payment_code)
    _recip_pub, recip_cc = parse_payment_code(recipient_payment_code)
    tweak = _payment_tweak(recip_cc, _shared_x(recipient_priv_secret, sender_pub), index)
    scalar = (int.from_bytes(recipient_priv_secret, "big") + int.from_bytes(tweak, "big")) % _SECP_N
    if scalar == 0:
        raise ValueError("Skalar płatności wyszedł zerowy")
    return ec.PrivateKey(scalar.to_bytes(32, "big"))


def derive_paynym_payment_address(
    sender_priv_secret: bytes,
    recipient_payment_code: str,
    index: int = 0,
    network: str = "main",
) -> str:
    """Adres, który nadawca liczy z samego kodu odbiorcy. Wydanie: taproot_tweak(b\"\")."""
    recip_pub, recip_cc = parse_payment_code(recipient_payment_code)
    tweak = _payment_tweak(recip_cc, _shared_x(sender_priv_secret, recip_pub), index)
    pub = _pubkey_add(recip_pub, tweak)
    return _p2tr_address(pub, network)


def payment_tweaked_privkey(
    recipient_priv_secret: bytes,
    sender_payment_code: str,
    recipient_payment_code: str,
    index: int = 0,
):
    """Klucz po taproot_tweak(b\"\") — tym wydaje się płatność do odbiorcy."""
    priv = derive_paynym_payment_privkey(
        recipient_priv_secret, sender_payment_code, recipient_payment_code, index
    )
    return priv.taproot_tweak(b"")


def resolve_destination_to_bc1p(
    destination: str,
    *,
    our_bip47_priv_secret: Optional[bytes] = None,
    index: int = 0,
    network: str = "main",
    payment_scheme: str = "payment",
) -> Dict[str, Any]:
    """
    Accept bc1p… or PM8… → resolved Taproot address for dual-chain preflight.

    For PayNym, our_bip47_priv_secret is required (Alice's m/47'/0'/0' secret).
    """
    dest = (destination or "").strip()
    if not dest:
        return {"ok": False, "address": "", "kind": "empty", "error": "Pusty adres / PayNym."}

    low = dest.lower()
    if low.startswith("bc1p") or low.startswith("tb1p"):
        try:
            from dual_chain_wallet import validate_bech32m_taproot_address

            ok, msg = validate_bech32m_taproot_address(dest)
        except Exception:
            ok, msg = True, "OK"
        return {
            "ok": bool(ok),
            "address": dest if ok else "",
            "kind": "bc1p",
            "error": None if ok else msg,
            "index": None,
            "paynym": None,
        }

    if is_paynym_payment_code(dest):
        if not our_bip47_priv_secret:
            return {
                "ok": False,
                "address": "",
                "kind": "paynym",
                "error": "PayNym wymaga lokalnego klucza BIP-47 (zaladuj tozsamosc z seeda / HWI path).",
                "index": index,
                "paynym": dest,
            }
        try:
            if payment_scheme == "legacy-shared":
                addr = legacy_shared_address(
                    our_bip47_priv_secret, dest, index=index, network=network
                )
                note = "Adres wspólny v1 — odzyskanie środków. Obie strony znają skalar."
                scheme = "legacy-shared"
            else:
                addr = derive_paynym_payment_address(
                    our_bip47_priv_secret, dest, index=index, network=network
                )
                note = "Płatność do odbiorcy (BIP-47). Nadawca nie zna klucza wydania."
                scheme = "payment"
            return {
                "ok": True,
                "address": addr,
                "kind": "paynym",
                "error": None,
                "index": index,
                "paynym": dest,
                "scheme": scheme,
                "note": note,
            }
        except Exception as e:
            logger.exception("PayNym resolve failed")
            return {
                "ok": False,
                "address": "",
                "kind": "paynym",
                "error": str(e),
                "index": index,
                "paynym": dest,
            }

    return {
        "ok": False,
        "address": "",
        "kind": "unknown",
        "error": "Oczekiwano bc1p… albo kodu PayNym PM8…",
        "index": None,
        "paynym": None,
    }


def bip47_priv_secret_from_identity(identity) -> Optional[bytes]:
    """Extract m/47'/0'/0' secret from CryptographicIdentity / BIP47IdentityProfile."""
    try:
        bip47 = getattr(identity, "bip47", None) or identity
        priv = getattr(bip47, "privkey", None)
        if priv is None:
            return None
        return bytes(priv.secret)
    except Exception:
        return None
