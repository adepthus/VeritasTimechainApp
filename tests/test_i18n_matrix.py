# -*- coding: utf-8 -*-
"""
Veritas Protocol — Automated i18n Matrix & Resilience Regression Test Suite
===========================================================================
Validates:
  1. 100% key completeness & symmetry across all 7 languages (PL, EN, ES, FR, DE, NL, SV).
  2. Zero-crash guarantee on missing keys, malformed parameter inputs, and nulls.
  3. Dynamic fallback chain: Requested Lang -> English -> Polish -> Key.
  4. Real-time language switching & signal emission.
  5. Correct string parameter interpolation across all languages.
"""

import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from i18n_engine import (
    I18nEngine, _t, t, tr, set_language, get_current_language,
    get_supported_languages, SUPPORTED_LANGUAGES
)


class TestI18nMatrix(unittest.TestCase):

    def setUp(self):
        self.engine = I18nEngine.get_instance()
        self.engine.reload()
        self.original_lang = self.engine.get_current_language()

    def tearDown(self):
        self.engine.set_language(self.original_lang)

    def test_all_seven_languages_registered(self):
        """Weryfikuje, że zarejestrowano dokładnie 7 języków docelowych."""
        supported = get_supported_languages()
        expected = {"pl", "en", "es", "fr", "de", "nl", "sv"}
        self.assertEqual(set(supported.keys()), expected)
        self.assertEqual(len(supported), 7)

    def test_100_percent_key_symmetry_across_all_languages(self):
        """🔴 TWARDY AUDYT SPÓJNOŚCI: 100% pokrycia kluczy we wszystkich 7 językach (zero braków)."""
        report = self.engine.validate_locales()
        self.assertTrue(report["is_complete"],
            f"Brak symetrii w słownikach i18n! Wykryto brakujące klucze:\n{report['languages']}")

        for lang, data in report["languages"].items():
            self.assertEqual(data["missing_count"], 0,
                f"Język '{lang}' ma {data['missing_count']} brakujących kluczy: {data['missing_keys']}")
            self.assertGreaterEqual(data["total_keys"], 80,
                f"Słownik '{lang}' ma podejrzanie mało kluczy ({data['total_keys']})")

    def test_translation_switch_between_all_languages(self):
        """Testuje translację kluczowych pojęć we wszystkich 7 językach."""
        translations = {
            "pl": "Kreator Pierwszego Startu Veritas",
            "en": "Veritas First Run Wizard",
            "es": "Asistente de Primer Inicio de Veritas",
            "fr": "Assistant de Premier Démarrage Veritas",
            "de": "Veritas Ersteinrichtungs-Assistent",
            "nl": "Veritas Eerste Start Wizard",
            "sv": "Veritas Första Startguide"
        }

        for lang, expected_text in translations.items():
            set_language(lang)
            self.assertEqual(get_current_language(), lang)
            translated = _t("wizard.title")
            self.assertEqual(translated, expected_text,
                f"Niepoprawne tłumaczenie dla języka '{lang}': Otrzymano '{translated}', oczekiwano '{expected_text}'")

    def test_parameter_interpolation_across_languages(self):
        """Testuje bezpieczną interpolację parametrów {param} we wszystkich językach."""
        for lang in SUPPORTED_LANGUAGES:
            set_language(lang)
            res = _t("common.version", version="21.5.0")
            self.assertIn("21.5.0", res)

            res_block = _t("hud.block", blockheight=840000)
            self.assertIn("840000", res_block)

            res_author = _t("common.author", author="Adepthus")
            self.assertIn("Adepthus", res_author)

    def test_fallback_chain_on_missing_key(self):
        """Weryfikuje fallback chain w przypadku odpytania o nieistniejący klucz."""
        set_language("sv")
        # Nieistniejący klucz z defaultem
        res_default = _t("non_existent.custom.key", default="Domyślny Tekst")
        self.assertEqual(res_default, "Domyślny Tekst")

        # Nieistniejący klucz bez defaulta -> zwraca sam klucz
        res_key = _t("another.missing.key")
        self.assertEqual(res_key, "another.missing.key")

    def test_zero_crash_guarantee_on_invalid_inputs(self):
        """Weryfikuje, że silnik NIGDY nie rzuca nieobsłużonych wyjątków przy błędnych danych."""
        try:
            _t(None)
            _t("")
            _t("hud.price", invalid_kwarg=123)
            _t("common.version", version=None)
            set_language("invalid_lang_code_xyz")
            set_language(None)
        except Exception as e:
            self.fail(f"Silnik i18n rzucił wyjątek przy błędnych danych: {e}")

    def test_signal_emission_on_language_change(self):
        """Weryfikuje emisję sygnału zmiany języka."""
        received = []
        def on_change(lang):
            received.append(lang)

        self.engine.signals.connect(on_change)
        set_language("de")
        set_language("fr")
        self.engine.signals.disconnect(on_change)

        self.assertEqual(received, ["de", "fr"])


if __name__ == "__main__":
    unittest.main()
