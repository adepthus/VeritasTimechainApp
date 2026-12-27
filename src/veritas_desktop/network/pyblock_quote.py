# -*- coding: utf-8 -*-
"""Katalog wynajmu PyBLØCK i osobno last rynku BTCB2.

Serwer https://mcp.pyblock.xyz/mcp (tools/call rentals_catalog) podaje
paczkę hashrate w price_sats i approx_xbt. Iloraz to sats BTC za 1 XBT
w cenniku wynajmu — nie last z giełdy i nie cena szyny Blake2b.

Last pary BTCB2/USDT jest wyłącznie z
https://api.nonkyc.io/api/v2/ticker/BTCB2_USDT (pole last_price).
BTC_USD × (sats/1e8) nie wolno malować jako tej ceny: przy BTC ≈ $81 542
i ilorazie ≈ 726 923 sats wychodzi ~$593, podczas gdy last bywa inny
(np. 707.89).
"""
from __future__ import annotations

import json
import logging
import re
from typing import Any, Dict, Optional, Tuple

MCP_URL = "https://mcp.pyblock.xyz/mcp"
# Publiczny last pary Bitcoin Blake2b na NonKYC (przemianowanej z BTCB2_USDT na XBT_USDT)
NONKYC_XBT_USDT_TICKER = "https://api.nonkyc.io/api/v2/ticker/XBT_USDT"
NONKYC_LEGACY_BTCB2_USDT_TICKER = "https://api.nonkyc.io/api/v2/ticker/BTCB2_USDT"
# Zachowujemy historyczną nazwę stałej jako alias kanonicznego tickera (kompatybilność testów/importów)
NONKYC_BTCB2_USDT_TICKER = NONKYC_XBT_USDT_TICKER
_NONKYC_ALLOWED_PAIRS = (
    ("XBT_USDT", "XBT", "USDT"),
    ("BTCB2_USDT", "BTCB2", "USDT"),
)
_NONKYC_TICKER_MAP = {tid: (base, quote) for tid, base, quote in _NONKYC_ALLOWED_PAIRS}
_NONKYC_PAIR_SET = {(base, quote) for _, base, quote in _NONKYC_ALLOWED_PAIRS}
_LOG = logging.getLogger(__name__)


def nonkyc_last_price(body: Any) -> Optional[float]:
    """Last trade XBT/USDT (dawniej BTCB2/USDT). Obcy ticker, zła para albo nie-liczba → None."""
    if not isinstance(body, dict):
        return None
    identified = False
    expected_pair = None
    ticker = body.get("ticker_id")
    if ticker is not None:
        tid = str(ticker)
        if tid not in _NONKYC_TICKER_MAP:
            return None
        expected_pair = _NONKYC_TICKER_MAP[tid]
        identified = True
    base = body.get("base_currency")
    quote = body.get("target_currency")
    if base is not None or quote is not None:
        pair = (str(base or ""), str(quote or ""))
        if pair not in _NONKYC_PAIR_SET:
            return None
        if expected_pair is not None and pair != expected_pair:
            return None
        identified = True
    if not identified:
        return None
    try:
        px = float(body.get("last_price"))
    except (TypeError, ValueError):
        return None
    if px <= 0:
        return None
    return px


def enable_xbt_market_quote(cfg: Any, enabled: bool) -> None:
    """Linia HUD i zapytanie do NonKYC idą razem. Włączenie jest zgodą na to zapytanie."""
    on = bool(enabled)
    cfg.set("hud_show_price_xtb", on)
    cfg.set("fetch_xtb_price", on)
    cfg.set("fetch_xtb_price_opt_in", on)


# Legacy alias for backward compatibility
enable_xtb_market_quote = enable_xbt_market_quote


