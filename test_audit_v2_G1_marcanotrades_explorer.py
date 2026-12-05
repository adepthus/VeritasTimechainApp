#!/usr/bin/env python3
import json
import pytest
from timechain_config import ConfigManager

def test_audit_v2_G1_default_marcanotrades_urls(tmp_path):
    """G1: Default config provides Mempool Guide URLs for Chain A (BIP-110 Blake2b)."""
    cfg_file = str(tmp_path / "fresh_config.json")
    cfg = ConfigManager(filename=cfg_file)
    
    assert cfg.get("chain_a_name") == "XTB (Blake2b)"
    assert cfg.get("chain_a_mempool_url") == "https://mempool.guide"
    
    tx_url = cfg.get_explorer_tx_url("abc123tx")
    addr_url = cfg.get_explorer_addr_url("bc1qxyz")
    block_url = cfg.get_explorer_block_url(890000)
    
    assert tx_url == "https://mempool.guide/tx/abc123tx"
    assert addr_url == "https://mempool.guide/address/bc1qxyz"
    assert block_url == "https://mempool.guide/block/890000"

def test_audit_v2_G1_migration_from_legacy_bitcoinpurity(tmp_path):
    """G1: Legacy config containing bitcoinpurity.org is automatically migrated to mempool.guide / Blake2b."""
    cfg_file = str(tmp_path / "legacy_config.json")
    legacy_data = {
        "chain_a_name": "L1-A (BIP-110 Purity)",
        "chain_a_mempool_url": "https://mempool.bitcoinpurity.org",
        "custom_explorer_tx_template": "https://mempool.bitcoinpurity.org/tx/{txid}",
        "custom_explorer_addr_template": "https://mempool.bitcoinpurity.org/address/{address}",
        "custom_explorer_block_template": "https://mempool.bitcoinpurity.org/block/{block}"
    }
    with open(cfg_file, "w", encoding="utf-8") as fp:
        json.dump(legacy_data, fp)
        
    cfg = ConfigManager(filename=cfg_file)
    assert cfg.get("chain_a_name") == "XTB (Blake2b)"
    assert "bitcoinpurity.org" not in cfg.get("custom_explorer_tx_template")
    assert "guide" in cfg.get("custom_explorer_tx_template") or "marcanotrades" in cfg.get("custom_explorer_tx_template")
