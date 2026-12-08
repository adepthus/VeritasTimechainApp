# -*- coding: utf-8 -*-
"""
Veritas Protocol — High-Performance Internationalization (i18n) Engine
========================================================================
Lightweight, thread-safe, zero-external-dependency translation manager
supporting 7 European & Global languages:
  - pl: Polski (Polish - Base)
  - en: English (Global Standard)
  - es: Español (Spanish)
  - fr: Français (French)
  - de: Deutsch (German)
  - nl: Nederlands (Dutch)
  - sv: Svenska (Swedish)

Features:
  - O(1) in-memory dictionary cache with thread-safe locking
  - Robust Fallback Chain: Requested Lang -> English (en) -> Polish (pl) -> Default/Key
  - Zero-Crash Guarantee: Missing keys or malformed params never raise exceptions
  - Real-time Qt Signal notification on language changes (`language_changed`)
  - Full variable interpolation: _t("msg.hello", name="Satoshi")
  - Automatic OS locale detection (POSIX, Windows 11, macOS)
  - Self-diagnostic and matrix verification capabilities
"""

import os
import sys
import json
import logging
import threading
import locale
import inspect
import weakref
from typing import Dict, Any, Optional, List, Tuple


SUPPORTED_LANGUAGES = {
    "pl": "Polski (Polish)",
    "en": "English",
    "es": "Español (Spanish)",
    "fr": "Français (French)",
    "de": "Deutsch (German)",
    "nl": "Nederlands (Dutch)",
    "sv": "Svenska (Swedish)"
}

DEFAULT_FALLBACK_CHAIN = ["en", "pl"]


def _get_locales_dir() -> str:
    """Zwraca ścieżkę do katalogu locales, obsługując środowisko deweloperskie i PyInstaller."""
    if hasattr(sys, "_MEIPASS"):
        loc_dir = os.path.join(sys._MEIPASS, "locales")
        if os.path.isdir(loc_dir):
            return loc_dir

    try:
        from veritas_desktop._paths import repo_root as _pkg_repo_root
        base_dir = str(_pkg_repo_root())
    except ImportError:
        base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
    loc_dir = os.path.join(base_dir, "locales")
    if os.path.isdir(loc_dir):
        return loc_dir

    # Sprawdź katalog nadrzędny
    parent_loc = os.path.join(os.path.dirname(base_dir), "locales")
    if os.path.isdir(parent_loc):
        return parent_loc

    return loc_dir


class I18nSignalEmitter:
    """Lekki emiter sygnału zmiany języka dla PyQt5 (jeśli dostępne) lub mechanizmu callback."""
    def __init__(self):
        self._callbacks: List[Any] = []
        self._qt_signal = None
        self._init_qt()

    def _init_qt(self):
        try:
            from PyQt5.QtCore import QObject, pyqtSignal
            class _QtI18nSignal(QObject):
                language_changed = pyqtSignal(str)
            self._qt_obj = _QtI18nSignal()
            self._qt_signal = self._qt_obj.language_changed
        except Exception:
            self._qt_obj = None
            self._qt_signal = None

    @property
    def language_changed(self):
        return self._qt_signal

    # FIX (shutdown 0xC0000005): metody związane (np. dialog._on_language_changed)
    # trzymamy przez weakref.WeakMethod. Silna referencja w globalnym singletonie
    # utrzymywała przy życiu każdy otwarty LiveCustomizerDialog aż do finalizacji
    # interpretera — wtedy wrapper sip niszczył widget już PO QApplication
    # (access violation w sip.pyd). Zwykłe funkcje/lambdy zostają silne.
    @staticmethod
    def _ref(callback):
        if inspect.ismethod(callback):
            return weakref.WeakMethod(callback)
        return callback

    @staticmethod
    def _deref(entry):
        if isinstance(entry, weakref.WeakMethod):
            return entry()
        return entry

    def connect(self, callback):
        if callback not in [self._deref(e) for e in self._callbacks]:
            self._callbacks.append(self._ref(callback))

    def disconnect(self, callback):
        self._callbacks = [e for e in self._callbacks
                           if self._deref(e) is not None and self._deref(e) != callback]

    def emit(self, lang_code: str):
        # FIX (audyt V3/V2): globalny sygnał Qt może trzymać połączenia do widgetów
        # zniszczonych wcześniej (dangling C++ receivers) — emisja wtedy kończy się
        # NATYWNYM access violation, którego nie złapie żaden try/except Pythona.
        # Emituj po Qt tylko gdy żyje instancja QCoreApplication; callbacki
        # czysto-Pythonowe działają zawsze.
        if self._qt_signal is not None:
            app_alive = False
            try:
                from PyQt5.QtCore import QCoreApplication
                app_alive = QCoreApplication.instance() is not None
            except Exception:
                app_alive = True  # brak PyQt w środowisku → nie blokuj ścieżki
            if app_alive:
                try:
                    self._qt_signal.emit(lang_code)
                except Exception as e:
                    logging.debug(f"[i18n] Błąd emisji sygnału Qt: {e}")
            else:
                logging.debug("[i18n] QCoreApplication nie istnieje — pomijam emisję sygnału Qt.")

        for entry in list(self._callbacks):
            cb = self._deref(entry)
            if cb is None:  # właściciel metody już zebrany przez GC
                try:
                    self._callbacks.remove(entry)
                except ValueError:
                    pass
                continue
            try:
                cb(lang_code)
            except Exception as e:
                logging.error(f"[i18n] Błąd w callbacku zmiany języka: {e}")


