# -*- coding: utf-8 -*-
"""
Veritas Protocol — Sovereign Node JSON-RPC Subsystem (v1.0)
============================================================
Agnostyczny silnik bezpośredniej komunikacji z suwerennym node'em:
  - Pełna kompatybilność z dowolną implementacją (Bitcoin Core, Knots, btcd, bcoin, Libbitcoin)
  - Bezpośrednie szacowanie opłat transakcyjnych (estimatesmartfee) z lokalnego mempoola node'a
  - Pobieranie telemetrii łańcucha (wysokość, hash bloku, rozmiar mempoola)
  - Bezpieczna bezpośrednia emisja transakcji (sendrawtransaction)
  - Automatyczne wsparcie dla trasowania Tor SOCKS5 i domen .onion.
"""

import json
import logging
from typing import Dict, Any, Optional, Tuple
from urllib.parse import urlparse

_LOCAL_HOSTS = {"localhost", "127.0.0.1", "::1"}


def _resolve_node_tor_proxy(node_url: str, explicit_proxy: Optional[str] = None) -> Optional[str]:
    """Wyznacza efektywne proxy Tor SOCKS5h dla połączenia z węzłem RPC.

    - Jawnie podane `explicit_proxy` ma pierwszeństwo (z normalizacją socks5:// -> socks5h://).
    - Dla hostów lokalnych (localhost, 127.0.0.1, ::1) bez jawnego proxy zwraca None.
    - W przeciwnym razie dziedziczy Tor proxy z `ConfigManager.last_instance()` gdy `tor_enabled=True`.
    - Dla domen `.onion` wymusza domyślne `socks5h://127.0.0.1:9050`.
    """
    if isinstance(explicit_proxy, str) and explicit_proxy.strip():
        proxy = explicit_proxy.strip()
        if "://" not in proxy:
            proxy = f"socks5h://{proxy}"
        elif proxy.lower().startswith("socks5://"):
            proxy = "socks5h://" + proxy[len("socks5://"):]
        return proxy

    host = ""
    if node_url:
        try:
            host = (urlparse(node_url).hostname or "").lower().strip("[]")
        except Exception:
            host = ""

    if host in _LOCAL_HOSTS:
        return None

    proxy = None
    try:
        from timechain_config import ConfigManager
        cfg = ConfigManager.last_instance()
        if cfg is not None:
            if hasattr(cfg, "get_tor_proxy_url"):
                proxy = cfg.get_tor_proxy_url()
            elif hasattr(cfg, "get") and cfg.get("tor_enabled", False):
                p_host = cfg.get("tor_proxy_host", "127.0.0.1")
                p_port = cfg.get("tor_proxy_port", 9050)
                proxy = f"socks5h://{p_host}:{p_port}"
    except Exception:
        proxy = None

    if not proxy and host.endswith(".onion"):
        proxy = "socks5h://127.0.0.1:9050"

    if proxy and proxy.lower().startswith("socks5://"):
        proxy = "socks5h://" + proxy[len("socks5://"):]
    return proxy

try:
    import requests
    HAS_REQUESTS = True
except ImportError:
    HAS_REQUESTS = False
    requests = None


def validate_node_transport_security(node_url: str) -> bool:
    """
    Weryfikuje bezpieczeństwo transportu RPC do node'a:
      - localhost / 127.0.0.1 (bezpieczny transport lokalny)
      - .onion (szyfrowany transport przez sieć Tor)
      - https:// (TLS; WAN weryfikuje CA; localhost/.onion self-signed OK; WAN self-signed tylko z allow_insecure_ssl)
    Odrzuca nieszyfrowany publiczny ruch http:// poza localhostem.
    """
    if not node_url:
        return False
    from urllib.parse import urlparse
    try:
        parsed = urlparse(node_url)
        scheme = parsed.scheme.lower()
        host = (parsed.hostname or "").lower()

        if host in ("localhost", "127.0.0.1", "::1"):
            return True
        if host.endswith(".onion"):
            return True
        if scheme == "https":
            return True

        logging.critical(
            f"[Node Security] Zablokowano niezabezpieczony transport RPC: {node_url}. "
            f"Wymagany jest localhost, HTTPS lub domena .onion."
        )
        return False
    except Exception as e:
        logging.critical(f"[Node Security] Błąd walidacji URL node'a '{node_url}': {e}")
        return False



