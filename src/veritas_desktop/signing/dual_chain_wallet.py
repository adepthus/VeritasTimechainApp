# -*- coding: utf-8 -*-
"""
Veritas Dual-Chain Intent Wallet — engine (foolproof preflight)
================================================================
Intent-first model (nie wybór forka):
  RECEIVE | MONEY | NOTARY | PROTECT | FINAL (Ostatnia Wersja / Dual-Rail Finality)

Aksjomat: brak mandatory replay protection (zwykły BIP-341).
PROTECT = opt-in SIGHASH_UNIFIED (bit 0x20; typ podpisu 0x21 = ALL|UNIFIED) — odcięcie od SHA256d.
FINAL   = Ostatnia Wersja (Dual-Rail Finality): wspólny klucz BIP-86 (m/86'/0'/0'),
          dwa osobne wyjścia UTXO po rozdziale i równoległa opłata na obu szynach
          (NOTARY 0x00 z OP_RETURN ≤ 83 B na BTC + PROTECT 0x21 z datacarrier=0 na XBT,
           opcjonalnie z cichym zobowiązaniem Taproot XBT-P2C-v1: 0 B danych on-chain).
"""
from __future__ import annotations

import enum
import logging
import re
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Sequence, Tuple, Union

PROTECT_CONFIRM_WORD_DEFAULT = "CHRONIE"
FINAL_CONFIRM_WORD_DEFAULT = "OSTATNIA"
FINAL_CONFIRM_WORDS_ACCEPTED = ("OSTATNIA", "FINAL")
# Jedno źródło prawdy dla sighash (Knots PR #357 / doc/unified-sighash.md):
# 0x20 to flaga UNIFIED, 0x21 = SIGHASH_ALL | UNIFIED to typ, którym podpisuje portfel Knots.
SIGHASH_DEFAULT = 0x00
SIGHASH_ALL = 0x01
SIGHASH_UNIFIED_BIT = 0x20
SIGHASH_UNIFIED_ALL = SIGHASH_ALL | SIGHASH_UNIFIED_BIT
MAX_OP_RETURN_BYTES = 80
MAX_OP_RETURN_SCRIPT_BYTES = 83
P2TR_DUST_LIMIT_SATS = 330
CANONICAL_BIP86_ACCOUNT_PATH = "m/86'/0'/0'"

# Official BIP-86 test vector address (for UI demos / empty identity fallback checks)
_BC1P_RE = re.compile(r"^(bc|tb)1p[a-z0-9]{58,87}$", re.IGNORECASE)


class DualChainIntent(enum.Enum):
    RECEIVE = "receive"
    MONEY = "money"
    NOTARY = "notary"
    PROTECT = "protect"
    FINAL = "final"


# Alias dla kompatybilności z konwencją WalletIntent.FINAL
WalletIntent = DualChainIntent


class SighashMode(enum.Enum):
    DEFAULT = "sighash_default"       # BIP-341 0x00 — dual-rail OK
    UNIFIED = "sighash_unified"       # Knots opt-in, typ 0x21 (ALL|0x20) — Protect only
    DUAL_FINAL = "sighash_dual_final"  # Final: BTC NOTARY (0x00) + XBT PROTECT (0x21)


class RailTarget(enum.Enum):
    BOTH = "both"                         # Money: A+B (wspólna historia sprzed podziału)
    CORE_ONLY = "core"                    # Notary: B only
    BLAKE2B_ONLY = "blake2b"              # Protect: A preferred
    DUAL_INDEPENDENT = "dual_independent"  # Final: osobne UTXO po rozdziale na A i B równolegle
    NONE = "none"                         # Receive


@dataclass
class ChecklistItem:
    key: str
    label: str
    ok: bool
    detail: str = ""


@dataclass
class PreflightReport:
    intent: DualChainIntent
    ok: bool
    items: List[ChecklistItem] = field(default_factory=list)
    rail_target: RailTarget = RailTarget.NONE
    sighash: SighashMode = SighashMode.DEFAULT
    errors: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)

    def blocking_errors(self) -> List[str]:
        return [i.detail or i.label for i in self.items if not i.ok] + list(self.errors)


@dataclass
class RailStatus:
    name: str  # "blake2b" | "core"
    label: str
    tip_height: Optional[int] = None
    tip_hash: str = ""
    state: str = "OFFLINE"  # OK | DESYNC | OFFLINE
    detail: str = ""


def validate_bech32m_taproot_address(address: str) -> Tuple[bool, str]:
    """
    Walidacja adresu odbiorcy: tylko Taproot Bech32m (bc1p… / tb1p…).
    Odrzuca bc1q (segwit v0) — foolproof pod BIP-86.
    """
    addr = (address or "").strip()
    if not addr:
        return False, "Brak adresu."
    low = addr.lower()
    if low.startswith("bc1q") or low.startswith("tb1q"):
        return False, "To adres SegWit v0 (bc1q). Wymagany Taproot BIP-86: bc1p…"
    if low.startswith("1") or low.startswith("3"):
        return False, "Legacy / P2SH niedozwolone. Użyj bc1p… (Taproot)."
    if not (low.startswith("bc1p") or low.startswith("tb1p")):
        return False, "Nieprawidłowy prefiks. Oczekiwano bc1p… (Bech32m Taproot)."

    # Próba dekodowania embit (jeśli dostępne)
    try:
        from embit import bech32
        decoded_tuple = bech32.bech32_decode(low)
        if not decoded_tuple or decoded_tuple[1] is None:
            return False, "Bech32m: nie udało się zdekodować adresu."
        # embit returns (encoding, hrp, data) — NOT (hrp, data, spec)
        spec, hrp, data = decoded_tuple
        if hrp not in ("bc", "tb"):
            return False, "Bech32m: nie udało się zdekodować adresu."
        enc = getattr(bech32, "Encoding", None)
        if enc is not None and spec != enc.BECH32M:
            return False, "Adres nie jest Bech32m (wymagane dla Taproot)."
        if not data or data[0] != 1:
            return False, "To nie jest witness v1 (Taproot)."
        decoded = bytes(bech32.convertbits(data[1:], 5, 8, False) or [])
        if len(decoded) != 32:
            return False, "Nieprawidłowa długość klucza x-only (oczekiwano 32 B)."
        return True, "OK — Taproot Bech32m (bc1p)."
    except ImportError:
        if not _BC1P_RE.match(low):
            return False, "Format bc1p wygląda nieprawidłowo (brak embit do pełnej weryfikacji)."
        return True, "OK — format bc1p (walidacja skrócona, zainstaluj embit)."
    except Exception as e:
        return False, f"Błąd walidacji adresu: {e}"


def intent_rail_and_sighash(intent: DualChainIntent) -> Tuple[RailTarget, SighashMode]:
    if intent == DualChainIntent.MONEY:
        return RailTarget.BOTH, SighashMode.DEFAULT
    if intent == DualChainIntent.NOTARY:
        return RailTarget.CORE_ONLY, SighashMode.DEFAULT
    if intent == DualChainIntent.PROTECT:
        return RailTarget.BLAKE2B_ONLY, SighashMode.UNIFIED
    if intent == DualChainIntent.FINAL:
        return RailTarget.DUAL_INDEPENDENT, SighashMode.DUAL_FINAL
    return RailTarget.NONE, SighashMode.DEFAULT


def _extract_utxo_info(u: Any) -> Tuple[str, int, str, bool]:
    """Zwraca (outpoint 'txid:vout', amount_sats, address, spendable) z UtxoCoin lub dict."""
    if u is None:
        return "", 0, "", False
    if isinstance(u, dict):
        txid = str(u.get("txid") or u.get("tx_hash") or "").strip().lower()
        vout = int(u.get("vout") if "vout" in u else u.get("tx_pos", -1))
        amt = int(u.get("amount_sats") if "amount_sats" in u else u.get("value") or u.get("sats") or 0)
        addr = str(u.get("address") or "").strip()
        spendable = bool(u.get("spendable", True))
    else:
        txid = str(getattr(u, "txid", "") or "").strip().lower()
        vout = int(getattr(u, "vout", -1))
        amt = int(getattr(u, "amount_sats", 0) or 0)
        addr = str(getattr(u, "address", "") or "").strip()
        spendable = bool(getattr(u, "spendable", True))
    outpoint = f"{txid}:{vout}" if (txid and vout >= 0) else ""
    return outpoint, amt, addr, spendable


