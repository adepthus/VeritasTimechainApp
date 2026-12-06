# -*- coding: utf-8 -*-
"""
Veritas — blokada skarbca tożsamości + hasło pod przymusem (duress)
===================================================================
Hasło skarbca chroni otwarcie Menedżera Tożsamości. Hasło pod przymusem wpisane w to samo
pole uruchamia ConfigManager.handle_duress_trigger() (decoy albo panic_wipe) i zachowuje się
dokładnie jak poprawne odblokowanie: bez komunikatu, bez wpisu w logu, tożsamości są ukryte
do końca sesji. Oba sekrety przechowywane wyłącznie jako hasze scrypt.
"""
from __future__ import annotations

import hashlib
import hmac
import os
from typing import Any, Optional

SCRYPT_N = 2 ** 14
SCRYPT_R = 8
SCRYPT_P = 1
SCRYPT_DKLEN = 32
_PREFIX = "scrypt"
_LEGACY_PBKDF2_ITERATIONS = 100_000
MIN_PASSPHRASE_LEN = 8
DURESS_ACTIONS = ("decoy", "panic_wipe")

_session = {"identities_masked": False}
_listeners: list = []


def register_duress_listener(callback) -> None:
    """Rejestruje callback wywoływany po cichu po duress (np. czyszczenie RAM okna głównego).
    Metody obiektów trzymane słabo (WeakMethod), żeby rejestr nie przedłużał życia okien."""
    import weakref
    ref = weakref.WeakMethod(callback) if hasattr(callback, "__self__") else (lambda cb=callback: cb)
    _listeners.append(ref)


def _notify_listeners() -> None:
    alive = []
    for ref in _listeners:
        cb = ref()
        if cb is None:
            continue
        alive.append(ref)
        try:
            cb()
        except Exception:
            pass
    _listeners[:] = alive


def zeroize_attrs(obj: Any, names) -> None:
    """Nadpisuje zerami bytearray i usuwa referencje do sekretów (str → "", reszta → None)."""
    for name in names:
        if not hasattr(obj, name):
            continue
        val = getattr(obj, name)
        if isinstance(val, bytearray):
            val[:] = bytes(len(val))
        for attr in ("secret", "_secret"):
            inner = getattr(val, attr, None)
            if isinstance(inner, bytearray):
                inner[:] = bytes(len(inner))
        try:
            setattr(obj, name, "" if isinstance(val, str) else None)
        except (AttributeError, TypeError):
            pass


def _scrypt(secret: str, salt: bytes, n: int, r: int, p: int) -> bytes:
    return hashlib.scrypt(secret.encode("utf-8"), salt=salt, n=n, r=r, p=p,
                          dklen=SCRYPT_DKLEN, maxmem=128 * r * n * 2)


def hash_secret(secret: str) -> str:
    """Zwraca 'scrypt$N$r$p$salt_hex$hash_hex'."""
    if not secret:
        raise ValueError("Puste hasło")
    salt = os.urandom(16)
    digest = _scrypt(secret, salt, SCRYPT_N, SCRYPT_R, SCRYPT_P)
    return f"{_PREFIX}${SCRYPT_N}${SCRYPT_R}${SCRYPT_P}${salt.hex()}${digest.hex()}"


_DUMMY_SALT = b"veritas-dummy-scrypt-16"[:16]
_DUMMY_HASH_HEX = "00" * SCRYPT_DKLEN


def _run_dummy_scrypt(secret: str) -> None:
    """Wyrównanie czasu weryfikacji, gdy hash jest pusty lub niepoprawny (eliminuje kanał czasowy)."""
    dummy = _scrypt(secret or "veritas-dummy-secret", _DUMMY_SALT, SCRYPT_N, SCRYPT_R, SCRYPT_P)
    hmac.compare_digest(dummy.hex(), _DUMMY_HASH_HEX)


