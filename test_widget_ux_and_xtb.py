# -*- coding: utf-8 -*-
"""Testy UX płytki HUD 3D oraz obsługi notowań XTB (NonKYC XBT_USDT + fallback) i katalogu PyBLØCK."""
import json
import time

import pytest
from PyQt5.QtCore import Qt, QPoint
from PyQt5.QtGui import QPainter, QPixmap
from PyQt5.QtWidgets import QApplication

import pyblock_quote
import timechain_app_qt
from pyblock_quote import (
    NONKYC_LEGACY_BTCB2_USDT_TICKER,
    NONKYC_XBT_USDT_TICKER,
    abbreviate_hashes_for_hud,
    dedupe_hud_watermark_items,
    fetch_nonkyc_xtb_last,
    nonkyc_last_price,
)
from timechain_app_qt import TimechainWidgetQt


class _Resp:
    def __init__(self, status, body=None):
        self.status_code = status
        self._body = body

    def json(self):
        if self._body is None:
            raise ValueError("no json")
        return self._body


class _MapSession:
    def __init__(self, responses):
        self.responses = responses
        self.urls = []

    def get(self, url, timeout=None, **kw):
        self.urls.append(str(url))
        if url in self.responses:
            val = self.responses[url]
            if isinstance(val, Exception):
                raise val
            return val
        if str(url).startswith("https://1.1.1.1"):
            return _Resp(200, {})
        return _Resp(503)


def test_nonkyc_accepts_xbt_usdt_and_legacy_btcb2_and_fails_closed():
    xbt_body = {
        "ticker_id": "XBT_USDT",
        "base_currency": "XBT",
        "target_currency": "USDT",
        "last_price": "123.86",
    }
    legacy_body = {
        "ticker_id": "BTCB2_USDT",
        "base_currency": "BTCB2",
        "target_currency": "USDT",
        "last_price": "608.62",
    }
    assert nonkyc_last_price(xbt_body) == pytest.approx(123.86)
    assert nonkyc_last_price(legacy_body) == pytest.approx(608.62)
    # Puste {} (jak zwraca NonKYC dla wycofanego BTCB2_USDT) oraz obce pary → None
    assert nonkyc_last_price({}) is None
    assert nonkyc_last_price({"ticker_id": "XBT_USDT", "base_currency": "BTC", "target_currency": "USDT", "last_price": "99"}) is None
    assert nonkyc_last_price({"ticker_id": "BTC_USDT", "base_currency": "BTC", "target_currency": "USDT", "last_price": "45000"}) is None


def test_fetch_nonkyc_xtb_last_prefers_xbt_usdt_and_falls_back_on_empty_dict():
    sess_live = _MapSession({
        NONKYC_XBT_USDT_TICKER: _Resp(200, {
            "ticker_id": "XBT_USDT",
            "base_currency": "XBT",
            "target_currency": "USDT",
            "last_price": "123.86",
        }),
    })
    assert fetch_nonkyc_xtb_last(sess_live) == pytest.approx(123.86)
    assert sess_live.urls == [NONKYC_XBT_USDT_TICKER]

    # Gdy główny symbol zwróci 200 {} (nieaktywny), jednorazowy fallback na legacy URL
    sess_fb = _MapSession({
        NONKYC_XBT_USDT_TICKER: _Resp(200, {}),
        NONKYC_LEGACY_BTCB2_USDT_TICKER: _Resp(200, {
            "ticker_id": "BTCB2_USDT",
            "base_currency": "BTCB2",
            "target_currency": "USDT",
            "last_price": "512.00",
        }),
    })
    assert fetch_nonkyc_xtb_last(sess_fb) == pytest.approx(512.0)
    assert sess_fb.urls == [NONKYC_XBT_USDT_TICKER, NONKYC_LEGACY_BTCB2_USDT_TICKER]

    # Gdy oba zwrócą puste {}, czysto zwraca None
    sess_dead = _MapSession({
        NONKYC_XBT_USDT_TICKER: _Resp(200, {}),
        NONKYC_LEGACY_BTCB2_USDT_TICKER: _Resp(200, {}),
    })
    assert fetch_nonkyc_xtb_last(sess_dead) is None