def _normalize_utxo_seq(utxos: Any) -> List[Tuple[str, int, str, bool]]:
    if utxos is None:
        return []
    if isinstance(utxos, (list, tuple, set)):
        seq = list(utxos)
    else:
        seq = [utxos]
    return [_extract_utxo_info(x) for x in seq if x is not None]


def _resolve_xbt_kw(xbt_val: Any, xtb_val: Any, default: Any, name: str) -> Any:
    """Resolve canonical `xbt` parameter with fail-closed legacy `xtb` alias."""
    has_xbt = xbt_val is not None
    has_xtb = xtb_val is not None
    if has_xbt and has_xtb:
        if xbt_val != xtb_val:
            raise ValueError(f"Conflicting canonical {name} (XBT) and legacy XTB parameter")
        return xbt_val
    if has_xbt:
        return xbt_val
    if has_xtb:
        return xtb_val
    return default


def preflight_final_version(
    *,
    address: str = "",
    btc_address: str = "",
    xbt_address: Optional[str] = None,
    xtb_address: Optional[str] = None,
    derivation_path: str = CANONICAL_BIP86_ACCOUNT_PATH,
    op_return_payload: Union[str, bytes] = "",
    fee_btc_sats: int = 500,
    fee_xbt_sats: Optional[int] = None,
    fee_xtb_sats: Optional[int] = None,
    protect_amount_sats: int = 0,
    utxos_btc: Any = None,
    utxos_xbt: Any = None,
    utxos_xtb: Any = None,
    utxo_btc: Any = None,
    utxo_xbt: Any = None,
    utxo_xtb: Any = None,
    balance_btc_sats: Optional[int] = None,
    balance_xbt_sats: Optional[int] = None,
    balance_xtb_sats: Optional[int] = None,
    confirm_word: str = "",
    expected_confirm_word: str = "",
    xbt_op_return_payload: Optional[Union[str, bytes]] = None,
    xtb_op_return_payload: Optional[Union[str, bytes]] = None,
    soft_sign_enabled: bool = False,
    soft_sign_ack: bool = False,
    tip_a: Optional[int] = None,
    tip_b: Optional[int] = None,
) -> PreflightReport:
    """
    Preflight dla intencji „Ostatnia Wersja” (Dual-Rail Finality / WalletIntent.FINAL).

    Wymusza:
      1) wspólny klucz Taproot BIP-86 (m/86'/0'/0') i ten sam adres bc1p… na obu szynach,
      2) posiadanie dwóch osobnych, po-podziałowych (post-split) UTXO / sald:
         - na BTC (L1-B): pokrycie opłaty transakcji NOTARY (OP_RETURN 1..80 B / ≤ 83 B skryptu, SIGHASH_DEFAULT 0x00),
         - na XBT (L1-A): pokrycie równoległej transakcji PROTECT (SIGHASH_UNIFIED_ALL 0x21, datacarrier=0 — bez OP_RETURN;
           opcjonalne zobowiązanie Taproot XBT-P2C-v1 daje 0 B danych on-chain),
      3) brak współdzielenia tego samego outpointu (txid:vout) między transakcją BTC i XBT,
      4) potwierdzenie słowa-klucza (OSTATNIA / FINAL) oraz poprawny ładunek notarialny 1..80 B.
    """
    eff_xbt_addr_arg = _resolve_xbt_kw(xbt_address, xtb_address, "", "address")
    eff_fee_xbt = _resolve_xbt_kw(fee_xbt_sats, fee_xtb_sats, 500, "fee_sats")
    eff_utxos_xbt = _resolve_xbt_kw(utxos_xbt, utxos_xtb, None, "utxos")
    eff_utxo_xbt = _resolve_xbt_kw(utxo_xbt, utxo_xtb, None, "utxo")
    eff_balance_xbt = _resolve_xbt_kw(balance_xbt_sats, balance_xtb_sats, None, "balance_sats")
    eff_xbt_op_return = _resolve_xbt_kw(xbt_op_return_payload, xtb_op_return_payload, "", "op_return_payload")

    rail, sighash = intent_rail_and_sighash(DualChainIntent.FINAL)
    items: List[ChecklistItem] = []
    warnings: List[str] = []
    errors: List[str] = []

    # 1) Tożsamość BIP-86 (m/86'/0'/0') i ten sam adres Taproot bc1p…
    eff_btc_addr = (btc_address or address or "").strip()
    eff_xbt_addr = (eff_xbt_addr_arg or address or "").strip()

    norm_btc = _normalize_utxo_seq(utxos_btc if utxos_btc is not None else utxo_btc)
    norm_xbt = _normalize_utxo_seq(eff_utxos_xbt if eff_utxos_xbt is not None else eff_utxo_xbt)

    if not eff_btc_addr:
        for _, _, a, _ in norm_btc:
            if a:
                eff_btc_addr = a
                break
    if not eff_xbt_addr:
        for _, _, a, _ in norm_xbt:
            if a:
                eff_xbt_addr = a
                break
    if not eff_btc_addr and eff_xbt_addr:
        eff_btc_addr = eff_xbt_addr
    if not eff_xbt_addr and eff_btc_addr:
        eff_xbt_addr = eff_btc_addr

    path_norm = (derivation_path or CANONICAL_BIP86_ACCOUNT_PATH).strip()
    path_ok = path_norm.startswith("m/86'/0'/0'")
    if eff_btc_addr:
        addr_ok_b, addr_msg_b = validate_bech32m_taproot_address(eff_btc_addr)
    else:
        addr_ok_b, addr_msg_b = False, "Brak adresu BIP-86 (bc1p…) dla szyny BTC (L1-B)."
    if eff_xbt_addr:
        addr_ok_a, addr_msg_a = validate_bech32m_taproot_address(eff_xbt_addr)
    else:
        addr_ok_a, addr_msg_a = False, "Brak adresu BIP-86 (bc1p…) dla szyny XBT (L1-A)."
    same_key = bool(eff_btc_addr and eff_xbt_addr and eff_btc_addr.lower() == eff_xbt_addr.lower())

    # Sprawdź też, czy UTXO nie niosą różnych adresów
    utxo_addrs_b = {a.lower() for _, _, a, _ in norm_btc if a}
    utxo_addrs_a = {a.lower() for _, _, a, _ in norm_xbt if a}
    if utxo_addrs_b and utxo_addrs_a and utxo_addrs_b != utxo_addrs_a:
        same_key = False

    identity_ok = bool(path_ok and addr_ok_b and addr_ok_a and same_key)
    if not path_ok:
        id_detail = f"Wymagana ścieżka BIP-86 ({CANONICAL_BIP86_ACCOUNT_PATH}), podano: {path_norm}"
        errors.append(id_detail)
    elif not (addr_ok_b and addr_ok_a):
        id_detail = addr_msg_b if not addr_ok_b else addr_msg_a
        errors.append(id_detail)
    elif not same_key:
        id_detail = "Niezgodność klucza/adresu między szyną BTC (L1-B) a szyną XBT (L1-A)."
        errors.append(id_detail)
    else:
        id_detail = f"Wspólny klucz {CANONICAL_BIP86_ACCOUNT_PATH} ({eff_btc_addr[:18] + '…'})"
    items.append(ChecklistItem("bip86_same_key", "Wspólny klucz Taproot BIP-86 (m/86'/0'/0')", identity_ok, id_detail))

    # 2) Salda i osobne po-podziałowe UTXO na obu szynach
    spendable_btc = [(op, amt, a) for op, amt, a, sp in norm_btc if sp and amt > 0]
    spendable_xbt = [(op, amt, a) for op, amt, a, sp in norm_xbt if sp and amt > 0]

    total_btc = sum(amt for _, amt, _ in spendable_btc) if norm_btc else int(balance_btc_sats or 0)
    total_xbt = sum(amt for _, amt, _ in spendable_xbt) if norm_xbt else int(eff_balance_xbt or 0)

    req_btc = int(fee_btc_sats)
    req_xbt = int(eff_fee_xbt) + max(0, int(protect_amount_sats))

    btc_fee_ok = req_btc > 0 and total_btc >= req_btc
    xbt_fee_ok = req_xbt > 0 and total_xbt >= req_xbt

    items.append(
        ChecklistItem(
            "btc_notary_balance",
            "Saldo BTC (L1-B) na opłatę NOTARY (0x00)",
            btc_fee_ok,
            f"Dostępne {total_btc} sats ≥ fee {req_btc} sats"
            if btc_fee_ok
            else f"Brak wystarczającego salda BTC: dostępne {total_btc} sats, wymagane ≥ {max(1, req_btc)} sats.",
        )
    )
    if not btc_fee_ok:
        errors.append("Brak aktywnego salda na szynie BTC (L1-B) do opłacenia transakcji NOTARY.")

    items.append(
        ChecklistItem(
            "xbt_protect_balance",
            "Saldo XBT (L1-A) na równoległe PROTECT (0x21)",
            xbt_fee_ok,
            f"Dostępne {total_xbt} sats ≥ wymagane {req_xbt} sats"
            if xbt_fee_ok
            else f"Brak wystarczającego salda XBT: dostępne {total_xbt} sats, wymagane ≥ {max(1, req_xbt)} sats.",
        )
    )
    if not xbt_fee_ok:
        errors.append("Brak aktywnego salda na szynie XBT (L1-A) do opłacenia transakcji PROTECT.")

    # Weryfikacja rozdzielności UTXO po podziale (post-split outpoint independence)
    outpoints_btc = {op for op, _, _ in spendable_btc if op}
    outpoints_xbt = {op for op, _, _ in spendable_xbt if op}
    shared_outpoints = outpoints_btc & outpoints_xbt
    distinct_utxos_ok = True
    if outpoints_btc and outpoints_xbt:
        # Jeśli zbiory wejść są identyczne lub dzielą ten sam outpoint bez alternatywnych wyjść po rozdziale
        if shared_outpoints and (outpoints_btc == outpoints_xbt or len(outpoints_btc - outpoints_xbt) == 0 or len(outpoints_xbt - outpoints_btc) == 0):
            distinct_utxos_ok = False
        elif shared_outpoints:
            distinct_utxos_ok = False

    items.append(
        ChecklistItem(
            "post_split_utxo",
            "Osobne wyjścia UTXO po rozdziale (L1-A ≠ L1-B)",
            distinct_utxos_ok,
            "OK — niezależne outpointy po rozdziale."
            if distinct_utxos_ok
            else f"Wspólny outpoint ({', '.join(sorted(shared_outpoints))}) — Ostatnia Wersja wymaga dwóch osobnych wyjść po rozdziale.",
        )
    )
    if not distinct_utxos_ok:
        errors.append("UTXO na BTC i XBT mają ten sam txid:vout — wymagane są osobne wyjścia po rozdziale.")

    # 3) Polityka OP_RETURN: 1..80 B na BTC (skrypt ≤ 83 B) oraz datacarrier=0 (brak OP_RETURN) na XBT
    if isinstance(op_return_payload, bytes):
        payload_bytes = op_return_payload
    else:
        payload_bytes = (op_return_payload or "").strip().encode("utf-8")

    if isinstance(eff_xbt_op_return, bytes):
        xbt_payload_bytes = eff_xbt_op_return
    else:
        xbt_payload_bytes = (eff_xbt_op_return or "").strip().encode("utf-8")

    opr_ok = 0 < len(payload_bytes) <= MAX_OP_RETURN_BYTES
    if not payload_bytes:
        items.append(ChecklistItem("op_return", "Ładunek notarialny OP_RETURN na BTC (1..80 B)", False, "Brak ładunku OP_RETURN dla Ostatniej Wersji."))
        errors.append("Ostatnia Wersja wymaga ładunku OP_RETURN (1..80 B) na szynie BTC.")
    elif len(payload_bytes) > MAX_OP_RETURN_BYTES:
        items.append(
            ChecklistItem(
                "op_return",
                f"OP_RETURN ≤ {MAX_OP_RETURN_BYTES} B (skrypt ≤ {MAX_OP_RETURN_SCRIPT_BYTES} B)",
                False,
                f"Payload ma {len(payload_bytes)} B — przekracza limit {MAX_OP_RETURN_BYTES} B.",
            )
        )
        errors.append(f"Payload OP_RETURN za duży ({len(payload_bytes)} B > {MAX_OP_RETURN_BYTES} B).")
    else:
        script_len = len(payload_bytes) + (3 if len(payload_bytes) >= 76 else 2)
        items.append(
            ChecklistItem(
                "op_return",
                "OP_RETURN na BTC (SIGHASH_DEFAULT 0x00)",
                True,
                f"{len(payload_bytes)} B danych ({script_len} B skryptu ≤ {MAX_OP_RETURN_SCRIPT_BYTES} B).",
            )
        )

    xbt_clean = len(xbt_payload_bytes) == 0
    items.append(
        ChecklistItem(
            "xbt_datacarrier_zero",
            "XBT PROTECT: datacarrier=0 (brak OP_RETURN, SIGHASH_UNIFIED 0x21)",
            xbt_clean,
            "OK — czysty dowód kosztu na szynie pieniądza (0 B danych on-chain; P2C przez Taproot tweak)."
            if xbt_clean
            else "Szyna XBT (L1-A) wymusza datacarrier=0 — OP_RETURN na XBT zabroniony.",
        )
    )
    if not xbt_clean:
        errors.append("Transakcja XBT PROTECT nie może zawierać OP_RETURN (datacarrier=0).")

    # 4) Słowo potwierdzające (OSTATNIA / FINAL)
    word_norm = (confirm_word or "").strip().upper()
    if expected_confirm_word:
        word_ok = word_norm == expected_confirm_word.strip().upper()
        expected_label = expected_confirm_word.strip().upper()
    else:
        word_ok = word_norm in FINAL_CONFIRM_WORDS_ACCEPTED
        expected_label = f"{FINAL_CONFIRM_WORD_DEFAULT} / FINAL"

    items.append(
        ChecklistItem(
            "final_confirm_word",
            f"Potwierdzenie rytuału Ostatniej Wersji ({expected_label})",
            word_ok,
            "OK — Dual-Rail Finality odblokowane."
            if word_ok
            else f"Wpisz {expected_label}, aby potwierdzić równoległe opłacenie obu szyn.",
        )
    )
    if not word_ok:
        errors.append(f"Brak słowa potwierdzającego Ostatnią Wersję ({expected_label}).")

    # 5) Soft-sign gate
    if soft_sign_enabled:
        warnings.append("Tryb laboratoryjny: seed w RAM — niezalecane na co dzień.")
        if soft_sign_ack:
            items.append(ChecklistItem("soft_sign", "Soft-sign lab — ryzyko potwierdzone", True, "Seed w RAM. HWI/PSBT nadal zalecane."))
        else:
            items.append(ChecklistItem("soft_sign", "Soft-sign włączony — brak potwierdzenia ryzyka", False, "Zaznacz potwierdzenie lab albo wyłącz soft-sign (HWI)."))
            errors.append("Soft-sign bez potwierdzenia ryzyka — preflight zablokowany.")

    # 6) Opcjonalna telemetria tipów
    if tip_a is not None or tip_b is not None:
        items.append(
            ChecklistItem(
                "tips",
                "Tipy A/B",
                True,
                f"A=#{tip_a if tip_a is not None else '—'} · B=#{tip_b if tip_b is not None else '—'}",
            )
        )

    ok = all(i.ok for i in items) and not errors
    return PreflightReport(
        intent=DualChainIntent.FINAL,
        ok=ok,
        items=items,
        rail_target=rail,
        sighash=sighash,
        errors=errors,
        warnings=warnings,
    )