def verify_secret(secret: str, stored: str, legacy_salt_hex: str = "") -> bool:
    """Stałoczasowa weryfikacja; obsługuje też starszy format PBKDF2 (osobna sól w konfiguracji).
    Przy pustym `stored` wykonuje dummy scrypt, aby nie ujawniać konfiguracji duress przez czas odpowiedzi."""
    secret_str = str(secret or "")
    if not secret_str or not stored:
        _run_dummy_scrypt(secret_str)
        return False
    try:
        if stored.startswith(_PREFIX + "$"):
            _, n, r, p, salt_hex, hash_hex = stored.split("$")
            calc = _scrypt(secret_str, bytes.fromhex(salt_hex), int(n), int(r), int(p))
            return hmac.compare_digest(calc.hex(), hash_hex)
        if legacy_salt_hex:
            calc = hashlib.pbkdf2_hmac("sha256", secret_str.encode("utf-8"), bytes.fromhex(legacy_salt_hex),
                                       _LEGACY_PBKDF2_ITERATIONS, dklen=32)
            return hmac.compare_digest(calc.hex(), stored)
    except (ValueError, TypeError):
        _run_dummy_scrypt(secret_str)
        return False
    _run_dummy_scrypt(secret_str)
    return False


def vault_lock_enabled(config: Any) -> bool:
    return bool(config is not None and config.get("vault_lock_enabled", False) and config.get("vault_lock_hash", ""))


def duress_configured(config: Any) -> bool:
    return bool(config is not None and config.get("duress_enabled", False) and config.get("duress_hash", ""))


def configure_vault(config: Any, vault_passphrase: str, duress_passphrase: str = "",
                    duress_action: str = "decoy") -> None:
    """Zapisuje hasze hasła skarbca i (opcjonalnie) hasła pod przymusem. Nigdy nie zapisuje jawnego tekstu."""
    if not vault_passphrase or len(vault_passphrase) < MIN_PASSPHRASE_LEN:
        raise ValueError(f"Hasło skarbca musi mieć co najmniej {MIN_PASSPHRASE_LEN} znaków.")
    if duress_passphrase and duress_passphrase == vault_passphrase:
        raise ValueError("Hasło pod przymusem musi różnić się od hasła skarbca.")
    if duress_passphrase and len(duress_passphrase) < MIN_PASSPHRASE_LEN:
        raise ValueError(f"Hasło pod przymusem musi mieć co najmniej {MIN_PASSPHRASE_LEN} znaków.")
    config.set("vault_lock_enabled", True)
    config.set("vault_lock_hash", hash_secret(vault_passphrase))
    if duress_passphrase:
        config.set("duress_enabled", True)
        config.set("duress_salt", "")
        config.set("duress_hash", hash_secret(duress_passphrase))
        config.set("duress_action", duress_action if duress_action in DURESS_ACTIONS else "decoy")
    else:
        config.set("duress_enabled", False)
        config.set("duress_salt", "")
        config.set("duress_hash", "")
    config.save()


def disable_vault(config: Any) -> None:
    for key, value in (("vault_lock_enabled", False), ("vault_lock_hash", ""), ("duress_enabled", False),
                       ("duress_salt", ""), ("duress_hash", "")):
        config.set(key, value)
    config.save()


def classify_passphrase(config: Any, passphrase: str) -> str:
    """'unlock' | 'duress' | 'invalid'. Oba hasze liczone zawsze (brak różnicy czasowej)."""
    is_vault = verify_secret(passphrase, str(config.get("vault_lock_hash", "") or ""))
    is_duress = verify_secret(passphrase, str(config.get("duress_hash", "") or ""),
                              str(config.get("duress_salt", "") or ""))
    if is_duress and duress_configured(config):
        return "duress"
    if is_vault and vault_lock_enabled(config):
        return "unlock"
    return "invalid"


def unlock(config: Any, passphrase: str) -> bool:
    """True dla hasła skarbca ORAZ dla hasła pod przymusem (wtedy po cichu wykonuje procedurę duress)."""
    verdict = classify_passphrase(config, passphrase)
    if verdict == "duress":
        _session["identities_masked"] = True
        try:
            config.handle_duress_trigger()
        except Exception:
            pass
        _notify_listeners()
        return True
    return verdict == "unlock"


def identities_masked() -> bool:
    return bool(_session["identities_masked"])


def reset_session() -> None:
    _session["identities_masked"] = False