class I18nEngine:
    """Główny wielowątkowy silnik lokalizacji i tłumaczeń Veritas Timechain."""

    _instance = None
    _lock = threading.Lock()

    def __init__(self, locales_dir: Optional[str] = None):
        self.locales_dir = locales_dir or _get_locales_dir()
        self._dictionaries: Dict[str, Dict[str, str]] = {}
        self._current_lang = "pl"
        self._engine_lock = threading.Lock()
        self.signals = I18nSignalEmitter()
        self._load_all_dictionaries()
        self._detect_initial_language()

    @classmethod
    def get_instance(cls) -> 'I18nEngine':
        with cls._lock:
            if cls._instance is None:
                cls._instance = cls()
            return cls._instance

    def _detect_initial_language(self):
        """Wykrywa język systemu operacyjnego z bezpiecznym fallbackiem."""
        try:
            sys_lang, _ = locale.getlocale()
            if not sys_lang:
                sys_lang = os.environ.get("LC_ALL") or os.environ.get("LANG") or ""
            if sys_lang:
                lang_prefix = sys_lang[:2].lower()
                if lang_prefix in SUPPORTED_LANGUAGES:
                    self._current_lang = lang_prefix
                    return
        except Exception:
            pass
        self._current_lang = "pl"

    def _load_dictionary_file(self, lang_code: str) -> Dict[str, str]:
        """Wczytuje słownik JSON dla podanego kodu języka."""
        json_path = os.path.join(self.locales_dir, f"{lang_code}.json")
        if not os.path.exists(json_path):
            logging.debug(f"[i18n] Plik słownika nie istnieje: {json_path}")
            return {}

        try:
            with open(json_path, "r", encoding="utf-8") as f:
                data = json.load(f)
                if isinstance(data, dict):
                    # Spłaszcz zagnieżdżone słowniki do postaci klucz.podklucz jeśli występują
                    flat = {}
                    self._flatten_dict(data, "", flat)
                    return flat
        except Exception as e:
            logging.error(f"[i18n] Błąd parsowania słownika {json_path}: {e}")
        return {}

    def _flatten_dict(self, d: dict, prefix: str, out: dict):
        for k, v in d.items():
            full_key = f"{prefix}.{k}" if prefix else k
            if isinstance(v, dict):
                self._flatten_dict(v, full_key, out)
            else:
                out[full_key] = str(v)

    def _load_all_dictionaries(self):
        """Wczytuje wszystkie wspierane słowniki do szybkiej pamięci RAM."""
        with self._engine_lock:
            for code in SUPPORTED_LANGUAGES:
                self._dictionaries[code] = self._load_dictionary_file(code)

    def set_language(self, lang_code: str) -> bool:
        """Ustawia bieżący język aplikacji i powiadamia wszystkie widoki."""
        lang_code = (lang_code or "").lower().strip()
        if lang_code not in SUPPORTED_LANGUAGES:
            logging.warning(f"[i18n] Próba ustawienia nieobsługiwanego języka '{lang_code}'. Używam 'pl'.")
            lang_code = "pl"

        with self._engine_lock:
            # Upewnij się, że słownik jest wczytany
            if not self._dictionaries.get(lang_code):
                self._dictionaries[lang_code] = self._load_dictionary_file(lang_code)
            self._current_lang = lang_code

        logging.info(f"[i18n] Zmieniono język aplikacji na: {lang_code} ({SUPPORTED_LANGUAGES[lang_code]})")
        self.signals.emit(lang_code)
        return True

    def get_current_language(self) -> str:
        with self._engine_lock:
            return self._current_lang

    def get_language_name(self, lang_code: Optional[str] = None) -> str:
        code = lang_code or self.get_current_language()
        return SUPPORTED_LANGUAGES.get(code, code)

    def get_supported_languages(self) -> Dict[str, str]:
        return dict(SUPPORTED_LANGUAGES)

    def translate(self, key: str, default: Optional[str] = None, **kwargs) -> str:
        """
        Zwraca przetłumaczony ciąg znaków z łańcuchem fallbacku O(1) i bezpieczną interpolacją parametrów.
        Łańcuch fallbacku: Current Lang -> en -> pl -> default -> key
        """
        if not key:
            return default or ""

        with self._engine_lock:
            cur_lang = self._current_lang
            dict_cur = self._dictionaries.get(cur_lang, {})

            # 1. Sprawdź bieżący język
            template = dict_cur.get(key)

            # 2. Fallback do kolejnych języków
            if template is None:
                for fb_lang in DEFAULT_FALLBACK_CHAIN:
                    if fb_lang != cur_lang:
                        dict_fb = self._dictionaries.get(fb_lang, {})
                        if key in dict_fb:
                            template = dict_fb[key]
                            break

            # 3. Fallback do default lub do klucza
            if template is None:
                template = default if default is not None else key

        # 4. Interpolacja parametrów {param}
        if kwargs:
            try:
                return template.format(**kwargs)
            except Exception as e:
                # Bezpieczny fallback: prosta podmiana tekstowa w razie błędu formatowania
                res = template
                for pk, pv in kwargs.items():
                    res = res.replace(f"{{{pk}}}", str(pv))
                return res

        return template

    def reload(self):
        """Przeładowuje wszystkie słowniki z dysku."""
        self._load_all_dictionaries()
        logging.info("[i18n] Przeładowano wszystkie słowniki językowe.")

    def validate_locales(self) -> Dict[str, Any]:
        """Audyt spójności: weryfikuje kompletność kluczy we wszystkich 7 językach."""
        self.reload()
        all_keys = set()
        with self._engine_lock:
            for code, d in self._dictionaries.items():
                all_keys.update(d.keys())

            missing_report = {}
            for code in SUPPORTED_LANGUAGES:
                d = self._dictionaries.get(code, {})
                missing = all_keys - set(d.keys())
                missing_report[code] = {
                    "total_keys": len(d),
                    "missing_count": len(missing),
                    "missing_keys": sorted(list(missing))
                }

        return {
            "total_unique_keys": len(all_keys),
            "supported_languages": list(SUPPORTED_LANGUAGES.keys()),
            "languages": missing_report,
            "is_complete": all(v["missing_count"] == 0 for v in missing_report.values())
        }


# --- Global Helper Functions ---

def _t(key: str, default: Optional[str] = None, **kwargs) -> str:
    """Główna funkcja tłumacząca (skrócona notacja standardowa)."""
    return I18nEngine.get_instance().translate(key, default=default, **kwargs)


def t(key: str, default: Optional[str] = None, **kwargs) -> str:
    """Alias dla _t."""
    return _t(key, default=default, **kwargs)


def tr(key: str, default: Optional[str] = None, **kwargs) -> str:
    """Alias kompatybilny z konwencją Qt tr()."""
    return _t(key, default=default, **kwargs)


def get_current_language() -> str:
    return I18nEngine.get_instance().get_current_language()


def set_language(lang_code: str) -> bool:
    return I18nEngine.get_instance().set_language(lang_code)


def get_supported_languages() -> Dict[str, str]:
    return I18nEngine.get_instance().get_supported_languages()