@dataclass
class IntentPreflightRequest:
    """Obiekt żądania preflight dla wszystkich 5 intencji Intent Desk (w tym FINAL)."""
    intent: DualChainIntent
    address: str = ""
    btc_address: str = ""
    xbt_address: Optional[str] = None
    xtb_address: Optional[str] = None
    derivation_path: str = CANONICAL_BIP86_ACCOUNT_PATH
    amount_sats: int = 0
    fee_sats: int = 500
    fee_btc_sats: Optional[int] = None
    fee_xbt_sats: Optional[int] = None
    fee_xtb_sats: Optional[int] = None
    op_return_payload: Union[str, bytes] = ""
    xbt_op_return_payload: Optional[Union[str, bytes]] = None
    xtb_op_return_payload: Optional[Union[str, bytes]] = None
    replay_ack: bool = False
    protect_confirm_word: str = ""
    final_confirm_word: str = ""
    expected_protect_word: str = PROTECT_CONFIRM_WORD_DEFAULT
    expected_final_word: str = ""
    utxos_btc: Any = None
    utxos_xbt: Any = None
    utxos_xtb: Any = None
    balance_btc_sats: Optional[int] = None
    balance_xbt_sats: Optional[int] = None
    balance_xtb_sats: Optional[int] = None
    soft_sign_enabled: bool = False
    soft_sign_ack: bool = False
    tip_a: Optional[int] = None
    tip_b: Optional[int] = None
    allow_desync: bool = False


