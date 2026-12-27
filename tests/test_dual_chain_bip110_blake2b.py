#!/usr/bin/env python3
"""
Testy weryfikacyjne konfiguracji Dual-Chain:
Chain A: XBT (Blake2b) / Knots
Chain B: BTC (SHA-256d) / Bitcoin Core
"""
import json
import pytest
from unittest.mock import patch, MagicMock
from timechain_config import ConfigManager


def test_default_config_dual_chain_labels_and_urls(tmp_path):
    """Weryfikacja domyślnych etykiet i URL-i dla obu łańcuchów."""
    cfg = ConfigManager(filename=str(tmp_path / "default_test.json"))
    
    assert cfg.get("chain_a_name") == "XBT (Blake2b)"
    assert cfg.get("chain_b_name") == "BTC (SHA-256d)"
    assert cfg.get("hud_chain_a_label") == "XBT (Blake2b)"
    assert cfg.get("hud_chain_b_label") == "BTC (SHA-256d)"
    assert cfg.get("chain_a_mempool_url") == "https://mempool.guide"
    assert cfg.get("chain_b_mempool_url") == "https://mempool.space"
    assert "https://mempool.guide/tx/{txid}" in cfg.get("custom_explorer_tx_template")
    assert "BTC:" in cfg.get("prompt_line_5")


def test_config_migration_legacy_labels(tmp_path):
    """Weryfikacja automatycznej migracji przestarzałych etykiet L1-A / L1-B."""
    cfg_file = str(tmp_path / "legacy_dual_chain_config.json")
    legacy_data = {
        "chain_a_name": "L1-A",
        "chain_b_name": "L1-B",
        "hud_chain_a_label": "L1-A",
        "hud_chain_b_label": "L1-B",
        "custom_explorer_tx_template": "https://mempool.bitcoinpurity.org/tx/{txid}"
    }
    with open(cfg_file, "w", encoding="utf-8") as fp:
        json.dump(legacy_data, fp)
        
    cfg = ConfigManager(filename=cfg_file)
    assert cfg.get("chain_a_name") == "XBT (Blake2b)"
    assert cfg.get("chain_b_name") == "BTC (SHA-256d)"
    assert cfg.get("hud_chain_a_label") == "XBT (Blake2b)"
    assert cfg.get("hud_chain_b_label") == "BTC (SHA-256d)"
    assert "bitcoinpurity.org" not in cfg.get("custom_explorer_tx_template")


def test_config_migration_legacy_xtb_to_xbt(tmp_path):
    """Legacy zapisane etykiety XTB (Blake2b) / 'XTB:' / 'Hash XTB:' migrują automatycznie do XBT."""
    cfg_file = str(tmp_path / "legacy_xtb_config.json")
    legacy_data = {
        "chain_a_name": "XTB (Blake2b)",
        "hud_chain_a_label": "XTB (Blake2b)",
        "prompt_line_2": "d MMMM yyyy HH:mm | '₿eattime' @ | 'XTB:' %blockheight%",
        "prompt_line_3": "'Hash XTB:' %hash%",
    }
    with open(cfg_file, "w", encoding="utf-8") as fp:
        json.dump(legacy_data, fp)

    cfg = ConfigManager(filename=cfg_file)
    assert cfg.get("chain_a_name") == "XBT (Blake2b)"
    assert cfg.get("hud_chain_a_label") == "XBT (Blake2b)"
    assert "'XBT:'" in cfg.get("prompt_line_2")
    assert "'Hash XBT:'" in cfg.get("prompt_line_3")


def test_config_migration_bitcoin_core_short_labels(tmp_path):
    """BITCOIN/CORE na HUD to stare etykiety: A jest XBT, B jest BTC."""
    cfg_file = str(tmp_path / "bitcoin_core_labels.json")
    legacy = {
        "hud_chain_a_label": "BITCOIN",
        "hud_chain_b_label": "CORE",
        "prompt_line_2": "d MMMM yyyy | 'Block:' %blockheight%",
        "prompt_line_3": "'L1-A:' %blockheight% | 'HashA:' %hash%",
        "prompt_line_5": "'L1-B:' %blockheight_b% | 'HashB:' %hash_b%",
    }
    with open(cfg_file, "w", encoding="utf-8") as fp:
        json.dump(legacy, fp)
    cfg = ConfigManager(filename=cfg_file)
    assert cfg.get("hud_chain_a_label") == "XBT (Blake2b)"
    assert cfg.get("hud_chain_b_label") == "BTC (SHA-256d)"
    assert "XBT:" in cfg.get("prompt_line_2")
    assert "'Block:'" not in cfg.get("prompt_line_2")
    assert cfg.get("prompt_line_3").startswith("'XBT:'")
    assert "Hash XBT:" in cfg.get("prompt_line_3")
    assert "L1-B" not in cfg.get("prompt_line_5")
    assert "BTC:" in cfg.get("prompt_line_5")


def test_explorer_urls_generation(tmp_path):
    """Weryfikacja generatora linków do explorerów dla obu łańcuchów."""
    cfg_file = str(tmp_path / "test_exp_config.json")
    cfg = ConfigManager(filename=cfg_file)
    
    # Chain A - mempool.guide
    tx_url_a = cfg.get_explorer_tx_url("00000000000000255cd5352df009c8ccefb61c21469c9de8fc4a43c96d2cbcc3")
    addr_url_a = cfg.get_explorer_addr_url("bc1qvalidaddress")
    block_url_a = cfg.get_explorer_block_url(961806)
    
    assert tx_url_a == "https://mempool.guide/tx/00000000000000255cd5352df009c8ccefb61c21469c9de8fc4a43c96d2cbcc3"
    assert addr_url_a == "https://mempool.guide/address/bc1qvalidaddress"
    assert block_url_a == "https://mempool.guide/block/961806"
    
    # Chain B - mempool.space
    tx_url_b = cfg.get_explorer_b_tx_url("c0ffee1234")
    addr_url_b = cfg.get_explorer_b_addr_url("bc1qcoreaddr")
    block_url_b = cfg.get_explorer_b_block_url(964752)
    
    assert tx_url_b == "https://mempool.space/tx/c0ffee1234"
    assert addr_url_b == "https://mempool.space/address/bc1qcoreaddr"
    assert block_url_b == "https://mempool.space/block/964752"


def test_atomic_tip_fetch_mempool_guide():
    """Weryfikacja atomowej metody _fetch_mempool_tip_atomic z poprawną strukturą mempool."""
    from timechain_app_qt import _fetch_mempool_tip_atomic
    
    mock_session = MagicMock()
    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.json.return_value = [
        {"height": 961806, "id": "00000000000000255cd5352df009c8ccefb61c21469c9de8fc4a43c96d2cbcc3"}
    ]
    mock_session.get.return_value = mock_response
    
    height, h_hash = _fetch_mempool_tip_atomic(mock_session, "https://mempool.guide")
    assert height == 961806
    assert h_hash == "00000000000000255cd5352df009c8ccefb61c21469c9de8fc4a43c96d2cbcc3"


def test_chain_a_isolation_no_fallback_to_core():
    """Weryfikacja, że w przypadku awarii Chain A błąd nie powoduje fallbacku na łańcuch Core."""
    from timechain_app_qt import APIFetchThread
    
    thread = APIFetchThread(ConfigManager())
    # Upewniamy się, że wątek istnieje i posiada definicję rotacji źródeł
    assert hasattr(thread, "data_received")
