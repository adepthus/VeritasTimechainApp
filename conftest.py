# -*- coding: utf-8 -*-
# Veritas Timechain Suite — OFICJALNY conftest testowy (audyt V3)
# ================================================================
# Gwarancje dla KAŻDEGO testu:
#   1. Izolowany katalog użytkownika (APPDATA/HOME/USERPROFILE → tmp_path) —
#      testy NIGDY nie dotykają prawdziwych sekretów ani configu (V5).
#   2. Zablokowane sockety poza localhost (fast-offline, determinizm sieci).
#   3. Normalizacja Qt: offscreen + QT_SCALE_FACTOR=1 (R5: DPR 150% na Windows).
#   4. Belt&braces po V1/V2: wyłączony hotkey-listener i neutralizowany sygnał
#      Qt i18n (nawet po fixach kodu — tanie ubezpieczenie w warstwie testowej).
import os
import sys
import json
import socket

# Host APPDATA before the per-test home redirect. Windows user-site (embit)
# lives under the real APPDATA; CHECK-V1 subprocesses restore it.
_HOST_APPDATA = os.environ.get("APPDATA", "")

_ROOT = os.path.dirname(os.path.abspath(__file__))
_SRC = os.path.join(_ROOT, "src")
if _SRC not in sys.path:
    sys.path.insert(0, _SRC)
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

import veritas_desktop  # noqa: E402
veritas_desktop.install_legacy_import_aliases()

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("QT_SCALE_FACTOR", "1")
os.environ.setdefault("VERITAS_HEADLESS_TESTING", "1")

_REAL_CONNECT = socket.socket.connect


def _guarded_connect(self, address):
    host = address[0] if isinstance(address, tuple) else str(address)
    if isinstance(host, str) and host in ("127.0.0.1", "localhost", "::1"):
        return _REAL_CONNECT(self, address)
    raise OSError(f"[conftest] Sieć zablokowana w sandboxie testowym: {address!r}")


socket.socket.connect = _guarded_connect

import pytest  # noqa: E402


@pytest.fixture(scope="session")
def qapp():
    """Jedna instancja QApplication na sesję testową.
    FIX (sesja /7777): konstrukcja QMainWindow bez żywego QCoreApplication
    kończy się natywnym fail-fastem (0xC0000409) przy GC/teardown — każdy
    test dotykający widgetów MUSI przyjąć ten fixture."""
    from PyQt5.QtWidgets import QApplication
    app = QApplication.instance()
    if app is None:
        app = QApplication([])
    yield app


def pytest_sessionfinish(session, exitstatus):
    """FIX (shutdown 0xC0000005 w sip.pyd po "N passed"): niszczymy pozostawione
    przez testy okna top-level utworzone z Pythona, póki QApplication jeszcze żyje.
    Bez tego były niszczone dopiero przy finalizacji interpretera w przypadkowej
    kolejności względem QApplication (globalna zmienna modułu testowego) — sip
    odwoływał się do zwolnionej pamięci. Odpowiednik sprzątania z pytest-qt."""
    if "PyQt5.QtWidgets" not in sys.modules:
        return
    import gc
    from PyQt5 import sip
    from PyQt5.QtCore import QEvent
    from PyQt5.QtWidgets import QApplication
    app = QApplication.instance()
    if app is None:
        return
    for w in app.topLevelWidgets():
        try:
            if sip.ispycreated(w) and not sip.isdeleted(w):
                w.close()
                w.deleteLater()
        except RuntimeError:
            pass
    app.sendPostedEvents(None, QEvent.DeferredDelete)
    gc.collect()


_ACTIVE_TEST_MAIN_WIDGETS = []


def _cleanup_tracked_main_widgets() -> None:
    """Close and delete TimechainWidgetQt instances created in the current test via Qt C++ order.

    Prevents cyclic Python GC from destroying unclosed QMainWindow/QOpenGLWidget/QStyleSheetStyle
    trees out of order mid-session (which deterministically SIGSEGVs Qt5 offscreen on Linux Py3.10).
    """
    if not _ACTIVE_TEST_MAIN_WIDGETS:
        return
    refs = list(_ACTIVE_TEST_MAIN_WIDGETS)
    _ACTIVE_TEST_MAIN_WIDGETS.clear()
    if "PyQt5.QtWidgets" not in sys.modules:
        return
    try:
        from PyQt5 import sip
        from PyQt5.QtCore import QEvent
        from PyQt5.QtWidgets import QApplication
    except Exception:
        return
    app = QApplication.instance()
    for ref in refs:
        w = ref()
        if w is None:
            continue
        try:
            if not sip.isdeleted(w):
                w.close()
                w.deleteLater()
        except RuntimeError:
            pass
    if app is not None:
        try:
            app.sendPostedEvents(None, QEvent.DeferredDelete)
        except RuntimeError:
            pass


