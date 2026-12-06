# -*- coding: utf-8 -*-
"""
Veritas Protocol — Canonical BIP-32 Derivation Paths
====================================================
Jedyne źródło prawdy dla ścieżek derywacji używanych w projekcie.
Listy intów są kompatybilne z embit.bip32.HDKey.derive()
(hardened = index | 0x80000000).
"""

HARDENED = 0x80000000


def _h(index: int) -> int:
    return index | HARDENED


# BIP-86 Taproot Fidelity Bonds / L1 UTXO custody paths (konto 0', tweaked Q = P + TapTweak(P)*G).
# Ściśle zarezerwowane dla kustodii UTXO na L1 oraz Fidelity Bonds — NIGDY do podpisywania logów/manifestów AI.
BIP86_ACCOUNT = [_h(86), _h(0), _h(0)]
BIP86_RECEIVE = [_h(86), _h(0), _h(0), 0, 0]
BIP86_CHANGE = [_h(86), _h(0), _h(0), 1, 0]

# Veritas non-payment attestation / data-signing paths (raw untweaked BIP-340 Schnorr keys P, purpose 8374').
# Ściśle dla podpisów danych, manifestów i kroków Agent Flight Recorder (nigdy nie aplikować TapTweak).
VERITAS_SIGNING_PURPOSE = 8374
VERITAS_SIGNING_ACCOUNT = [_h(8374), _h(0), _h(0)]
VERITAS_SIGNING_DEFAULT = [_h(8374), _h(0), _h(0), 0, 0]
VERITAS_SIGNING_VERIFIER = [_h(8374), _h(0), _h(0), 1, 0]

# BIP-47 PayNym reusable payment codes
BIP47_PATH = [_h(47), _h(0), _h(0)]
BIP47_NOTIFY = [_h(47), _h(0), _h(0), 0, 0]

# Nostr (NIP-06: profil klucza Schnorra)
NOSTR_PATH = [_h(44), _h(1237), _h(0), 0, 0]

# BIP-48 Multi-Sig P2WSH (konto 0', script type 2' = P2WSH)
BIP48_MULTISIG_ACCOUNT = [_h(48), _h(0), _h(0), _h(2)]

# Reprezentacje tekstowe (canonical)
BIP86_ACCOUNT_STR = "m/86'/0'/0'"
BIP86_RECEIVE_STR = "m/86'/0'/0'/0/0"
BIP86_CHANGE_STR = "m/86'/0'/0'/1/0"
VERITAS_SIGNING_ACCOUNT_STR = "m/8374'/0'/0'"
VERITAS_SIGNING_STR = "m/8374'/0'/0'/0/0"
BIP47_PATH_STR = "m/47'/0'/0'"
NOSTR_STR = "m/44'/1237'/0'/0/0"
BIP48_MULTISIG_ACCOUNT_STR = "m/48'/0'/0'/2'"


def to_embit(path_str: str) -> str:
    """Konwertuje ścieżkę derywacji z notacji apostrofów (') na notację embit ('h')."""
    if not isinstance(path_str, str):
        return path_str
    return path_str.replace("'", "h")


__all__ = [
    "HARDENED",
    "BIP86_ACCOUNT", "BIP86_RECEIVE", "BIP86_CHANGE",
    "VERITAS_SIGNING_PURPOSE", "VERITAS_SIGNING_ACCOUNT",
    "VERITAS_SIGNING_DEFAULT", "VERITAS_SIGNING_VERIFIER",
    "BIP47_PATH", "BIP47_NOTIFY",
    "NOSTR_PATH",
    "BIP48_MULTISIG_ACCOUNT",
    "BIP86_ACCOUNT_STR", "BIP86_RECEIVE_STR", "BIP86_PATH_STR", "BIP86_CHANGE_STR",
    "VERITAS_SIGNING_ACCOUNT_STR", "VERITAS_SIGNING_STR",
    "BIP47_PATH_STR", "NOSTR_STR", "NOSTR_PATH_STR",
    "BIP48_MULTISIG_ACCOUNT_STR",
    "to_embit",
]

NOSTR_PATH_STR = NOSTR_STR
BIP86_PATH_STR = BIP86_RECEIVE_STR

