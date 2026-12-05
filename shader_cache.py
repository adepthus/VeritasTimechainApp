# -*- coding: utf-8 -*-
"""
Veritas Protocol — Persistent Shader Compilation Cache Subsystem (v1.0)
========================================================================
Optymalizuje czas ładowania i przełączania 256 presetów shaderów GFX:
  - Trwały cache wyników kompilacji i walidacji GLSL między sesjami programu
  - Kluczowanie skrótem kryptograficznym SHA-256 (źródło GLSL + identyfikator GPU/sterownika)
  - Bezpieczna persystencja w katalogu ~/.TimechainWidget/shader_cache_v1.json
"""

import os
import json
import hashlib
import logging
import threading
from typing import Dict, Any, Tuple, Optional


class ShaderCompilationCache:
    """Menedżer trwałego cache'u kompilacji shaderów OpenGL."""

    _instance = None
    _lock = threading.Lock()

    @classmethod
    def default_cache_file(cls) -> str:
        base = os.environ.get("APPDATA") or os.environ.get("HOME") or os.path.expanduser("~")
        return os.path.join(base, ".TimechainWidget", "shader_cache_v1.json")

    @property
    def CACHE_FILE(self) -> str:
        return self.default_cache_file()

    def __init__(self, cache_file: Optional[str] = None):
        self.cache_file = cache_file or self.default_cache_file()
        self._cache: Dict[str, Dict[str, Any]] = {}
        self._loaded = False
        self._load()

    @classmethod
    def get_instance(cls) -> 'ShaderCompilationCache':
        with cls._lock:
            if cls._instance is None:
                cls._instance = cls()
            return cls._instance

    def _load(self):
        with self._lock:
            if os.path.exists(self.cache_file):
                try:
                    with open(self.cache_file, "r", encoding="utf-8") as f:
                        self._cache = json.load(f)
                    self._loaded = True
                except Exception as e:
                    logging.debug(f"[ShaderCache] Błąd odczytu pliku cache: {e}")
                    self._cache = {}
            else:
                self._cache = {}
                self._loaded = True

    def save(self):
        with self._lock:
            try:
                os.makedirs(os.path.dirname(self.cache_file), exist_ok=True)
                temp_file = f"{self.cache_file}.tmp"
                with open(temp_file, "w", encoding="utf-8") as f:
                    json.dump(self._cache, f, indent=2)
                os.replace(temp_file, self.cache_file)
            except Exception as e:
                logging.debug(f"[ShaderCache] Błąd zapisu cache'u: {e}")

    @staticmethod
    def compute_key(glsl_code: str, renderer: str = "", extra_params: str = "") -> str:
        """Oblicza 32-bajtowy klucz SHA-256 na podstawie kodu źródłowego i sygnatury GPU."""
        content = f"{glsl_code.strip()}|{renderer.strip()}|{extra_params.strip()}"
        return hashlib.sha256(content.encode('utf-8')).hexdigest()

    def is_shader_known_good(self, glsl_code: str, renderer: str = "") -> Tuple[bool, bool]:
        """
        Sprawdza czy dany kod GLSL znajduje się w cache i czy skompilował się bez błędów.
        Zwraca: (czy_znaleziono_w_cache, czy_jest_poprawny)
        """
        key = self.compute_key(glsl_code, renderer)
        with self._lock:
            entry = self._cache.get(key)
            if entry:
                return True, entry.get("valid", False)
            return False, False

    def record_compilation_result(self, glsl_code: str, is_valid: bool, error_msg: str = "", renderer: str = ""):
        """Zapisuje wynik kompilacji shadera do trwałego cache'u."""
        import time
        key = self.compute_key(glsl_code, renderer)
        with self._lock:
            self._cache[key] = {
                "valid": is_valid,
                "error": error_msg[:300] if error_msg else "",
                "renderer": renderer[:80],
                # FIX: poprzednio odczytywano mtime pliku cache SPRZED tego zapisu
                # (czyli czas POPRZEDNIEGO save(), albo 0 przy pierwszym uruchomieniu)
                # zamiast rzeczywistego czasu tego wpisu — "cached_at" był zawsze
                # jeden zapis "do tyłu" względem prawdy.
                "cached_at": int(time.time())
            }
        self.save()

    def clear_cache(self):
        """Czyści całą zawartość cache'u kompilacji."""
        with self._lock:
            self._cache.clear()
            if os.path.exists(self.cache_file):
                try:
                    os.remove(self.cache_file)
                except Exception:
                    pass

    def get_stats(self) -> Dict[str, Any]:
        """Zwraca metryki telemetryczne cache'u."""
        with self._lock:
            total = len(self._cache)
            valid = sum(1 for v in self._cache.values() if v.get("valid"))
            return {
                "total_cached": total,
                "valid_shaders": valid,
                "invalid_shaders": total - valid,
                "cache_file": self.cache_file
            }