def validate_intent_preflight(req: IntentPreflightRequest) -> PreflightReport:
    """Uniwersalny dyspozytor preflight dla IntentPreflightRequest."""
    if req.intent == DualChainIntent.FINAL:
        eff_fee_xbt = _resolve_xbt_kw(req.fee_xbt_sats, req.fee_xtb_sats, req.fee_sats, "fee_sats")
        return preflight_final_version(
            address=req.address,
            btc_address=req.btc_address,
            xbt_address=req.xbt_address,
            xtb_address=req.xtb_address,
            derivation_path=req.derivation_path,
            op_return_payload=req.op_return_payload,
            xbt_op_return_payload=req.xbt_op_return_payload,
            xtb_op_return_payload=req.xtb_op_return_payload,
            fee_btc_sats=req.fee_btc_sats if req.fee_btc_sats is not None else req.fee_sats,
            fee_xbt_sats=eff_fee_xbt,
            protect_amount_sats=req.amount_sats,
            utxos_btc=req.utxos_btc,
            utxos_xbt=req.utxos_xbt,
            utxos_xtb=req.utxos_xtb,
            balance_btc_sats=req.balance_btc_sats,
            balance_xbt_sats=req.balance_xbt_sats,
            balance_xtb_sats=req.balance_xtb_sats,
            confirm_word=req.final_confirm_word or req.protect_confirm_word,
            expected_confirm_word=req.expected_final_word,
            soft_sign_enabled=req.soft_sign_enabled,
            soft_sign_ack=req.soft_sign_ack,
            tip_a=req.tip_a,
            tip_b=req.tip_b,
        )
    return run_preflight(
        req.intent,
        address=req.address,
        amount_sats=req.amount_sats,
        fee_sats=req.fee_sats,
        op_return_payload=req.op_return_payload.decode("utf-8", errors="replace")
        if isinstance(req.op_return_payload, bytes)
        else req.op_return_payload,
        replay_ack=req.replay_ack,
        protect_confirm_word=req.protect_confirm_word,
        expected_protect_word=req.expected_protect_word,
        soft_sign_enabled=req.soft_sign_enabled,
        soft_sign_ack=req.soft_sign_ack,
        tip_a=req.tip_a,
        tip_b=req.tip_b,
        allow_desync=req.allow_desync,
    )