@pytest.fixture(autouse=True)
def _isolated_user_home(tmp_path, monkeypatch):
    """Każdy test dostaje własny, pusty 'profil użytkownika' (V5) oraz izolowany backend keyring."""
    fake_home = str(tmp_path / "home")
    app_dir = os.path.join(fake_home, ".TimechainWidget")
    os.makedirs(app_dir, exist_ok=True)

    monkeypatch.setenv("APPDATA", fake_home)
    monkeypatch.setenv("HOME", fake_home)
    monkeypatch.setenv("USERPROFILE", fake_home)

    prev_keyring = None
    _kr_mod = None
    try:
        import keyring as _kr_mod
        from keyring.backend import KeyringBackend as _KeyringBackend
        from keyring.errors import PasswordDeleteError as _PasswordDeleteError

        class _InMemoryKeyring(_KeyringBackend):
            priority = 10

            def __init__(self):
                self._store = {}

            def get_password(self, service, username):
                return self._store.get((service, username))

            def set_password(self, service, username, password):
                self._store[(service, username)] = password

            def delete_password(self, service, username):
                if (service, username) not in self._store:
                    raise _PasswordDeleteError(f"{service}/{username} not found")
                del self._store[(service, username)]

        prev_keyring = _kr_mod.get_keyring()
        _kr_mod.set_keyring(_InMemoryKeyring())
    except Exception:
        prev_keyring = None
        _kr_mod = None

    # Seed konfiguracji: audio wyłączone (testy widgetów nie odpalają WASAPI),
    # onboarding ukończony (brak kreatora), reszta z defaultów ConfigManagera.
    seed = {
        "version": "21.7.0",
        "first_run_completed": True,
        "app_mode": "full",
        "audio_reactive_enabled": False,
    }
    with open(os.path.join(app_dir, "timechain_config_v15.json"), "w", encoding="utf-8") as f:
        json.dump(seed, f)

    try:
        yield fake_home
    finally:
        _cleanup_tracked_main_widgets()
        if _kr_mod is not None and prev_keyring is not None:
            try:
                _kr_mod.set_keyring(prev_keyring)
            except Exception:
                pass


# ---------------------------------------------------------------------------
# Belt & braces (aktywne globalnie, tanie, niezależne od fixów V1/V2 w kodzie)
# ---------------------------------------------------------------------------

def _pytest_configure_disable_hotkeys():
    pass


try:
    import timechain_app_qt as _app  # noqa: E402
    try:
        import weakref as _weakref
        _orig_tw_init = _app.TimechainWidgetQt.__init__

        def _tracked_tw_init(self, *a, **k):
            _orig_tw_init(self, *a, **k)
            _ACTIVE_TEST_MAIN_WIDGETS.append(_weakref.ref(self))

        _app.TimechainWidgetQt.__init__ = _tracked_tw_init
        _app.TimechainWidgetQt.start_hotkey_listener = lambda self: None
        _app.TimechainWidgetQt.check_dependencies = lambda self: None
        _app.TimechainWidgetQt.check_first_run_onboarding = lambda self: None
        _app.TimechainWidgetQt._warn_security_fallback = lambda self: None
    except Exception:
        pass

    try:
        from PyQt5.QtWidgets import QMessageBox
        QMessageBox.information = lambda *a, **k: QMessageBox.Ok
        QMessageBox.warning = lambda *a, **k: QMessageBox.Ok
        QMessageBox.critical = lambda *a, **k: QMessageBox.Ok
        QMessageBox.question = lambda *a, **k: QMessageBox.Yes
    except Exception:
        pass

    # Hermetyzność pakietu (V3): ambientowe podsystemy o skutkach ubocznych
    # (wątki sieciowe / WASAPI / przechwytywanie ekranu / harmonogram kurantów)
    # są zaślepiane GLOBALNIE — ich prawdziwe pokrycie żyje w dedykowanych
    # modułach testowych (bramka opt-in VERITAS_AUDIO_TESTS=1).
    class _Noop:
        def __init__(self, *a, **k):
            pass

        def __getattr__(self, name):
            def _noop(*a, **k):
                return None
            return _noop

    class _DummyAPIFetchThread(_Noop):
        def __init__(self, parent=None):
            self.data_received = type("Sig", (), {"connect": lambda s, f: None})()

        def isRunning(self):
            return False

        def start(self):
            pass

        def quit(self):
            pass

        def terminate(self):
            pass

    class _DummyAudioEngine(_Noop):
        force_synthetic = False

        def __init__(self, *a, **k):
            self.u_waveform = None
            self.u_spectrum = None

        def get_raw_spectrum(self):
            return None

        def get_uniforms(self):
            return {"u_bass": 0.0, "u_mid": 0.0, "u_treble": 0.0,
                    "u_beat": 0.0,
                    "u_waveform": [0.0] * 64, "u_spectrum": [0.0] * 16}

        def is_alive(self):
            return False

    # Oryginał zostaje dostępny dla testów, które podają własną sesję nagrywającą
    # (bez prawdziwej sieci), np. test_nonkyc_opt_in.py.
    _app._REAL_APIFetchThread = _app.APIFetchThread
    _app.APIFetchThread = _DummyAPIFetchThread
    _app.CaptureManager = _Noop

    try:
        import sound_engine as _se  # noqa: E402
        _se.ChimeScheduler = _Noop
    except Exception:
        pass

    try:
        import audio_reactive as _ar  # noqa: E402
        _ar.AudioEngine = _DummyAudioEngine
    except Exception:
        pass
except Exception:
    pass

try:
    import i18n_engine as _i18n  # noqa: E402
    _orig_emitter_init = _i18n.I18nSignalEmitter.__init__

    def _safe_emitter_init(self, *a, **k):
        _orig_emitter_init(self, *a, **k)
        self._qt_signal = None

    _i18n.I18nSignalEmitter.__init__ = _safe_emitter_init
except Exception:
    pass
