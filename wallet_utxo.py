# -*- coding: utf-8 -*-
"""
Veritas — UTXO lifecycle helpers (node JSON-RPC + Electrum scripthash).

Prefer own node listunspent. Electrum is a sovereignty-friendly fallback for
watch-only scripthash queries (no seed leaves this module).
"""
from __future__ import annotations

import hashlib
import logging
from dataclasses import dataclass, asdict
from typing import Any, Dict, List, Optional, Sequence, Tuple

logger = logging.getLogger(__name__)


@dataclass
class UtxoCoin:
    txid: str
    vout: int
    amount_sats: int
    confirmations: Optional[int]
    address: str = ""
    script_pubkey_hex: str = ""
    spendable: bool = True
    source: str = "node"  # node | electrum

    def outpoint(self) -> str:
        return f"{self.txid}:{self.vout}"

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


def _btc_to_sats(value: Any) -> int:
    try:
        return int(round(float(value) * 100_000_000))
    except (TypeError, ValueError):
        return 0


def scriptpubkey_p2tr_from_address(address: str) -> bytes:
    """Decode bc1p/tb1p to witness v1 program scriptPubKey."""
    try:
        from embit import bech32 as emb_bech32
        from embit.script import p2tr, Script
        from embit import ec

        hrp = "bc" if address.lower().startswith("bc1") else "tb"
        witver, witprog = emb_bech32.decode(hrp, address)
        if witver != 1 or len(witprog) != 32:
            raise ValueError("not P2TR")
        # scriptPubKey for P2TR is OP_1 || 0x20 || xonly
        return bytes([0x51, 0x20]) + bytes(witprog)
    except Exception:
        try:
            import bech32

            _enc, _hrp, data = bech32.bech32_decode(address)
            if not data or data[0] != 1:
                raise ValueError("not v1")
            prog = bytes(bech32.convertbits(data[1:], 5, 8, False))
            if len(prog) != 32:
                raise ValueError("bad program")
            return bytes([0x51, 0x20]) + prog
        except Exception as e:
            raise ValueError(
                f"Nie udalo sie zdekodowac scriptPubKey z {address[:16]}…: {e}"
            ) from e


def address_to_scripthash(address: str) -> str:
    """Electrum scripthash = SHA256(scriptPubKey) reversed, hex."""
    spk = scriptpubkey_p2tr_from_address(address)
    return hashlib.sha256(spk).digest()[::-1].hex()


def normalize_node_utxos(raw: Sequence[Dict[str, Any]]) -> List[UtxoCoin]:
    out: List[UtxoCoin] = []
    for u in raw or []:
        try:
            txid = str(u.get("txid") or "")
            vout = int(u.get("vout", -1))
            if not txid or vout < 0:
                continue
            amount = u.get("amount")
            if amount is None and "value" in u:
                amount_sats = int(u.get("value") or 0)
            else:
                amount_sats = _btc_to_sats(amount)
            spendable = bool(u.get("spendable", True))
            out.append(
                UtxoCoin(
                    txid=txid,
                    vout=vout,
                    amount_sats=amount_sats,
                    confirmations=int(u.get("confirmations") or 0),
                    address=str(u.get("address") or ""),
                    script_pubkey_hex=str(u.get("scriptPubKey") or ""),
                    spendable=spendable,
                    source="node",
                )
            )
        except Exception as e:
            logger.debug("skip utxo row: %s", e)
    return out


def electrum_confirmations(height: int, tip_height: Optional[int]) -> Optional[int]:
    """Electrum `height` to wysokość bloku, nie liczba potwierdzeń.

    height ≤ 0 → niepotwierdzone (0). Znany tip → tip − height + 1.
    Potwierdzony UTXO bez tipu → None („nieznane”), nigdy sama wysokość.
    """
    h = int(height)
    if h <= 0:
        return 0
    if tip_height is None:
        return None
    tip = int(tip_height)
    if tip < h:
        return None
    return tip - h + 1


def format_confirmations(value: Any) -> str:
    if value is None:
        return "nieznane"
    return str(int(value))


def normalize_electrum_utxos(
    raw: Sequence[Dict[str, Any]],
    address: str = "",
    spk_hex: str = "",
    tip_height: Optional[int] = None,
) -> List[UtxoCoin]:
    out: List[UtxoCoin] = []
    for u in raw or []:
        try:
            tx_hash = str(u.get("tx_hash") or u.get("txid") or "")
            tx_pos = int(u.get("tx_pos") if "tx_pos" in u else u.get("vout", -1))
            value = int(u.get("value") or 0)
            height = int(u.get("height") or 0)
            conf = electrum_confirmations(height, tip_height)
            out.append(
                UtxoCoin(
                    txid=tx_hash,
                    vout=tx_pos,
                    amount_sats=value,
                    confirmations=conf,
                    address=address,
                    script_pubkey_hex=spk_hex,
                    spendable=True,
                    source="electrum",
                )
            )
        except Exception as e:
            logger.debug("skip electrum utxo: %s", e)
    return out