def run_preflight(
    intent: DualChainIntent,
    *,
    address: str = "",
    amount_sats: int = 0,
    fee_sats: int = 0,
    op_return_payload: str = "",
    replay_ack: bool = False,
    protect_confirm_word: str = "",
    expected_protect_word: str = PROTECT_CONFIRM_WORD_DEFAULT,
    soft_sign_enabled: bool = False,
    soft_sign_ack: bool = False,
    tip_a: Optional[int] = None,
    tip_b: Optional[int] = None,
    allow_desync: bool = False,
    utxos_btc: Any = None,
    utxos_xbt: Any = None,
    utxos_xtb: Any = None,
    balance_btc_sats: Optional[int] = None,
    balance_xbt_sats: Optional[int] = None,
    balance_xtb_sats: Optional[int] = None,
    fee_btc_sats: Optional[int] = None,
    fee_xbt_sats: Optional[int] = None,
    fee_xtb_sats: Optional[int] = None,
    final_confirm_word: str = "",
) -> PreflightReport:
    """
    Preflight Gate — blokuje Dalej, dopóki checklista nie jest zielona.
    """
    if intent == DualChainIntent.FINAL:
        eff_fee_xbt = _resolve_xbt_kw(fee_xbt_sats, fee_xtb_sats, fee_sats or 500, "fee_sats")
        return preflight_final_version(
            address=address,
            op_return_payload=op_return_payload,
            fee_btc_sats=fee_btc_sats if fee_btc_sats is not None else (fee_sats or 500),
            fee_xbt_sats=eff_fee_xbt,
            protect_amount_sats=amount_sats,
            utxos_btc=utxos_btc,
            utxos_xbt=utxos_xbt,
            utxos_xtb=utxos_xtb,
            balance_btc_sats=balance_btc_sats,
            balance_xbt_sats=balance_xbt_sats,
            balance_xtb_sats=balance_xtb_sats,
            confirm_word=final_confirm_word or protect_confirm_word,
            soft_sign_enabled=soft_sign_enabled,
            soft_sign_ack=soft_sign_ack,
            tip_a=tip_a,
            tip_b=tip_b,
        )

    rail, sighash = intent_rail_and_sighash(intent)
    items: List[ChecklistItem] = []
    warnings: List[str] = []
    errors: List[str] = []

    if intent == DualChainIntent.RECEIVE:
        items.append(ChecklistItem("receive", "Tryb odbioru — brak spendu", True, "Pokaż adres bc1p i tipy A/B."))
        return PreflightReport(intent=intent, ok=True, items=items, rail_target=rail, sighash=sighash)

    # 1) Adres
    if intent in (DualChainIntent.MONEY, DualChainIntent.NOTARY):
        addr_ok, addr_msg = validate_bech32m_taproot_address(address)
        items.append(ChecklistItem("address", "Adres Taproot bc1p (Bech32m)", addr_ok, addr_msg))
    elif intent == DualChainIntent.PROTECT:
        # send-to-self — adres opcjonalny (użyje własnego), ale jeśli podany musi być bc1p
        if address.strip():
            addr_ok, addr_msg = validate_bech32m_taproot_address(address)
            items.append(ChecklistItem("address", "Adres docelowy (send-to-self)", addr_ok, addr_msg))
        else:
            items.append(ChecklistItem("address", "Send-to-self na własny bc1p", True, "Użyty zostanie adres tożsamości BIP-86."))

    # 2) Kwota / fee (próg pyłu P2TR = 330 sats)
    amt_ok = int(amount_sats) >= P2TR_DUST_LIMIT_SATS
    if amount_sats <= 0:
        amt_detail = "Podaj kwotę w satoshich."
    elif amount_sats < P2TR_DUST_LIMIT_SATS:
        amt_detail = (
            f"Kwota {amount_sats} sats poniżej progu pyłu P2TR ({P2TR_DUST_LIMIT_SATS} sats)."
        )
    else:
        amt_detail = f"{amount_sats} sats"
    items.append(ChecklistItem(
        "amount",
        f"Kwota ≥ {P2TR_DUST_LIMIT_SATS} sats (próg pyłu P2TR)",
        amt_ok,
        amt_detail,
    ))
    if not amt_ok and amount_sats > 0:
        errors.append(f"Kwota {amount_sats} sats poniżej progu pyłu P2TR ({P2TR_DUST_LIMIT_SATS} sats).")
    if fee_sats <= 0:
        items.append(ChecklistItem("fee", "Opłata sieciowa > 0", False, "Ustaw fee (sats)."))
    else:
        items.append(ChecklistItem("fee", "Opłata sieciowa", True, f"{fee_sats} sats"))

    # 3) OP_RETURN policy
    payload = (op_return_payload or "").strip()
    payload_bytes = payload.encode("utf-8") if payload else b""

    if intent == DualChainIntent.MONEY:
        no_opr = len(payload_bytes) == 0
        items.append(ChecklistItem(
            "op_return",
            "Brak OP_RETURN (tryb pieniężny)",
            no_opr,
            "OK" if no_opr else "OP_RETURN zabroniony w Money — użyj intencji Notariat.",
        ))
        if not no_opr:
            errors.append("Money + OP_RETURN = zablokowane (foolproof).")
    elif intent == DualChainIntent.NOTARY:
        has_opr = 0 < len(payload_bytes) <= MAX_OP_RETURN_BYTES
        if not payload_bytes:
            items.append(ChecklistItem("op_return", "Wymagany payload OP_RETURN", False, "Notariat bez danych jest pusty."))
        elif len(payload_bytes) > MAX_OP_RETURN_BYTES:
            items.append(ChecklistItem(
                "op_return",
                f"OP_RETURN ≤ {MAX_OP_RETURN_BYTES} B",
                False,
                f"Payload ma {len(payload_bytes)} B — za duży.",
            ))
        else:
            items.append(ChecklistItem("op_return", "OP_RETURN (Core-only)", True, f"{len(payload_bytes)} B — broadcast tylko na Core."))
        items.append(ChecklistItem(
            "blake2b_block",
            "Broadcast na Blake2b zablokowany",
            True,
            "datacarrier=0 — przycisk A wyłączony w UI (dead-man).",
        ))
    elif intent == DualChainIntent.PROTECT:
        no_opr = len(payload_bytes) == 0
        items.append(ChecklistItem(
            "op_return",
            "Brak OP_RETURN w Protect",
            no_opr,
            "OK" if no_opr else "Protect = czysty send-to-self, bez danych.",
        ))

    # 4) Replay / UNIFIED acknowledgement
    if intent == DualChainIntent.MONEY:
        items.append(ChecklistItem(
            "replay_ack",
            "Rozumiem: ta sama tx może przejść na obu torach",
            replay_ack,
            "Potwierdź skutek braku mandatory replay protection." if not replay_ack else "ACK — dual-rail by design.",
        ))
    elif intent == DualChainIntent.PROTECT:
        word_ok = (protect_confirm_word or "").strip().upper() == (expected_protect_word or PROTECT_CONFIRM_WORD_DEFAULT).upper()
        items.append(ChecklistItem(
            "protect_word",
            f"Wpisz {expected_protect_word} aby odblokować SIGHASH_UNIFIED",
            word_ok,
            "OK — tryb Protect odblokowany." if word_ok else "Protect nie odblokowany (zapobiega przypadkowemu UNIFIED).",
        ))
        items.append(ChecklistItem(
            "unified",
            f"Sighash = UNIFIED (0x{SIGHASH_UNIFIED_ALL:02x} = ALL|0x{SIGHASH_UNIFIED_BIT:02x}) — odcina od SHA256d",
            word_ok,
            "Wymaga Knots-aware signer (Shrike / HWI z UNIFIED)." if word_ok else "Zablokowane.",
        ))

    # 5) Tip sync
    if tip_a is None and tip_b is None:
        items.append(ChecklistItem("tips", "Telemetria tipów A/B", False, "Brak danych tip — sprawdź Status / API."))
    else:
        if tip_a is not None and tip_b is not None and abs(int(tip_a) - int(tip_b)) > 50_000 and not allow_desync:
            # Not necessarily wrong (different PoW chains after split) — warn only for Money dual broadcast
            warnings.append(f"Tipy mocno rozjechane: A={tip_a} B={tip_b} (oczekiwane po split Blake2b).")
            items.append(ChecklistItem("tips", "Tipy A/B znane", True, f"A=#{tip_a} · B=#{tip_b} (DESYNC info)"))
        else:
            items.append(ChecklistItem(
                "tips",
                "Tipy A/B",
                True,
                f"A=#{tip_a if tip_a is not None else '—'} · B=#{tip_b if tip_b is not None else '—'}",
            ))

    # 6) Soft-sign — lab only; requires explicit risk ack (else preflight stays red).
    if soft_sign_enabled:
        warnings.append("Tryb laboratoryjny: seed w RAM — niezalecane na co dzień.")
        if soft_sign_ack:
            items.append(
                ChecklistItem(
                    "soft_sign",
                    "Soft-sign lab — ryzyko potwierdzone",
                    True,
                    "Seed w RAM. HWI/PSBT nadal zalecane.",
                )
            )
        else:
            items.append(
                ChecklistItem(
                    "soft_sign",
                    "Soft-sign włączony — brak potwierdzenia ryzyka",
                    False,
                    "Zaznacz potwierdzenie lab albo wyłącz soft-sign (HWI).",
                )
            )
            errors.append("Soft-sign bez potwierdzenia ryzyka — preflight zablokowany.")

    ok = all(i.ok for i in items) and not errors
    return PreflightReport(
        intent=intent,
        ok=ok,
        items=items,
        rail_target=rail,
        sighash=sighash,
        errors=errors,
        warnings=warnings,
    )


def build_unified_sighash_note() -> str:
    """Instrukcja Protect — źródłowo zgodna z Knots PR 357 / btc-blake2b.org."""
    return (
        "SIGHASH_UNIFIED (opt-in, bit 0x20, typ 0x21 = ALL|UNIFIED, tagged UnifiedSighash)\n"
        "────────────────────────────────────────────────────────\n"
        "• Zwykłe podpisy nadal mogą być replayowane na SHA256d.\n"
        "• UNIFIED = jednokierunkowe odcięcie: podpis nie przechodzi\n"
        "  na gałąź bez wsparcia UNIFIED.\n"
        "• Zalecany signer: Shrike Wallet lub HWI z firmware Knots-aware.\n"
        "• Procedura: send-to-self na Blake2b z UNIFIED → czekaj na\n"
        "  potwierdzenie → dopiero potem spend na drugiej gałęzi.\n"
        "• Ref: https://btc-blake2b.org/developers\n"
        "       https://bitcoinbip110.org/technicals/\n"
        "       Knots PR #357 (doc/unified-sighash.md)\n"
    )


def build_xbt_p2c_commit_meta(
    internal_pubkey_xonly_hex: str,
    bundle_digest: Union[str, bytes],
    *,
    salt: Union[str, bytes, None] = b"",
    network: str = "main",
) -> Dict[str, Any]:
    """Build XBT-P2C-v1 (BIP-341 Taproot Silent Commitment) metadata (0 B on-chain data).

    Delegates deterministically to `veritas_lite.extensions.dual_rail.compute_xbt_p2c_output`:
      Q = P + H_TapTweak(x(P) || c)·G, scriptPubKey = OP_1 <32B x(Q)>, datacarrier = 0.
    The resulting `psbt_tap_merkle_root_hex` is placed in PSBT input field
    `PSBT_IN_TAP_MERKLE_ROOT` (0x18) so HWI / Shrike / Sparrow sign with `d' = d + t`
    without leaking arbitrary data on-chain.
    """
    from _veritas_lite_bridge import ensure_veritas_lite

    ensure_veritas_lite()
    from veritas_lite.extensions.dual_rail import compute_xbt_p2c_output

    return compute_xbt_p2c_output(
        internal_pubkey_xonly=internal_pubkey_xonly_hex,
        bundle_digest=bundle_digest,
        salt=salt,
        network=network,
    )


