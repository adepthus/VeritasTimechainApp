# -*- coding: utf-8 -*-
"""Unit tests for HUD sovereignty labels, CORE/Blake2b dual price display, and GFX resolution scaling."""

import pytest
from timechain_config import ConfigManager
from timechain_app_qt import TimechainWidgetQt


def test_sovereignty_labels_are_concise():
    """Weryfikuje, że etykiety suwerenności są zwięzłe i nie przekraczają szerokości płytki."""
    import json
    from pathlib import Path
    
    pl_path = Path(__file__).resolve().parent.parent / "locales" / "pl.json"
    en_path = Path(__file__).resolve().parent.parent / "locales" / "en.json"
    
    pl_data = json.loads(pl_path.read_text(encoding="utf-8"))
    en_data = json.loads(en_path.read_text(encoding="utf-8"))
    
    # Etykieta publicznego mempoola nie powinna mieć długich haseł edukacyjnych obcinanych na płytce
    assert pl_data["hud.plate_sov_public"] == "📚 MEMPOOL PUBLICZNY"
    assert pl_data["hud.plate_sov_active"] == "⚡ SUWERENNY WĘZEŁ"
    assert "· pełna suwerenność" not in pl_data["hud.plate_sov_public"]
    
    assert en_data["hud.plate_sov_public"] == "📚 PUBLIC MEMPOOL"
    assert en_data["hud.plate_sov_active"] == "⚡ SOVEREIGN NODE"


def test_core_price_and_blake2b_architecture():
    """Weryfikuje prefiks CORE CENA oraz gotowość architektury na Bitcoin Blake2b."""
    cfg = ConfigManager()
    assert cfg.get("hud_show_price_core", True) is True
    assert cfg.get("hud_show_price_blake2b", False) is False
    assert cfg.show_hud_price() is True

    # Test przełączania widoczności ceny Blake2b
    cfg.set("hud_show_price_blake2b", True)
    assert cfg.get("hud_show_price_blake2b") is True


def test_gfx_resolution_scale_config_and_widget(qapp):
    """Weryfikuje konfigurację i metody regulacji rozdzielczości GFX."""
    widget = TimechainWidgetQt()
    cfg = widget.config

    # Domyślna skala
    assert cfg.get("gfx_resolution_scale", 1.0) == 1.0
    assert cfg.get_gfx_resolution_scale() == 1.0

    # Zmiana skali z poziomu widgetu
    for scale in [0.75, 0.5, 0.35, 1.0]:
        widget.set_gfx_resolution_scale(scale)
        assert cfg.get("gfx_resolution_scale") == scale
        assert cfg.get_gfx_resolution_scale() == scale

    # Auto fallback
    widget.set_gfx_resolution_scale("auto")
    assert cfg.get_gfx_resolution_scale() == 1.0
