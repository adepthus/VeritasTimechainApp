# -*- coding: utf-8 -*-
"""
Testy regresyjne i jednostkowe dla pakietu UX Safety Net (Sekcja A).
Weryfikuje:
- Bounds clamping i odzyskiwanie pozycji okien poza ekranem
- Bezpieczeństwo resetu layoutu do ustawień fabrycznych (brak utraty kluczy)
- Wykrywanie i zapis pierwszego uruchomienia (First-Run Wizard)
- Przełączanie profili trybu pracy (Legal Mode vs Full GFX)
- Poprawność inicjalizacji dialogów pomocy i onboardingu
"""

import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from timechain_config import TimechainConfig


class TestUXSafetyNet(unittest.TestCase):
    """Testy modułu ergonomii i odzyskiwalności UX."""

    def setUp(self):
        self.test_dir = tempfile.mkdtemp(prefix="tc_ux_test_")
        self.config_path = os.path.join(self.test_dir, "test_config.json")
        self.config = TimechainConfig(self.config_path)

    def tearDown(self):
        import shutil
        if os.path.exists(self.test_dir):
            shutil.rmtree(self.test_dir)

    def test_clamp_geometry_offscreen_recovery(self):
        """Weryfikuje, że współrzędne poza pulpitem są bezpiecznie dociągane do granic ekranu."""
        # Skrajne ujemne współrzędne (np. odpięty lewy monitor)
        clamped_x, clamped_y = TimechainConfig.clamp_geometry_to_screens(-9999, -9999, 450, 450, default_x=100, default_y=100)
        self.assertGreaterEqual(clamped_x, 0)
        self.assertGreaterEqual(clamped_y, 0)

        # Skrajne dodatnie współrzędne
        clamped_x2, clamped_y2 = TimechainConfig.clamp_geometry_to_screens(99999, 99999, 450, 450, default_x=100, default_y=100)
        self.assertGreaterEqual(clamped_x2, 0)
        self.assertGreaterEqual(clamped_y2, 0)

    def test_reset_layout_geometry_preserves_crypto_keys(self):
        """
        🔴 TEST BEZPIECZEŃSTWA: Reset layoutu czyści geometrię,
        ale BEZWZGLĘDNIE zachowuje klucze prywatne, tożsamości BIP-39 i konfigurację węzła.
        """
        # Ustaw dane kryptograficzne i zniekształcone współrzędne okien
        self.config.set("glyph_seed", "super-secret-satoshi-seed-1234")
        self.config.set("glyph_private_key", "KxZ45...")
        self.config.set("active_glyph_profile", "Sovereign_Alpha")
        self.config.set("custom_node_url", "http://192.168.1.50:8332")
        self.config.set("last_position", "+9999+9999")
        self.config.set("window_width", 9999)
        self.config.save_config()

        # Wykonaj reset layoutu
        res = self.config.reset_layout_geometry_to_defaults()
        self.assertTrue(res)

        # Weryfikacja: geometria zresetowana
        self.assertEqual(self.config.get("last_position"), "+100+100")
        self.assertEqual(self.config.get("window_width"), 450)
        self.assertEqual(self.config.get("window_height"), 450)
        self.assertEqual(self.config.get("widget_scale_factor"), 1.0)

        # Weryfikacja: dane kryptograficzne nienaruszone
        self.assertEqual(self.config.get("glyph_seed"), "super-secret-satoshi-seed-1234")
        self.assertEqual(self.config.get("glyph_private_key"), "KxZ45...")
        self.assertEqual(self.config.get("active_glyph_profile"), "Sovereign_Alpha")
        self.assertEqual(self.config.get("custom_node_url"), "http://192.168.1.50:8332")

    def test_first_run_detection_and_completion(self):
        """Weryfikuje cykl życia flagi first_run_completed i wybór profilu."""
        # Domyślnie nowe środowisko to first run
        self.assertTrue(self.config.is_first_run())

        # Zakończ onboarding w trybie prawnym
        self.config.set_first_run_completed("legal")
        self.assertFalse(self.config.is_first_run())
        self.assertEqual(self.config.get_app_mode(), "legal")

    def test_app_mode_toggle_and_defaults(self):
        """Weryfikuje przełączanie profili trybu pracy (legal vs full)."""
        self.config.set_app_mode("full")
        self.assertEqual(self.config.get_app_mode(), "full")

        self.config.set_app_mode("legal")
        self.assertEqual(self.config.get_app_mode(), "legal")


class TestUXDialogsOffscreen(unittest.TestCase):
    """Testy GUI dla dialogów UX Safety Net (wymaga środowiska Qt offscreen)."""

    @classmethod
    def setUpClass(cls):
        from PyQt5.QtWidgets import QApplication
        if QApplication.instance() is None:
            cls.app = QApplication(["--platform", "offscreen"])
        else:
            cls.app = QApplication.instance()

    def test_shortcuts_overlay_dialog_instantiation(self):
        """Weryfikuje poprawną budowę dialogu ściągawki skrótów."""
        from qt_dialogs import VeritasShortcutsOverlayDialog
        dlg = VeritasShortcutsOverlayDialog()
        self.assertIsNotNone(dlg)
        self.assertIn("Skrótów", dlg.windowTitle())
        dlg.close()

    def test_welcome_wizard_dialog_instantiation(self):
        """Weryfikuje poprawną budowę kreatora pierwszego startu."""
        from qt_dialogs import VeritasWelcomeWizardDialog
        test_dir = tempfile.mkdtemp(prefix="tc_wiz_test_")
        cfg = TimechainConfig(os.path.join(test_dir, "cfg.json"))
        try:
            dlg = VeritasWelcomeWizardDialog(cfg)
            self.assertIsNotNone(dlg)
            self.assertTrue(hasattr(dlg, "rb_legal"))
            self.assertTrue(hasattr(dlg, "rb_full"))
            self.assertTrue(dlg.rb_full.isChecked())
            dlg.close()
        finally:
            import shutil
            shutil.rmtree(test_dir)


if __name__ == "__main__":
    unittest.main()
