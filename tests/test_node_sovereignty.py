# -*- coding: utf-8 -*-
"""
Veritas Timechain Suite — Network & Node Sovereignty (Section C) Test Suite
===========================================================================
Testuje 4 moduły suwerenności sieciowej:
  1. Tor SOCKS5 Proxy Subsystem & Anti-DNS-Leak Routing
  2. Sovereign Node JSON-RPC Client & Transport Security
  3. Electrum Stratum Protocol Client & Blockhash Computation
  4. Configurable Block Explorer Templates (Clearnet / Onion / Localhost)
"""

import os
import json
import socket
import pytest
import threading
from unittest.mock import patch, MagicMock

from timechain_config import ConfigManager
from tor_engine import VeritasTorProxyManager
from node_engine import SovereignNodeClient, validate_node_transport_security, resolve_node_tls_verify
from electrum_client import ElectrumStratumClient, double_sha256


# ── 1. Tor SOCKS5 Proxy Subsystem ─────────────────────────────────────────────

def test_tor_proxy_url_and_proxies_dict():
    """Weryfikuje formatowanie adresów URL proxy i ochronę przed wyciekami DNS (socks5h://)."""
    assert VeritasTorProxyManager.get_proxy_url("127.0.0.1", 9050, remote_dns=True) == "socks5h://127.0.0.1:9050"
    assert VeritasTorProxyManager.get_proxy_url("127.0.0.1", 9150, remote_dns=False) == "socks5://127.0.0.1:9150"

    proxies = VeritasTorProxyManager.get_proxies_dict("127.0.0.1", 9050)
    assert proxies["http"] == "socks5h://127.0.0.1:9050"
    assert proxies["https"] == "socks5h://127.0.0.1:9050"


def test_tor_check_connection_offline_port():
    """Weryfikuje bezpieczną obsługę braku demona Tor na nieaktywnym porcie."""
    ok, msg = VeritasTorProxyManager.check_tor_connection("127.0.0.1", 59999, timeout=0.2)
    assert ok is False
    assert "Brak połączenia" in msg or "Błąd" in msg


def test_tor_proxied_requests_session(tmp_path):
    """Testuje tworzenie sesji requests ze skonfigurowanym proxy Tor."""
    cfg_file = str(tmp_path / "config.json")
    cfg = ConfigManager(filename=cfg_file)
    cfg.set("tor_enabled", True)
    cfg.set("tor_proxy_host", "127.0.0.1")
    cfg.set("tor_proxy_port", 9050)

    session = cfg.get_requests_session()
    assert session.proxies.get("http") == "socks5h://127.0.0.1:9050"
    assert session.proxies.get("https") == "socks5h://127.0.0.1:9050"


# ── 2. Sovereign Node JSON-RPC Client & Transport Security ────────────────────

def test_validate_node_transport_security():
    """Testuje reguły bezpieczeństwa transportu RPC (odrzucanie nieszyfrowanego zdalnego HTTP)."""
    # Dozwolone:
    assert validate_node_transport_security("http://127.0.0.1:8332") is True
    assert validate_node_transport_security("http://localhost:8332") is True
    assert validate_node_transport_security("http://nodev3xyz123456789.onion:8332") is True
    assert validate_node_transport_security("https://my-secure-node.domain.com:8332") is True

    # Niedozwolone (otwarty nieszyfrowany ruch w sieci publicznej):
    assert validate_node_transport_security("http://192.168.1.100:8332") is False
    assert validate_node_transport_security("http://remote-bitcoin-node.com:8332") is False
    assert validate_node_transport_security("") is False



def test_resolve_node_tls_verify_policy():
    assert resolve_node_tls_verify("https://node.example.com:8332") is True
    assert resolve_node_tls_verify("https://127.0.0.1:8332") is False
    assert resolve_node_tls_verify("https://abcd.onion:8332") is False
    assert resolve_node_tls_verify("https://node.example.com:8332", allow_insecure_ssl=True) is False
    assert resolve_node_tls_verify("http://127.0.0.1:8332") is True


def test_sovereign_node_client_rpc_mock():
    """Testuje metody klienta node'a na zamockowanych odpowiedziach JSON-RPC."""
    client = SovereignNodeClient("http://127.0.0.1:8332", "rpcuser", "rpcpass")

    def mock_post(url, json=None, auth=None, timeout=None, verify=True):
        method = json.get("method")
        mock_resp = MagicMock()
        mock_resp.status_code = 200

        if method == "getblockcount":
            mock_resp.json.return_value = {"result": 880000, "error": None}
        elif method == "getbestblockhash":
            mock_resp.json.return_value = {"result": "0000000000000000000123456789abcdef", "error": None}
        elif method == "estimatesmartfee":
            mock_resp.json.return_value = {"result": {"feerate": 0.00015, "blocks": 6}, "error": None}
        elif method == "getmempoolinfo":
            mock_resp.json.return_value = {"result": {"size": 45000, "bytes": 85000000}, "error": None}
        elif method == "sendrawtransaction":
            mock_resp.json.return_value = {"result": "4a5e1e4baab89f3a32518a88c31bc87f618f76673e2cc77ab2127b7afdeda33b", "error": None}
        elif method == "getblockchaininfo":
            mock_resp.json.return_value = {"result": {"blocks": 880000, "headers": 880000, "verificationprogress": 0.99999, "chain": "main"}, "error": None}
        elif method == "getnetworkinfo":
            mock_resp.json.return_value = {"result": {"subversion": "/SovereignNode:27.0.0/", "connections": 16}, "error": None}
        else:
            mock_resp.json.return_value = {"result": "ok", "error": None}

        return mock_resp

    with patch("requests.Session.post", side_effect=mock_post):
        assert client.getblockcount() == 880000
        assert client.getbestblockhash() == "0000000000000000000123456789abcdef"

        fee_res = client.estimatesmartfee(6)
        assert fee_res["feerate_sat_vb"] == 15

        mem_res = client.getmempoolinfo()
        assert mem_res["size"] == 45000

        txid = client.sendrawtransaction("0200000001...")
        assert txid.startswith("4a5e")

        test_res = client.test_node_connection()
        assert test_res["success"] is True
        assert test_res["is_synced"] is True
        assert "/SovereignNode" in test_res["subversion"]

        telemetry = client.fetch_telemetry()
        assert telemetry["height"] == 880000
        assert telemetry["fee_halfhour"] == 15
        assert telemetry["source"] == "sovereign_node_rpc"