def verify_xbt_p2c_commit_meta(
    p2c_dict: Dict[str, Any],
    *,
    bundle_digest: Optional[Union[str, bytes]] = None,
    salt: Union[str, bytes, None] = b"",
    expected_internal_pubkey_xonly: Optional[str] = None,
) -> Tuple[bool, List[str]]:
    """Fail-closed offline verification of an XBT-P2C-v1 Taproot Silent Commitment record."""
    if not isinstance(p2c_dict, dict):
        return False, ["xbt_p2c: expected JSON object"]
    from _veritas_lite_bridge import ensure_veritas_lite

    ensure_veritas_lite()
    from veritas_lite.extensions.dual_rail import verify_xbt_p2c_output

    pk_val = str(p2c_dict.get("internal_pubkey_xonly") or "").strip().lower()
    if expected_internal_pubkey_xonly is not None:
        exp_pk = str(expected_internal_pubkey_xonly).strip().lower()
        if pk_val != exp_pk:
            return False, ["xbt_p2c: internal_pubkey_xonly does not match expected key"]

    eff_digest = bundle_digest if bundle_digest is not None else p2c_dict.get("bundle_digest", "")
    return verify_xbt_p2c_output(
        internal_pubkey_xonly=pk_val,
        bundle_digest=eff_digest,
        output_script_hex=p2c_dict.get("output_script_hex"),
        tweaked_pubkey_xonly=p2c_dict.get("tweaked_pubkey_xonly"),
        bech32m_address=p2c_dict.get("bech32m_address"),
        salt=salt,
        expected_commitment_hex=p2c_dict.get("commitment_hex"),
        network=str(p2c_dict.get("network") or "main"),
    )


def build_psbt_export_meta(
    intent: DualChainIntent,
    report: PreflightReport,
    *,
    address: str = "",
    amount_sats: int = 0,
    fee_sats: int = 0,
    op_return_payload: str = "",
    coins: Optional[List[Any]] = None,
    xbt_p2c_internal_pubkey: str = "",
    xbt_p2c_bundle_digest: Optional[Union[str, bytes]] = None,
    xbt_p2c_salt: Union[str, bytes, None] = b"",
    xbt_p2c_network: str = "main",
) -> Dict[str, Any]:
    """Metadane eksportu PSBT / instrukcji dla zewnętrznego signera.

    `coins` (wallet_utxo.UtxoCoin) → wybór wejść pick_coins_for_amount; coin_selection:
    "ok" | "insufficient_funds" | "not_loaded" | "not_applicable" (RECEIVE).
    Gdy `intent` to PROTECT lub FINAL oraz podano `xbt_p2c_internal_pubkey` i
    `xbt_p2c_bundle_digest`, dołącza sekcję `xbt_p2c` (BIP-341 Taproot Silent Commitment,
    0 B danych on-chain, `PSBT_IN_TAP_MERKLE_ROOT=0x18`).
    """
    unified = report.sighash == SighashMode.UNIFIED
    selection: Dict[str, Any] = {
        "coin_selection": "not_applicable",
        "selected_inputs": [],
        "inputs_total_sats": 0,
        "change_sats": 0,
    }
    if intent != DualChainIntent.RECEIVE:
        spend = 0 if intent == DualChainIntent.NOTARY else int(amount_sats)
        if not coins:
            selection["coin_selection"] = "not_loaded"
        else:
            from wallet_utxo import pick_coins_for_amount
            picked, change = pick_coins_for_amount(coins, spend, int(fee_sats))
            if not picked or change < 0:
                selection["coin_selection"] = "insufficient_funds"
            else:
                selection.update({
                    "coin_selection": "ok",
                    "selected_inputs": [
                        {
                            "txid": c.txid,
                            "vout": int(c.vout),
                            "amount_sats": int(c.amount_sats),
                            "address": c.address,
                            "script_pubkey_hex": c.script_pubkey_hex,
                        }
                        for c in picked
                    ],
                    "inputs_total_sats": sum(int(c.amount_sats) for c in picked),
                    "change_sats": int(change),
                })

    meta: Dict[str, Any] = {
        "veritas_dual_wallet": 1,
        "intent": intent.value,
        "rail_target": report.rail_target.value,
        "sighash_mode": report.sighash.value,
        "sighash_unified_bit": SIGHASH_UNIFIED_BIT if unified else 0,
        "sighash_type": SIGHASH_UNIFIED_ALL if unified else SIGHASH_DEFAULT,
        **selection,
        "address": address.strip(),
        "amount_sats": int(amount_sats),
        "fee_sats": int(fee_sats),
        "op_return": op_return_payload if intent in (DualChainIntent.NOTARY, DualChainIntent.FINAL) else "",
        "broadcast": {
            DualChainIntent.MONEY: ["blake2b", "core"],
            DualChainIntent.NOTARY: ["core"],
            DualChainIntent.PROTECT: ["blake2b"],
            DualChainIntent.FINAL: ["blake2b", "core"],
            DualChainIntent.RECEIVE: [],
        }.get(intent, []),
        "unified_note": build_unified_sighash_note() if report.sighash in (SighashMode.UNIFIED, SighashMode.DUAL_FINAL) else "",
        "preflight_ok": report.ok,
        "warnings": list(report.warnings),
    }

    if (
        intent in (DualChainIntent.PROTECT, DualChainIntent.FINAL)
        and (xbt_p2c_internal_pubkey or "").strip()
        and xbt_p2c_bundle_digest is not None
    ):
        meta["xbt_p2c"] = build_xbt_p2c_commit_meta(
            xbt_p2c_internal_pubkey,
            xbt_p2c_bundle_digest,
            salt=xbt_p2c_salt,
            network=xbt_p2c_network,
        )

    return meta


def rail_status_from_tips(
    tip_a: Optional[int],
    tip_b: Optional[int],
    *,
    hash_a: str = "",
    hash_b: str = "",
) -> Tuple[RailStatus, RailStatus]:
    def _one(name: str, label: str, tip: Optional[int], h: str) -> RailStatus:
        if tip is None:
            return RailStatus(name=name, label=label, state="OFFLINE", detail="brak tip")
        return RailStatus(
            name=name,
            label=label,
            tip_height=int(tip),
            tip_hash=(h or "")[:16],
            state="OK",
            detail=f"#{int(tip)}",
        )

    a = _one("blake2b", "Blake2b (A)", tip_a, hash_a)
    b = _one("core", "Core (B)", tip_b, hash_b)
    if a.state == "OK" and b.state == "OK" and tip_a is not None and tip_b is not None:
        if abs(int(tip_a) - int(tip_b)) > 100_000:
            a.state = "DESYNC"
            b.state = "DESYNC"
            a.detail += " · split/PoW"
            b.detail += " · split/PoW"
    return a, b


def intent_label_pl(intent: DualChainIntent) -> str:
    return {
        DualChainIntent.RECEIVE: "Odbierz",
        DualChainIntent.MONEY: "Wyślij pieniądze",
        DualChainIntent.NOTARY: "Notariat (OP_RETURN → Core)",
        DualChainIntent.PROTECT: "Chroń monety (UNIFIED)",
        DualChainIntent.FINAL: "Ostatnia Wersja (Dual-Rail Finality)",
    }.get(intent, intent.value)