def nonkyc_fetch_enabled(cfg: Any) -> bool:
    """Czy wolno wysłać zapytanie do api.nonkyc.io (ujawnia IP giełdzie).

    Wyłącznie świadomy opt-in: fetch_xtb_price=True ORAZ znacznik zgody
    fetch_xtb_price_opt_in=True (ustawia go tylko zapis Ustawień z zaznaczonym
    checkboxem). Samo „pokazuj na HUD” (hud_show_price_xtb) nigdy nie włącza sieci.
    """
    if cfg is None:
        return False
    try:
        return bool(cfg.get("fetch_xtb_price", False)) and cfg.get("fetch_xtb_price_opt_in", False) is True
    except Exception:
        return False


def fetch_nonkyc_xbt_last(session: Any, timeout: float = 5) -> Optional[float]:
    """GET publicznego tickera NonKYC XBT/USDT (fallback: legacy BTCB2/USDT) przez podaną sesję HTTP.

    Wołający przekazuje sesję z ConfigManager.get_requests_session(), więc przy
    włączonym Torze zapytanie idzie przez SOCKS5 (socks5h, DNS też przez Tor).
    Zły status, zły ticker albo nie-liczba → None (fail-closed).
    """
    resp = session.get(NONKYC_XBT_USDT_TICKER, timeout=timeout)
    status = getattr(resp, "status_code", None)
    if status == 200:
        body = resp.json()
        px = nonkyc_last_price(body)
        if px is not None:
            return px
        # NonKYC zwraca 200 {} dla nieaktywnego/przemianowanego symbolu — spróbuj raz legacy URL
        if isinstance(body, dict) and not body:
            resp2 = session.get(NONKYC_LEGACY_BTCB2_USDT_TICKER, timeout=timeout)
            if getattr(resp2, "status_code", None) == 200:
                return nonkyc_last_price(resp2.json())
        return None
    if status == 404:
        resp2 = session.get(NONKYC_LEGACY_BTCB2_USDT_TICKER, timeout=timeout)
        if getattr(resp2, "status_code", None) == 200:
            return nonkyc_last_price(resp2.json())
    return None


# Legacy alias for backward compatibility
fetch_nonkyc_xtb_last = fetch_nonkyc_xbt_last