# ── 3. Electrum Stratum Protocol Client ───────────────────────────────────────

def test_electrum_blockhash_derivation():
    """Weryfikuje obliczanie podwójnego skrótu SHA-256 z nagłówka bloku Bitcoin."""
    # Nagłówek Bloku Genesis Bitcoina (80 bajtów hex)
    genesis_header_hex = (
        "010000000000000000000000000000000000000000000000000000000000000000000000"
        "3ba3edfd7a7b12b27ac72c3e67768f617fc81bc3888a51323a9fb8aa4b1e5e4a29ab5f49"
        "ffff001d1dac2b7c"
    )
    raw_header = bytes.fromhex(genesis_header_hex)
    calc_hash = double_sha256(raw_header)[::-1].hex()
    assert calc_hash == "000000000019d6689c085ae165831e934ff763ae46a2a6c172b3f1b60a8ce26f"


def test_electrum_stratum_mock_server():
    """Testuje komunikację klienta Electrum Stratum z lokalnym serwerem mock TCP."""
    server_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server_sock.bind(("127.0.0.1", 0))
    server_sock.listen(1)
    port = server_sock.getsockname()[1]

    def mock_server_loop():
        try:
            conn, _ = server_sock.accept()
            buf = b""
            while b"\n" not in buf:
                chunk = conn.recv(1024)
                if not chunk:
                    break
                buf += chunk
            req = json.loads(buf.split(b"\n")[0].decode())
            method = req.get("method")
            msg_id = req.get("id")

            if method == "server.version":
                resp = {"id": msg_id, "result": ["Fulcrum 1.9.0", "1.4"]}
            elif method == "blockchain.headers.subscribe":
                resp = {"id": msg_id, "result": {"height": 850123, "hex": "00" * 80}}
            elif method == "blockchain.estimatefee":
                resp = {"id": msg_id, "result": 0.00020}
            else:
                resp = {"id": msg_id, "result": "ok"}

            conn.sendall(json.dumps(resp).encode() + b"\n")
            conn.close()
        except Exception:
            pass
        finally:
            server_sock.close()

    t = threading.Thread(target=mock_server_loop, daemon=True)
    t.start()

    client = ElectrumStratumClient("127.0.0.1", port, use_ssl=False, timeout=3.0)
    ver = client.server_version()
    assert "Fulcrum" in ver[0]

    t.join(timeout=1.0)


# ── 4. Configurable Block Explorer Templates ──────────────────────────────────

def test_configurable_block_explorer_templates(tmp_path):
    """Testuje formatowanie linków eksploratorów dla szablonów Clearnet, Tor Onion i Localhost."""
    cfg_file = str(tmp_path / "config.json")
    cfg = ConfigManager(filename=cfg_file)

    # 1. Domyślny Mempool Guide (BIP-110 / Blake2b)
    txid = "4a5e1e4baab89f3a32518a88c31bc87f618f76673e2cc77ab2127b7afdeda33b"
    addr = "bc1p5d7rx65gnmw25x926qwkw3wun0d0xghcxnvp0w2pn095jyft2gnq4hwvu6"
    block = 880000

    assert cfg.get_explorer_tx_url(txid) == f"https://mempool.guide/tx/{txid}"
    assert cfg.get_explorer_addr_url(addr) == f"https://mempool.guide/address/{addr}"
    assert cfg.get_explorer_block_url(block) == "https://mempool.guide/block/880000"

    # 2. Tor Onion Explorer
    cfg.set("custom_explorer_tx_template", "http://mempooltor.onion/tx/{txid}")
    cfg.set("custom_explorer_addr_template", "http://mempooltor.onion/address/{address}")
    cfg.set("custom_explorer_block_template", "http://mempooltor.onion/block/{block}")

    assert cfg.get_explorer_tx_url(txid) == f"http://mempooltor.onion/tx/{txid}"
    assert cfg.get_explorer_addr_url(addr) == f"http://mempooltor.onion/address/{addr}"
    assert cfg.get_explorer_block_url(block) == "http://mempooltor.onion/block/880000"

    # 3. Własny lokalny węzeł Mempool
    cfg.set("custom_explorer_tx_template", "http://127.0.0.1:8080/tx/{txid}")
    assert cfg.get_explorer_tx_url(txid) == f"http://127.0.0.1:8080/tx/{txid}"