def format_preflight_text(report: PreflightReport) -> str:
    lines = [f"Preflight · {intent_label_pl(report.intent)} · {'PASS' if report.ok else 'BLOCKED'}"]
    lines.append(f"Rail: {report.rail_target.value} · Sighash: {report.sighash.value}")
    for it in report.items:
        mark = "✓" if it.ok else "✗"
        lines.append(f"  {mark} {it.label}" + (f" — {it.detail}" if it.detail else ""))
    for w in report.warnings:
        lines.append(f"  ! {w}")
    for e in report.errors:
        lines.append(f"  !! {e}")
    return "\n".join(lines)


# ── Warstwa edukacyjna (czytelny primer, nie żargon) ─────────────────

@dataclass
class IntentLesson:
    """Jedna karta lekcji — język operatora, nie whitepaper."""
    title: str
    in_plain: str
    meaning: str
    do: List[str]
    dont: List[str]
    rail: str


_RAIL_PLAIN = {
    RailTarget.BOTH: "Oba tory — Blake2b (A) i Core (B). Ten sam podpis może być ważny na obu.",
    RailTarget.CORE_ONLY: "Tylko Core (B). Blake2b odrzuca OP_RETURN (datacarrier=0).",
    RailTarget.BLAKE2B_ONLY: "Preferowany Blake2b (A). UNIFIED odcina spend od SHA256d / Core.",
    RailTarget.DUAL_INDEPENDENT: "Obie szyny równolegle z osobnych wyjść UTXO po rozdziale: Core (NOTARY 0x00) + Blake2b (PROTECT 0x21).",
    RailTarget.NONE: "Brak spendu — pokazujesz adres i czytasz tipy obu torów.",
}

_SIGHASH_PLAIN = {
    SighashMode.DEFAULT: "Zwykły podpis BIP-341 — może przejść na A i na B (to cecha, nie błąd).",
    SighashMode.UNIFIED: "SIGHASH_UNIFIED (opt-in) — podpis nie przechodzi na gałąź bez UNIFIED.",
    SighashMode.DUAL_FINAL: "Podwójny reżim: SIGHASH_DEFAULT (0x00) na BTC + SIGHASH_UNIFIED_ALL (0x21) na XBT pod tym samym kluczem BIP-86.",
}


def rail_plain_legend() -> str:
    return (
        "Tor A · XBT (Blake2b, Knots) — czyste pieniądze (węzły: datacarrier=0, bez OP_RETURN; cichy commitment Taproot XBT-P2C-v1).\n"
        "Tor B · Bitcoin Core — pieniądze + notariat (OP_RETURN, OTS, dane).\n"
        "Jeden adres bc1p (BIP-86) = jedna tożsamość na obu torach. Wybierasz intencję, nie fork."
    )


def intent_lesson(intent: DualChainIntent) -> IntentLesson:
    lessons = {
        DualChainIntent.RECEIVE: IntentLesson(
            title="Odbierz — pokaż jeden adres",
            in_plain=(
                "Dajesz nadawcy adres Taproot (bc1p…). To ten sam klucz na Blake2b i na Core. "
                "Nie musisz wybierać „który Bitcoin” — tożsamość jest jedna."
            ),
            meaning=(
                "Wpływ na A i na B ląduje pod tym samym bc1p. Salda mogą się rozjechać po czasie "
                "(inne opłaty, inny mempool) — to normalne przy dwóch historiach, nie dwa portfele."
            ),
            do=[
                "Skopiuj bc1p z profilu tożsamości albo z HWI.",
                "Sprawdź w Status, czy tipy A i B w ogóle żyją (telemetria).",
                "Traktuj ten adres jak wizytówkę suwerenności — nie jak numer konta bankowego.",
            ],
            dont=[
                "Nie dawaj adresu bc1q / 1… / 3… — Veritas wymaga Taproot.",
                "Nie twórz osobnego seeda „na drugi łańcuch”.",
            ],
            rail=_RAIL_PLAIN[RailTarget.NONE],
        ),
        DualChainIntent.MONEY: IntentLesson(
            title="Wyślij pieniądze — dual-rail",
            in_plain=(
                "Wysyłasz wartość, nie dane. Transakcja nie zawiera OP_RETURN. "
                "Zwykły podpis może być ważny na Blake2b i na Core — bo protokół nie wstawia forkid."
            ),
            meaning=(
                "To nie jest pomyłka: brak mandatory replay protection jest aksjomatem dual-chain. "
                "Jedna tożsamość monetarna, dwie polityki danych. Zaznaczasz ACK, zanim Intent Desk puści dalej."
            ),
            do=[
                "Wklej bc1p odbiorcy, kwotę i fee.",
                "Zaznacz, że rozumiesz dual-rail.",
                "Podpisz HWI / PSBT. Rozgłoś na A, na B, albo na obu — świadomie.",
            ],
            dont=[
                "Nie wklejaj pieczęci / OP_RETURN tutaj — to jest Notariat.",
                "Nie zakładaj, że broadcast na jednym torze „zużyje” monetę na drugim automatycznie w UI "
                "(brak reconciler UTXO w v1 — sprawdzaj node).",
            ],
            rail=_RAIL_PLAIN[RailTarget.BOTH],
        ),
        DualChainIntent.NOTARY: IntentLesson(
            title="Notariat — dowód na Core, nie na Blake2b",
            in_plain=(
                "Wpisujesz krótki ładunek (max 80 bajtów) do OP_RETURN. "
                "To kotwica notarialna: pieczęć, hash pliku, znacznik. Nie jest to przelew „dla ozdoby”."
            ),
            meaning=(
                "Blake2b (A) egzekwuje datacarrier=0 — odrzuci tę transakcję. "
                "Przycisk Broadcast A jest martwy (dead-man). Idziesz tylko na Core (B)."
            ),
            do=[
                "Użyj Biurka Notariusza albo wklej krótki payload VERITAS:…",
                "Rozgłoś wyłącznie na Core / mempool.space / własny node B.",
                "Trzymaj pieniądze „czyste” na intencji Pieniądze, dane — tutaj.",
            ],
            dont=[
                "Nie próbuj wcisnąć inskrypcji, JPEG-ów, Ordinals — limit 80 B i polityka Veritas.",
                "Nie rozgłaszaj notariatu na pulę Blake2b — węzeł i tak odrzuci.",
            ],
            rail=_RAIL_PLAIN[RailTarget.CORE_ONLY],
        ),
        DualChainIntent.PROTECT: IntentLesson(
            title="Chroń — opt-in odcięcie od SHA256d",
            in_plain=(
                "To nie jest domyślny tryb. Wysyłasz do siebie z SIGHASH_UNIFIED: "
                "podpis ma działać na Blake2b, a nie dać się odtworzyć na Core."
            ),
            meaning=(
                "Zwykłe podpisy nadal replayują. UNIFIED jest jednokierunkowym nożem: "
                "odcinasz spend od gałęzi bez wsparcia UNIFIED (Knots / Shrike)."
            ),
            do=[
                f"Wpisz słowo {PROTECT_CONFIRM_WORD_DEFAULT} — to hamulec przed przypadkowym UNIFIED.",
                "Send-to-self na własny bc1p, poczekaj na potwierdzenie na Blake2b.",
                "Użyj signera Knots-aware (Shrike / HWI). Potem spend na drugiej gałęzi dopiero po conf.",
            ],
            dont=[
                "Nie włączaj Protect „na wszelki wypadek” przy zwykłym przelewie.",
                "Nie podpisuj UNIFIED firmwarem, które go nie rozumie — tx może być śmieciem.",
            ],
            rail=_RAIL_PLAIN[RailTarget.BLAKE2B_ONLY],
        ),
        DualChainIntent.FINAL: IntentLesson(
            title="Ostatnia Wersja — Dual-Rail Finality (A ∧ B)",
            in_plain=(
                "Zapieczętowujesz kanoniczną Ostatnią Wersję pod jednym kluczem bc1p… (m/86'/0'/0'): "
                "równolegle opłacasz NOTARY (OP_RETURN, 0x00) na BTC oraz PROTECT (UNIFIED 0x21, datacarrier=0) na XBT."
            ),
            meaning=(
                "Wspólny klucz i wspólna historia sprzed podziału, osobne salda dla nowych wyjść po rozdziale. "
                "Najwyższa ranga pieczęci wymaga aktywnego salda na obu narządach jednocześnie — bez żadnego mostu FX. "
                "Na XBT zobowiązanie XBT-P2C-v1 zapisuje się cicho w samym kluczu Taproot (0 B danych on-chain)."
            ),
            do=[
                f"Wpisz słowo {FINAL_CONFIRM_WORD_DEFAULT} (lub FINAL) i przygotuj osobne UTXO po rozdziale na obu szynach.",
                "Na BTC (L1-B) wyemituj NOTARY z OP_RETURN ≤ 80 B (skrypt ≤ 83 B, sighash 0x00).",
                "Na XBT (L1-A) wyemituj równolegle PROTECT (sighash 0x21, bez OP_RETURN, opcjonalnie XBT-P2C-v1) z tego samego klucza bc1p.",
            ],
            dont=[
                "Nie używaj tego samego przedpodziałowego outpointu txid:vout na obu szynach — wymagane osobne wyjścia po rozdziale.",
                "Nie próbuj dołączać OP_RETURN do transakcji XBT (datacarrier=0).",
            ],
            rail=_RAIL_PLAIN[RailTarget.DUAL_INDEPENDENT],
        ),
    }
    return lessons[intent]


