# -*- coding: utf-8 -*-
"""NonKYC (BTCB2/USDT) to świadomy opt-in.

(a) domyślnie OFF, (b) „pokazuj” bez „pobieraj” = zero zapytań do giełdy,
(c) opt-in = zapytanie przez sesję z ConfigManager (Tor-aware), (d) migracja
niepotwierdzonego True → OFF. Bez prawdziwej sieci (sesja nagrywająca).
"""
import json
import time

import pytest

NONKYC_BODY = {
    "ticker_id": "BTCB2_USDT",
    "base_currency": "BTCB2",
    "target_currency": "USDT",
    "last_price": "608.62",
}


class _Resp:
    def __init__(self, status, body=None):
        self.status_code = status
        self._body = body
        self.text = json.dumps(body) if body is not None else ""

    def json(self):
        if self._body is None:
            raise ValueError("no body")
        return self._body


class _RecordingSession:
    def __init__(self):
        self.urls = []
        self.proxies = {}

    def get(self, url, timeout=None, **kw):
        self.urls.append(str(url))
        if "nonkyc" in str(url):
            return _Resp(200, NONKYC_BODY)
        if str(url).startswith("https://1.1.1.1"):
            return _Resp(200, {})
        return _Resp(503)


def _config():
    from timechain_config import ConfigManager
    return ConfigManager()


def _real_fetch_thread_cls():
    """conftest podmienia timechain_app_qt.APIFetchThread na zaślepkę (hermetyczność);
    tu potrzebujemy prawdziwej klasy, ale z sesją nagrywającą zamiast sieci."""
    import timechain_app_qt
    cls = getattr(timechain_app_qt, "_REAL_APIFetchThread", None) or timechain_app_qt.APIFetchThread
    assert hasattr(cls, "run") and cls.__module__ in ("timechain_app_qt", "veritas_desktop.ui.timechain_app_qt"), "brak prawdziwej klasy APIFetchThread"
    return cls


def _run_fetch_thread(cfg, monkeypatch):
    import pyblock_quote
    import timechain_app_qt

    sess = _RecordingSession()
    calls = {"n": 0}
    real_fetch = pyblock_quote.fetch_nonkyc_xtb_last

    def counting_fetch(session, timeout=5):
        calls["n"] += 1
        return real_fetch(session, timeout=timeout)

    monkeypatch.setattr(pyblock_quote, "fetch_nonkyc_xtb_last", counting_fetch)
    monkeypatch.setattr(cfg, "get_requests_session", lambda *a, **k: sess)
    monkeypatch.setattr(time, "sleep", lambda s: None)

    class _Parent:
        pass

    parent = _Parent()
    parent.config = cfg
    parent.pyblock_data = {}
    th = _real_fetch_thread_cls()()
    th.parent = lambda: parent
    got = []
    th.data_received.connect(lambda h, hs, d: got.append(dict(d)))
    th.run()
    return sess, calls["n"], got


def _market_on(cfg):
    # warstwa rynkowa aktywna, żeby gałąź cen faktycznie się wykonała
    cfg.set("fetch_btc_price", True)
    cfg.set("hud_show_price_core", True)
    cfg.set("hud_show_price_xtb", True)


def test_nonkyc_default_off(qapp):
    from pyblock_quote import nonkyc_fetch_enabled
    cfg = _config()
    defaults = cfg.get_default_config()
    assert defaults["fetch_xtb_price"] is False
    assert defaults["fetch_xtb_price_opt_in"] is False
    assert cfg.get("fetch_xtb_price") is False
    assert nonkyc_fetch_enabled(cfg) is False
    assert cfg.nonkyc_fetch_enabled() is False