def fetch_utxos_from_node(
    node_client,
    addresses: Optional[Sequence[str]] = None,
    minconf: int = 0,
    maxconf: int = 9999999,
) -> Tuple[List[UtxoCoin], Optional[str]]:
    """Call Bitcoin Core-compatible listunspent. Needs a loaded wallet on the node."""
    if node_client is None:
        return [], "Brak klienta RPC wezla."
    try:
        params: List[Any] = [int(minconf), int(maxconf)]
        if addresses:
            params.append(list(addresses))
        raw = node_client.rpc_call("listunspent", params)
        if raw is None:
            return [], "listunspent zwrocil null (czy wallet jest zaladowany na wezle?)."
        return normalize_node_utxos(raw), None
    except Exception as e:
        msg = str(e)
        logger.warning("[wallet_utxo] listunspent: %s", msg)
        return [], msg


def fetch_utxos_from_electrum(
    electrum_client,
    addresses: Sequence[str],
) -> Tuple[List[UtxoCoin], Optional[str]]:
    """Watch-only UTXOs via blockchain.scripthash.listunspent for each bc1p."""
    if electrum_client is None:
        return [], "Brak klienta Electrum."
    if not addresses:
        return [], "Podaj co najmniej jeden adres bc1p."
    all_coins: List[UtxoCoin] = []
    errors: List[str] = []
    tip_height: Optional[int] = None
    try:
        tip = electrum_client.get_tip_header()
        if isinstance(tip, dict) and tip.get("height") is not None:
            tip_height = int(tip["height"])
    except Exception as e:
        logger.warning("[wallet_utxo] brak tipu Electrum, potwierdzenia nieznane: %s", e)
        tip_height = None
    for addr in addresses:
        a = (addr or "").strip()
        if not a:
            continue
        try:
            spk = scriptpubkey_p2tr_from_address(a)
            sh = hashlib.sha256(spk).digest()[::-1].hex()
            raw = electrum_client.request("blockchain.scripthash.listunspent", [sh])
            all_coins.extend(
                normalize_electrum_utxos(
                    raw or [], address=a, spk_hex=spk.hex(), tip_height=tip_height
                )
            )
        except Exception as e:
            errors.append(f"{a[:12]}…: {e}")
            logger.warning("[wallet_utxo] electrum listunspent %s: %s", a[:16], e)
    if all_coins:
        return all_coins, ("; ".join(errors) if errors else None)
    return [], ("; ".join(errors) if errors else "Electrum nie zwrocil UTXO.")


def fetch_utxos(
    *,
    node_client=None,
    electrum_client=None,
    addresses: Optional[Sequence[str]] = None,
    prefer: str = "node",
    minconf: int = 0,
) -> Dict[str, Any]:
    """Unified fetch. prefer: node | electrum | auto."""
    addrs = list(addresses or [])
    prefer = (prefer or "node").lower()
    coins: List[UtxoCoin] = []
    err: Optional[str] = None
    source_used = "none"

    def try_node() -> bool:
        nonlocal coins, err, source_used
        c, e = fetch_utxos_from_node(
            node_client, addresses=addrs or None, minconf=minconf
        )
        if c:
            coins, err, source_used = c, e, "node"
            return True
        err = e
        return False

    def try_electrum() -> bool:
        nonlocal coins, err, source_used
        if not addrs:
            err = (err or "") + " Electrum wymaga adresow bc1p."
            return False
        c, e = fetch_utxos_from_electrum(electrum_client, addrs)
        if c:
            coins, err, source_used = c, e, "electrum"
            return True
        err = e
        return False

    if prefer == "electrum":
        try_electrum() or try_node()
    elif prefer == "node":
        try_node() or (try_electrum() if addrs else False)
    else:
        try_node() or try_electrum()

    total = sum(c.amount_sats for c in coins)
    return {
        "ok": bool(coins),
        "source": source_used,
        "utxos": [c.to_dict() for c in coins],
        "count": len(coins),
        "total_sats": total,
        "error": err,
    }


def pick_coins_for_amount(
    coins: Sequence[UtxoCoin], amount_sats: int, fee_sats: int
) -> Tuple[List[UtxoCoin], int]:
    """Greedy largest-first coin select. Returns (selected, change_sats)."""
    need = int(amount_sats) + int(fee_sats)
    if need <= 0:
        return [], 0
    ordered = sorted(
        [c for c in coins if c.spendable and c.amount_sats > 0],
        key=lambda c: c.amount_sats,
        reverse=True,
    )
    selected: List[UtxoCoin] = []
    total = 0
    for c in ordered:
        selected.append(c)
        total += c.amount_sats
        if total >= need:
            return selected, total - need
    return [], -1