def format_preflight_human(report: PreflightReport) -> str:
    """Checklista po polsku — najpierw stan, potem kroki."""
    lesson = intent_lesson(report.intent)
    state = "GOTOWE — możesz eksportować PSBT / otworzyć HWI." if report.ok else "ZATRZYMANE — popraw czerwoną pozycję, zanim cokolwiek wyślesz."
    if report.intent == DualChainIntent.RECEIVE:
        state = "TRYB ODBIORU — nic nie sygnujesz. Skopiuj adres i pokaż go nadawcy."
    lines = [
        f"Stan: {state}",
        f"Intencja: {lesson.title}",
        f"Tor: {_RAIL_PLAIN.get(report.rail_target, report.rail_target.value)}",
        f"Podpis: {_SIGHASH_PLAIN.get(report.sighash, report.sighash.value)}",
        "",
        "Checklista:",
    ]
    for n, it in enumerate(report.items, 1):
        mark = "OK  " if it.ok else "BRAK"
        extra = f" — {it.detail}" if it.detail else ""
        lines.append(f"  {n}. {mark}  {it.label}{extra}")
    for w in report.warnings:
        lines.append(f"  uwaga: {w}")
    for e in report.errors:
        lines.append(f"  błąd: {e}")
    return "\n".join(lines)


def dual_chain_primer_html() -> str:
    """Pełna lekcja — zakładka Lekcja w Intent Desk."""
    return """
<h2 style="color:#67e8f9; margin:0 0 8px 0;">Portfel Dual-Chain — lekcja, nie wybór forka</h2>
<p style="color:#cbd5e1; line-height:1.45;">
Veritas nie pyta „Bitcoin A czy Bitcoin B?”. Pyta: <b>co chcesz zrobić</b>?
Pieniądze, dowód notarialny, albo ochronę monet przed odtworzeniem podpisu.
Jeden seed BIP-39 → jeden klucz Taproot BIP-86 (<code>m/86'/0'/0'</code>) → jeden adres <code>bc1p…</code>.
</p>

<h3 style="color:#f1fa8c; margin:14px 0 6px 0;">1. Dwa tory, jedna tożsamość</h3>
<table cellpadding="6" cellspacing="0" style="color:#e2e8f0; font-size:12px;">
<tr style="background:#122033;"><td><b>Tor A · Blake2b</b></td><td>Czyste UTXO. Węzły: <code>datacarrier=0</code>. Tu żyje pieniądz.</td></tr>
<tr style="background:#1a1020;"><td><b>Tor B · Core</b></td><td>SHA-256d z miejscem na dane. Tu żyje notariat (OP_RETURN, OTS).</td></tr>
</table>
<p style="color:#94a3b8; line-height:1.4;">
Publiczny mempool (mempool.guide / mempool.space) to <b>telemetria</b>. Suwerenność = własny węzeł A i B.
HUD pokazuje, czy patrzysz na sieć, czy na eksplorator.
</p>

<h3 style="color:#f1fa8c; margin:14px 0 6px 0;">2. Dlaczego podpis może przejść na obu torach</h3>
<p style="color:#cbd5e1; line-height:1.45;">
To nie jest dziura do „naprawienia forkidem”. Knots / BIP-110 nie wstawiają obowiązkowego replay protection.
Zwykły podpis BIP-341 zostaje ważny na obu historiach — <b>jedna tożsamość monetarna</b>.
Jeśli chcesz odciąć spend od SHA256d, używasz intencji <b>Chroń</b> (SIGHASH_UNIFIED, opt-in).
</p>

<h3 style="color:#f1fa8c; margin:14px 0 6px 0;">3. Cztery intencje</h3>
<ol style="color:#e2e8f0; line-height:1.5;">
<li><b>Odbierz</b> — pokaż bc1p. Nic nie sygnujesz.</li>
<li><b>Pieniądze</b> — wartość, bez OP_RETURN, dual-rail. Wymaga Twojego ACK.</li>
<li><b>Notariat</b> — krótki OP_RETURN, tylko Core. Przycisk Blake2b jest martwy.</li>
<li><b>Chroń</b> — send-to-self z UNIFIED. Hamulec: słowo potwierdzenia.</li>
</ol>

<h3 style="color:#f1fa8c; margin:14px 0 6px 0;">4. Jak podpisywać (kolejność suwerenności)</h3>
<ol style="color:#e2e8f0; line-height:1.5;">
<li><b>HWI / air-gap</b> — klucz nigdy nie wchodzi do RAM komputera. To domyślna droga.</li>
<li><b>PSBT + Sparrow / Shrike</b> — eksport meta z Intent Desk, podpis zewnątrz, powrót.</li>
<li><b>Soft-sign seed</b> — tylko lab. Czerwony przełącznik + osobne potwierdzenie ryzyka. Bez ack preflight zostaje czerwony. Nie do codziennego użycia.</li>
</ol>
<p style="color:#94a3b8;">Intent Desk v1 nie rozgłasza przez RPC. Pokazuje dokąd pójść (node / explorer) po podpisie.</p>

<h3 style="color:#f1fa8c; margin:14px 0 6px 0;">5. Słownik w jednym oddechu</h3>
<ul style="color:#cbd5e1; line-height:1.5;">
<li><b>sats</b> — satoshi, 1 BTC = 100&nbsp;000&nbsp;000 sats. Tu liczysz kwoty.</li>
<li><b>fee</b> — opłata górnikom. 0 = transakcja nie wejdzie do mempoola.</li>
<li><b>PSBT</b> — półpodpisana transakcja. Portfel sprzętowy ją kończy, nie widzi seeda PC.</li>
<li><b>OP_RETURN</b> — pole danych w tx. Na Blake2b zabronione, na Core — notariat ≤ 80 B.</li>
<li><b>tip</b> — wysokość ostatniego bloku, który widzi widget. OFFLINE = brak telemetrii, nie „brak Bitcoin”.</li>
<li><b>UNIFIED</b> — opcjonalny rodzaj podpisu (bit 0x20), który nie replayuje się na Core.</li>
</ul>
<p style="color:#64748b; font-size:11px;">
Źródła: btc-blake2b.org/developers · bitcoinbip110.org/technicals · Knots PR #357 (UnifiedSighash).
</p>
"""