def test_nonkyc_show_on_fetch_off_makes_zero_requests(qapp, monkeypatch):
    cfg = _config()
    _market_on(cfg)
    cfg.set("fetch_xtb_price", False)
    sess, n_fetch, got = _run_fetch_thread(cfg, monkeypatch)
    assert sess.urls, "wątek powinien użyć sesji (mempool), test inaczej nic nie mierzy"
    assert n_fetch == 0
    assert not [u for u in sess.urls if "nonkyc" in u.lower()]
    assert got and not got[-1].get("price_usd_xtb")


def test_nonkyc_fetch_true_without_opt_in_marker_makes_zero_requests(qapp, monkeypatch):
    cfg = _config()
    _market_on(cfg)
    cfg.set("fetch_xtb_price", True)  # np. ręcznie dopisane / stary domyślny zapis
    cfg.set("fetch_xtb_price_opt_in", False)
    sess, n_fetch, _ = _run_fetch_thread(cfg, monkeypatch)
    assert n_fetch == 0
    assert not [u for u in sess.urls if "nonkyc" in u.lower()]


def test_nonkyc_opt_in_fetches_via_config_session(qapp, monkeypatch):
    from pyblock_quote import NONKYC_BTCB2_USDT_TICKER
    cfg = _config()
    _market_on(cfg)
    cfg.set("fetch_xtb_price", True)
    cfg.set("fetch_xtb_price_opt_in", True)
    sess, n_fetch, got = _run_fetch_thread(cfg, monkeypatch)
    assert n_fetch == 1
    assert sess.urls.count(NONKYC_BTCB2_USDT_TICKER) == 1
    assert got and got[-1].get("price_usd_xtb") == pytest.approx(608.62)
    assert got[-1].get("xtb_market_source") == "nonkyc-btcb2-usdt"


def test_nonkyc_session_honours_tor(qapp):
    cfg = _config()
    cfg.set("tor_enabled", True)
    cfg.set("tor_proxy_host", "127.0.0.1")
    cfg.set("tor_proxy_port", 9050)
    sess = cfg.get_requests_session()
    assert sess.proxies.get("https", "").startswith("socks5")
    assert "127.0.0.1:9050" in sess.proxies.get("https", "")


def test_fetch_nonkyc_xtb_last_fail_closed():
    from pyblock_quote import fetch_nonkyc_xtb_last

    class _S:
        def __init__(self, resp):
            self.resp = resp

        def get(self, url, timeout=None):
            return self.resp

    assert fetch_nonkyc_xtb_last(_S(_Resp(200, NONKYC_BODY))) == pytest.approx(608.62)
    assert fetch_nonkyc_xtb_last(_S(_Resp(503))) is None
    assert fetch_nonkyc_xtb_last(_S(_Resp(200, {"ticker_id": "BTC_USDT", "last_price": "1"}))) is None


def _write_config(cfg, **overrides):
    with open(cfg.config_path, "r", encoding="utf-8") as f:
        data = json.load(f)
    data.update(overrides)
    for k in [k for k, v in overrides.items() if v is None]:
        data.pop(k, None)
    with open(cfg.config_path, "w", encoding="utf-8") as f:
        json.dump(data, f)


def test_migration_unconfirmed_true_becomes_off(qapp):
    from timechain_config import ConfigManager
    cfg = _config()
    _write_config(cfg, fetch_xtb_price=True, fetch_xtb_price_opt_in=None)
    cfg2 = ConfigManager()
    assert cfg2.get("fetch_xtb_price") is False
    assert cfg2.nonkyc_fetch_enabled() is False
    with open(cfg2.config_path, "r", encoding="utf-8") as f:
        assert json.load(f).get("fetch_xtb_price") is False  # utrwalone na dysku


def test_migration_keeps_explicit_opt_in(qapp):
    from timechain_config import ConfigManager
    cfg = _config()
    _write_config(cfg, fetch_xtb_price=True, fetch_xtb_price_opt_in=True)
    cfg2 = ConfigManager()
    assert cfg2.get("fetch_xtb_price") is True
    assert cfg2.nonkyc_fetch_enabled() is True
