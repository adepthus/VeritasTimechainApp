# -*- coding: utf-8 -*-
"""P1-4: timestamp_engine kieruje ruch przez Tor gdy jest włączony; GUI nie blokuje się na sieci."""
import time

import pytest

import timestamp_engine as tse

TOR = {"tor_enabled": True, "tor_proxy_host": "127.0.0.1", "tor_proxy_port": 9150}


def test_session_uses_tor_for_external_hosts():
    s = tse.get_http_session("https://a.pool.opentimestamps.org/digest", TOR)
    assert s.proxies.get("https") == "socks5h://127.0.0.1:9150"
    assert s.proxies.get("http") == "socks5h://127.0.0.1:9150"


def test_session_direct_for_localhost_rpc():
    s = tse.get_http_session("http://127.0.0.1:8332", TOR)
    assert not s.proxies


def test_onion_forced_through_tor_even_if_disabled():
    s = tse.get_http_session("http://abcdefghijklmnop.onion:8332", {"tor_enabled": False})
    assert s.proxies.get("http", "").startswith("socks5h://")


def test_no_proxy_when_tor_disabled():
    s = tse.get_http_session("https://freetsa.org/tsr", {"tor_enabled": False})
    assert not s.proxies


def test_fallback_to_last_config_manager(qapp):
    from timechain_config import ConfigManager
    cfg = ConfigManager()
    cfg.set("tor_enabled", True)
    cfg.set("tor_proxy_port", 9050)
    s = tse.get_http_session("https://freetsa.org/tsr")
    assert s.proxies.get("https") == "socks5h://127.0.0.1:9050"


class _Resp:
    status_code = 503
    content = b""


def _record_session_posts(monkeypatch):
    seen = []

    def fake_post(self, url, **kw):
        seen.append((url, dict(self.proxies)))
        return _Resp()

    monkeypatch.setattr("requests.Session.post", fake_post)
    monkeypatch.setattr("requests.post", lambda *a, **k: pytest.fail("raw requests.post bypasses Tor"))
    return seen


def test_rfc3161_submit_goes_through_tor(tmp_path, monkeypatch):
    seen = _record_session_posts(monkeypatch)
    f = tmp_path / "x.bin"
    f.write_bytes(b"data")
    assert tse.submit_to_rfc3161(str(f), "https://freetsa.org/tsr", config=TOR) is None
    assert seen and seen[0][1].get("https") == "socks5h://127.0.0.1:9150"


def test_ots_submit_goes_through_tor_on_both_paths(tmp_path, monkeypatch):
    seen = _record_session_posts(monkeypatch)
    f = tmp_path / "x.bin"
    f.write_bytes(b"data")
    for has_lib in (True, False):
        monkeypatch.setitem(tse._OPTIONAL_DEPENDENCIES, "opentimestamps", has_lib)
        monkeypatch.setitem(tse._OPTIONAL_DEPENDENCIES, "requests", True)
        if has_lib:
            pytest.importorskip("opentimestamps")
        assert tse.submit_to_ots(str(f), "https://a.pool.opentimestamps.org", config=TOR) is None
    assert len(seen) == 2
    assert all(p.get("https") == "socks5h://127.0.0.1:9150" for _, p in seen)
    assert all(u.endswith("/digest") for u, _ in seen)


def test_network_task_runs_off_gui_thread(qapp):
    import threading
    from qt_dialogs import start_network_task
    gui_thread = threading.get_ident()
    result = {}

    def slow():
        result["worker"] = threading.get_ident()
        time.sleep(0.05)
        return 42

    start_network_task(slow, lambda ok, v: result.update(ok=ok, value=v, cb=threading.get_ident()))
    deadline = time.monotonic() + 5
    while "value" not in result and time.monotonic() < deadline:
        qapp.processEvents()
        time.sleep(0.01)
    assert result.get("ok") is True and result.get("value") == 42
    assert result["worker"] != gui_thread
    assert result["cb"] == gui_thread