def resolve_node_tls_verify(node_url: str, allow_insecure_ssl: bool = False) -> bool:
    if not node_url:
        return True
    from urllib.parse import urlparse
    try:
        parsed = urlparse(node_url)
    except Exception:
        return True
    if (parsed.scheme or '').lower() != 'https':
        return True
    host = (parsed.hostname or '').lower().strip('[]')
    if host in ('localhost', '127.0.0.1', '::1') or host.endswith('.onion'):
        return False
    if allow_insecure_ssl:
        return False
    return True


class SovereignNodeClient:
    """Agnostyczny klient JSON-RPC dla suwerennego node'a."""

    def __init__(self, node_url: str, node_user: Optional[str] = None,
                 node_pass: Optional[str] = None, tor_proxy: Optional[str] = None,
                 timeout: int = 10, allow_insecure_ssl: bool = False):
        self.node_url = node_url.strip() if node_url else ""
        self.node_user = node_user or ""
        self.node_pass = node_pass or ""
        self.tor_proxy = _resolve_node_tor_proxy(self.node_url, tor_proxy)
        self.timeout = timeout
        self.allow_insecure_ssl = bool(allow_insecure_ssl)

    def rpc_call(self, method: str, params: list = None) -> Any:
        """Wykonuje bezpośrednie wywołanie JSON-RPC do node'a."""
        if not self.node_url:
            raise ValueError("Brak skonfigurowanego adresu URL node'a.")

        if not validate_node_transport_security(self.node_url):
            raise PermissionError(f"Zablokowano połączenie RPC z node'em: niezabezpieczony transport ({self.node_url}).")

        if not HAS_REQUESTS:
            raise ImportError("Biblioteka 'requests' jest wymagana do komunikacji RPC.")

        auth = (self.node_user, self.node_pass) if (self.node_user or self.node_pass) else None
        payload = {
            "jsonrpc": "1.0",
            "id": "veritas_node",
            "method": method,
            "params": params or []
        }

        session = requests.Session()
        # Automatyczne trasowanie przez Tor dla .onion, jawnego proxy lub aktywnego ConfigManager
        effective_proxy = _resolve_node_tor_proxy(self.node_url, self.tor_proxy)
        if effective_proxy:
            session.proxies = {"http": effective_proxy, "https": effective_proxy}

        verify = resolve_node_tls_verify(
            self.node_url, getattr(self, "allow_insecure_ssl", False)
        )
        r = session.post(
            self.node_url, json=payload, auth=auth, timeout=self.timeout, verify=verify
        )
        r.raise_for_status()
        body = r.json()

        if body.get("error"):
            raise RuntimeError(f"Node RPC błąd ({method}): {body.get('error')}")

        return body.get("result")

    def getblockcount(self) -> int:
        """Pobiera aktualną wysokość łańcucha bloków."""
        return int(self.rpc_call("getblockcount"))

    def getbestblockhash(self) -> str:
        """Pobiera skrót (hash) najnowszego bloku na wierzchołku łańcucha."""
        return str(self.rpc_call("getbestblockhash"))

    def getblockchaininfo(self) -> Dict[str, Any]:
        """Pobiera pełne informacje o stanie łańcucha bloków."""
        return self.rpc_call("getblockchaininfo")

    def estimatesmartfee(self, conf_target: int = 6) -> Dict[str, Any]:
        """Szacuje stawkę opłaty transakcyjnej z lokalnego mempoola node'a."""
        try:
            res = self.rpc_call("estimatesmartfee", [conf_target])
            # feerate w BTC/kB -> przelicz na sat/vB
            feerate_btc_kb = float(res.get("feerate", 0.0))
            feerate_sat_vb = max(1, int(round(feerate_btc_kb * 100_000))) if feerate_btc_kb > 0 else 1
            return {
                "ok": True,
                "feerate_sat_vb": feerate_sat_vb,
                "blocks": res.get("blocks", conf_target),
                "raw": res
            }
        except Exception as e:
            logging.warning(f"[Node RPC] estimatesmartfee({conf_target}) nie powiodło się: {e}")
            return {"ok": False, "feerate_sat_vb": None, "blocks": conf_target, "raw": {}, "error": str(e)}

    def getmempoolinfo(self) -> Dict[str, Any]:
        """Pobiera stan lokalnego mempoola node'a (rozmiar, liczba transakcji, min fee)."""
        try:
            return self.rpc_call("getmempoolinfo")
        except Exception as e:
            logging.warning(f"[Node RPC] getmempoolinfo nie powiodło się: {e}")
            return {"size": 0, "bytes": 0, "usage": 0}

    
    def listunspent(self, minconf: int = 0, maxconf: int = 9999999,
                    addresses: list = None):
        """UTXO z zaladowanego portfela wezla (Core-compatible JSON-RPC)."""
        params = [int(minconf), int(maxconf)]
        if addresses:
            params.append(list(addresses))
        return self.rpc_call("listunspent", params)

    def sendrawtransaction(self, hex_tx: str) -> str:
        """Bezpośrednio rozgłasza podpisaną transakcję przez Twój własny node."""
        clean_hex = hex_tx.strip()
        txid = self.rpc_call("sendrawtransaction", [clean_hex])
        logging.info(f"[Node RPC] Transakcja pomyślnie rozgłoszona przez suwerenny node. TXID: {txid}")
        return str(txid)

    def test_node_connection(self) -> Dict[str, Any]:
        """
        Kompleksowy test łączności ze swoim node'em.
        Zwraca metadane wersji, wysokość, postęp weryfikacji i stan synchronizacji.
        """
        try:
            b_info = self.getblockchaininfo()
            net_info = self.rpc_call("getnetworkinfo")
            height = b_info.get("blocks", 0)
            headers = b_info.get("headers", 0)
            ver_progress = b_info.get("verificationprogress", 0.0)
            subver = net_info.get("subversion", "Nieznana implementacja node'a")
            connections = net_info.get("connections", 0)

            is_synced = (headers - height) <= 1 and ver_progress > 0.999

            return {
                "success": True,
                "subversion": subver,
                "height": height,
                "headers": headers,
                "connections": connections,
                "verification_progress": round(ver_progress * 100.0, 2),
                "is_synced": is_synced,
                "chain": b_info.get("chain", "main"),
                "message": f"Połączono pomyślnie z node'em: {subver} (Blok #{height:,}, Peerów: {connections})"
            }
        except Exception as e:
            return {
                "success": False,
                "message": f"Błąd połączenia z node'em: {e}"
            }

    def fetch_telemetry(self) -> Dict[str, Any]:
        """Pobiera pełny pakiet telemetrii dla interfejsu Veritas."""
        height = self.getblockcount()
        best_hash = self.getbestblockhash()

        def _fee_sat(res):
            if not res or not res.get("ok", True) or res.get("feerate_sat_vb") is None:
                return 0
            return int(res["feerate_sat_vb"])

        fee_fast_res = self.estimatesmartfee(2)
        fee_half_res = self.estimatesmartfee(6)
        fee_hour_res = self.estimatesmartfee(12)
        fee_fast = _fee_sat(fee_fast_res)
        fee_half = _fee_sat(fee_half_res)
        fee_hour = _fee_sat(fee_hour_res)
        fee_ok = all(r.get("ok") for r in (fee_fast_res, fee_half_res, fee_hour_res))

        mem = self.getmempoolinfo()
        mem_count = mem.get("size", 0)
        mem_vsize_mb = round(mem.get("bytes", 0) / (1024.0 * 1024.0), 2)

        return {
            "height": height,
            "hash": best_hash,
            "fee_fastest": fee_fast,
            "fee_halfhour": fee_half,
            "fee_hour": fee_hour,
            "mempool_tx_count": mem_count,
            "mempool_vsize_mb": mem_vsize_mb,
            "fee_estimate_ok": fee_ok,
            "source": "sovereign_node_rpc"
        }