def sats_per_xbt(packages: Any) -> Optional[int]:
    """Mediana price_sats / approx_xbt. Pusta lista albo zera → None."""
    ratios = []
    for row in packages or []:
        if not isinstance(row, dict):
            continue
        try:
            sats = float(row.get("price_sats") or 0)
            xbt = float(row.get("approx_xbt") or 0)
        except (TypeError, ValueError):
            continue
        if sats <= 0 or xbt <= 0:
            continue
        ratios.append(sats / xbt)
    if not ratios:
        return None
    ratios.sort()
    mid = ratios[len(ratios) // 2]
    return int(round(mid))


def usd_from_sats(btc_usd: float, sats_per_coin: int) -> float:
    if btc_usd <= 0 or sats_per_coin <= 0:
        return 0.0
    return float(btc_usd) * (float(sats_per_coin) / 100_000_000.0)


def format_xbt_quote(price_usd: float, sats_per_coin, ok: bool) -> str:
    """Iloraz katalogu: ile sats za 1 XBT. Bez USD.

    ``price_usd`` jest ignorowany. BTC_USD × sats/1e8 wygląda jak kurs,
    ale nie jest lastem XBT/USDT ani ceną szyny XBT.
    """
    del price_usd
    try:
        sats = int(sats_per_coin or 0)
    except (TypeError, ValueError):
        sats = 0
    if not ok or sats <= 0:
        return "—"
    return f"{sats:,} sats/XBT"


# Legacy alias for backward compatibility
format_xtb_quote = format_xbt_quote


def format_catalog_sats_line(sats_per_coin, ok: bool) -> str:
    """Linia HUD katalogu. Nigdy z dolarem i nigdy jako cena szyny XBT."""
    body = format_xbt_quote(0, sats_per_coin, ok)
    if body == "—":
        return "katalog PyBLØCK: —"
    return f"katalog PyBLØCK: {body}"


def format_btcb2_market_line(last_price, *, fetching: bool = False, stale: bool = False) -> str:
    """Last NonKYC BTCB2/USDT. Etykieta to token/rynek, nie szyna XBT."""
    try:
        px = float(last_price or 0)
    except (TypeError, ValueError):
        px = 0.0
    if px > 0:
        suffix = " (ostatnia, pobieranie wył.)" if stale else ""
        return f"BTCB2: ${px:,.2f}{suffix}"
    if fetching:
        return "BTCB2: ... (pobieranie)"
    return "BTCB2: — (pobieranie wyłączone)"


_FALSE_RAIL_A = frozenset({
    "", "bitcoin", "bitcoin (blake2b)", "bitcoin (b2b)", "bitcoin (b2b — blake2b)",
    "bitcoin blake2b", "l1-a", "l1-a (bip-110 purity)", "purity", "bip-110", "core",
    "xtb", "xtb (blake2b)",
})
_FALSE_RAIL_B = frozenset({
    "", "core", "bitcoin core", "core (sha-256d)", "l1-b", "l1-b (core standard)", "bitcoin",
})


def canonical_rail_label(slot: str, configured: str) -> str:
    """Etykieta wysokości: A = szyna Blake2b (XBT), B = Bitcoin SHA-256d (BTC).

    Zapisane BITCOIN / CORE / L1-A / XTB nie zostają — wyższa wysokość z mempool.guide
    nie jest „BITCOIN”, a ~tip Core nie jest „CORE” obok niej.
    Poprawna własna etykieta (np. „XBT (Blake2b)”) zostaje.
    """
    raw = str(configured or "").strip()
    key = raw.casefold()
    if slot == "a":
        return "XBT" if key in _FALSE_RAIL_A else raw
    return "BTC" if key in _FALSE_RAIL_B else raw


_PROMPT_REWRITES = (
    ("'Block:' %blockheight_b%", "'BTC:' %blockheight_b%"),
    ("'Block:' %blockheight%", "'XBT:' %blockheight%"),
    ("BITCOIN (B2B — Blake2b)", "XBT"),
    ("BITCOIN (Blake2b)", "XBT"),
    ("BITCOIN (B2B)", "XBT"),
    ("XTB (Blake2b)", "XBT (Blake2b)"),
    ("CORE (SHA-256d)", "BTC"),
    ("Bitcoin Core", "BTC"),
    ("L1-A:", "XBT:"),
    ("L1-B:", "BTC:"),
    ("HashA:", "Hash XBT:"),
    ("Hash XTB:", "Hash XBT:"),
    ("HashB:", "Hash BTC:"),
    ("BITCOIN:", "XBT:"),
    ("XTB:", "XBT:"),
    ("CORE:", "BTC:"),
)


def truthful_prompt_template(template: str) -> str:
    """Stare stemple L1-A / BITCOIN / Block / XTB przy wysokości szyny A → XBT, L1-B / CORE → BTC."""
    text = str(template or "")
    for old, new in _PROMPT_REWRITES:
        text = text.replace(old, new)
    return text


def format_block_hash_display(hash_val, full: bool = False) -> str:
    """Hash nagłówka albo „brak nagłówka”. Same zera nie są tipem."""
    s = str(hash_val or "").strip()
    if not re.fullmatch(r"[0-9a-fA-F]{64}", s) or set(s.lower()) == {"0"}:
        return "brak nagłówka"
    if full or len(s) <= 16:
        return s
    return f"{s[:8]}...{s[-8:]}"


_FULL_HASH_RE = re.compile(r"\b([0-9a-fA-F]{64})\b")
_BEATTIME_RE = re.compile(r"(?:[₿B]eattime)\s*(@\d{3})", re.IGNORECASE)
_XBT_HEIGHT_RE = re.compile(r"\b(?:XBT|XTB):\s*(\d+)\b")


def abbreviate_hashes_for_hud(text: str, head: int = 8, tail: int = 8) -> str:
    """Skraca pełne 64-znakowe hashe bloków w tekście HUD do czytelnej postaci `00000000…0a571662`."""
    if not text:
        return ""

    def _repl(match: re.Match) -> str:
        h = match.group(1)
        if set(h.lower()) == {"0"}:
            return "brak nagłówka"
        return f"{h[:head]}…{h[-tail:]}"

    return _FULL_HASH_RE.sub(_repl, str(text))


def dedupe_hud_watermark_items(wm_items: Any) -> list:
    """Usuwa zwięzłe duplikaty w stopce HUD (np. legacy linia 6 powtarzająca datę, Beattime i XBT z linii 2)."""
    cleaned = []
    seen_exact = set()
    seen_beat_xbt = set()
    for item in wm_items or []:
        if not isinstance(item, (tuple, list)) or len(item) < 3:
            continue
        line_num, line_text, align = item[0], str(item[1] or ""), item[2]
        stripped = line_text.strip()
        if not stripped:
            continue
        norm = re.sub(r"\s+", " ", stripped).casefold()
        if norm in seen_exact:
            continue
        beat_m = _BEATTIME_RE.search(stripped)
        xbt_m = _XBT_HEIGHT_RE.search(stripped)
        has_hash = ("hash" in stripped.casefold()) or bool(_FULL_HASH_RE.search(stripped))
        if beat_m and xbt_m and not has_hash:
            sig = (beat_m.group(1), xbt_m.group(1))
            if sig in seen_beat_xbt:
                continue
            seen_beat_xbt.add(sig)
        seen_exact.add(norm)
        cleaned.append((line_num, line_text, align))
    return cleaned


def format_seal_display(seal_id, limit: int = 22) -> str:
    """Pieczęć tylko gdy ciało jest hex. „0xdie…” nie jest pieczęcią."""
    s = str(seal_id or "").strip()
    if not s:
        return "—"
    lower = s.lower()
    body = ""
    if lower.startswith("blake2b_") or lower.startswith("sha256_"):
        body = s.split("_", 1)[1]
        if not re.fullmatch(r"[0-9a-fA-F]{64}", body):
            return "—"
    elif lower.startswith("0x"):
        body = s[2:]
        if not re.fullmatch(r"[0-9a-fA-F]{16}", body):
            return "—"
    else:
        return "—"
    return s if len(s) <= limit else s[:limit]


def bitcoin_halving_remaining(btc_height) -> Optional[Tuple[int, float]]:
    """Bloki do halvingu Bitcoina (SHA-256d). Wysokość szyny XBT tu nie wchodzi."""
    try:
        height = int(btc_height)
    except (TypeError, ValueError):
        return None
    if height <= 0:
        return None
    left = 210000 - (height % 210000)
    progress = ((210000 - left) / 210000.0) * 100.0
    return left, progress


def _packages_from_mcp_body(body: Dict[str, Any]) -> list:
    result = body.get("result") if isinstance(body, dict) else None
    if not isinstance(result, dict):
        return []
    content = result.get("content") or []
    for part in content:
        if not isinstance(part, dict):
            continue
        text = part.get("text")
        if not isinstance(text, str) or not text.strip():
            continue
        try:
            parsed = json.loads(text)
        except json.JSONDecodeError:
            continue
        if isinstance(parsed, dict) and isinstance(parsed.get("packages"), list):
            return parsed["packages"]
    return []


def fetch_xbt_sats_per_coin(session, timeout: float = 8.0) -> Optional[int]:
    """Jedno wywołanie tools/call rentals_catalog. Błąd sieci → None."""
    payload = {
        "jsonrpc": "2.0",
        "id": 1,
        "method": "tools/call",
        "params": {"name": "rentals_catalog", "arguments": {}},
    }
    try:
        resp = session.post(
            MCP_URL,
            json=payload,
            headers={"Accept": "application/json, text/event-stream"},
            timeout=timeout,
        )
        if resp.status_code != 200:
            _LOG.warning("[XBT] MCP HTTP %s", resp.status_code)
            return None
        return sats_per_xbt(_packages_from_mcp_body(resp.json()))
    except Exception as exc:
        _LOG.warning("[XBT] MCP rentals_catalog: %s", exc)
        return None