def test_xtb_fetch_failure_reaches_terminal_state_not_stuck_fetching(qapp, monkeypatch):
    """Gdy NonKYC nie zwróci danych, wątek ustawia xtb_market_attempted=True, xtb_market_ok=False
    i HUD nie wisi wiecznie na '(pobieranie)'."""
    from timechain_config import ConfigManager

    cfg = ConfigManager()
    cfg.set("fetch_btc_price", True)
    cfg.set("hud_show_price_core", True)
    cfg.set("hud_show_price_xtb", True)
    cfg.set("fetch_xtb_price", True)
    cfg.set("fetch_xtb_price_opt_in", True)

    sess = _MapSession({
        NONKYC_XBT_USDT_TICKER: _Resp(200, {}),
        NONKYC_LEGACY_BTCB2_USDT_TICKER: _Resp(200, {}),
    })
    monkeypatch.setattr(cfg, "get_requests_session", lambda *a, **k: sess)
    monkeypatch.setattr(time, "sleep", lambda s: None)

    class _Parent:
        pass

    parent = _Parent()
    parent.config = cfg
    parent.pyblock_data = {}

    cls = getattr(timechain_app_qt, "_REAL_APIFetchThread", None) or timechain_app_qt.APIFetchThread
    th = cls()
    th.parent = lambda: parent
    emitted = []
    th.data_received.connect(lambda h, hs, d: emitted.append(dict(d)))
    th.run()

    assert emitted, "APIFetchThread powinien wyemitować wynik"
    payload = emitted[-1]
    assert payload.get("xtb_market_attempted") is True
    assert payload.get("xtb_market_ok") is False
    assert not payload.get("price_usd_xtb")

    # Weryfikacja renderowania HUD: stan końcowy po błędzie NIE pokazuje '(pobieranie)'
    w = TimechainWidgetQt()
    try:
        w.config.set("widget_template", "3d_glass_plate")
        w.config.set("hud_show_price_xtb", True)
        w.config.set("fetch_xtb_price", True)
        w.config.set("fetch_xtb_price_opt_in", True)
        w.on_data_received(984830, "0" * 16 + "ab" * 24, payload)
        assert w.pyblock_data.get("xtb_market_attempted") is True
        assert w.pyblock_data.get("xtb_market_ok") is False

        drawn_texts = []
        orig_draw_hud = w.canvas_widget._draw_hud_text

        def _spy_draw_hud(painter, rect, flags, text, *args, **kwargs):
            drawn_texts.append(str(text))
            return orig_draw_hud(painter, rect, flags, text, *args, **kwargs)

        monkeypatch.setattr(w.canvas_widget, "_draw_hud_text", _spy_draw_hud)
        pix = QPixmap(500, 420)
        pix.fill(Qt.transparent)
        w.canvas_widget.render(pix)

        xtb_lines = [t for t in drawn_texts if t.startswith("XTB:  ")]
        assert xtb_lines, f"Brak linii XTB na HUD: {drawn_texts}"
        assert not any("pobieranie" in t.lower() or "fetching" in t.lower() for t in xtb_lines), (
            f"Linia XTB utknęła w stanie pobierania: {xtb_lines}"
        )
    finally:
        w.close()


def test_pyblock_empty_catalog_hidden_on_hud(qapp, monkeypatch):
    """Gdy katalog PyBLØCK ma approx_xbt=null (xtb_quote_ok=False), HUD nie zaśmieca się pustym 'katalog PyBLØCK: —'."""
    w = TimechainWidgetQt()
    try:
        w.config.set("widget_template", "3d_glass_plate")
        w.config.set("hud_show_price_blake2b", True)
        w.pyblock_data = {
            "price_usd": 44952.0,
            "sats_per_usd": 2224,
            "xtb_quote_ok": False,
            "xtb_sats_per_coin": 0,
            "price_usd_xtb": 123.86,
            "xtb_market_attempted": True,
            "xtb_market_ok": True,
        }
        assert w._has_pyblock_catalog_quote() is False

        drawn_texts = []
        orig_draw_hud = w.canvas_widget._draw_hud_text

        def _spy(painter, rect, flags, text, *args, **kwargs):
            drawn_texts.append(str(text))
            return orig_draw_hud(painter, rect, flags, text, *args, **kwargs)

        monkeypatch.setattr(w.canvas_widget, "_draw_hud_text", _spy)
        pix = QPixmap(500, 420)
        pix.fill(Qt.transparent)
        w.canvas_widget.render(pix)

        assert not any("katalog PyBL" in t for t in drawn_texts), (
            f"Pusty katalog PyBLØCK nie powinien być malowany na HUD: {drawn_texts}"
        )
        assert any("XTB:  $123.86" in t for t in drawn_texts)

        # Gdy realny kurs katalogu jest dostępny, linia pojawia się czysto
        drawn_texts.clear()
        w.pyblock_data["xtb_quote_ok"] = True
        w.pyblock_data["xtb_sats_per_coin"] = 363450
        assert w._has_pyblock_catalog_quote() is True
        w.canvas_widget.render(pix)
        assert any("katalog PyBLØCK: 363,450 sats/XBT" in t for t in drawn_texts)
    finally:
        w.close()


def test_abbreviate_hashes_and_dedupe_hud_watermark_lines():
    h_xtb = "000000000000000002c8b6361370349c99b8049535bf7dca89732a2d0a571662"
    h_btc = "000000000000000000016492f9db89bddbdcacce260d9fb2ebc2765522793a31"

    short_xtb = abbreviate_hashes_for_hud(f"XTB: 984830 | Hash XTB: {h_xtb}")
    assert h_xtb not in short_xtb
    assert "00000000…0a571662" in short_xtb

    items = [
        (1, "adepthus-was-here @ timechain Seal: 0x9cef7c63f05efd5f 7a76A10f", "center"),
        (2, "5 grudnia 2026 01:19:19 | ₿eattime @055 | XTB: 984830", "center"),
        (3, f"XTB: 984830 | Hash XTB: {h_xtb}", "center"),
        (5, f"BTC: 978807 | Hash BTC: {h_btc}", "center"),
        (6, "05.12.2026 01:19:19 Beattime @055 XTB: 984830", "center"),
    ]
    deduped = dedupe_hud_watermark_items(items)
    nums = [n for n, _, _ in deduped]
    assert nums == [1, 2, 3, 5], f"Duplikat linii 6 powinien zostać usunięty, otrzymano: {deduped}"


def test_offscreen_render_registers_hash_copy_zones_and_l3_inside_bounds(qapp):
    """Render offscreen 3d_glass_plate rejestruje strefy kopiowania pełnych hashy i nie rzuca wyjątków."""
    w = TimechainWidgetQt()
    try:
        h_xtb = "000000000000000002c8b6361370349c99b8049535bf7dca89732a2d0a571662"
        h_btc = "000000000000000000016492f9db89bddbdcacce260d9fb2ebc2765522793a31"
        w.config.set("widget_template", "3d_glass_plate")
        w.config.set("widget_scale_factor", 1.0)
        w.config.set("hud_show_l3_data", True)
        w.config.set("hud_show_ecm", True)
        w.config.set("hud_show_watermark", True)
        w.config.set("display_full_hash", True)
        w.config.set("line_6_enabled", True)
        w.blockheight = 984830
        w.blockhash = h_xtb
        w.blockheight_b = 978807
        w.blockhash_b = h_btc
        w.seal_id = "0x9cef7c63f05efd5f"
        w.pyblock_data = {
            "price_usd": 44952.0,
            "sats_per_usd": 2224,
            "price_usd_xtb": 123.86,
            "xtb_market_attempted": True,
            "xtb_market_ok": True,
            "xtb_quote_ok": False,
            "fee_fastest": 16,
            "fee_halfhour": 15,
            "fee_hour": 13,
            "mempool_tx_count": 102255,
            "mempool_vsize_mb": 38.9,
            "weather": {
                "city": "Warszawa",
                "forecast": [
                    {"day_idx": 5, "icon": "🌧", "temp_max": 3, "temp_min": 1},
                    {"day_idx": 6, "icon": "❄️", "temp_max": 2, "temp_min": 1},
                    {"day_idx": 0, "icon": "🌧", "temp_max": 1, "temp_min": 0},
                    {"day_idx": 1, "icon": "❄️", "temp_max": 3, "temp_min": -2},
                ],
            },
        }
        w.adjust_window_size()
        w.show()
        qapp.processEvents()
        pix = w.grab()
        assert not pix.isNull()
        assert pix.width() > 300 and pix.height() > 250

        zones = w.canvas_widget._hud_copy_zones
        labels = {lbl: val for _, lbl, val in zones}
        assert labels.get("Hash XTB") == h_xtb
        assert labels.get("Hash BTC") == h_btc
        assert labels.get("Seal") == "0x9cef7c63f05efd5f"

        # Sprawdź, że hover nad strefą Hash XTB zwraca właściwą strefę
        xtb_rect = next(r for r, lbl, _ in zones if lbl == "Hash XTB")
        center = QPoint(int(xtb_rect.center().x()), int(xtb_rect.center().y()))
        found = w.canvas_widget._get_hovered_copy_zone(center)
        assert found is not None and found[1] == "Hash XTB" and found[2] == h_xtb
    finally:
        w.close()
