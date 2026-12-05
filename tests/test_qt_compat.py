# -*- coding: utf-8 -*-
"""
Veritas Protocol — Unit Tests for Qt Compatibility Layer (PyQt5 / PyQt6 / PySide6)
==================================================================================
"""

import unittest
import qt_compat

class TestQtCompatibility(unittest.TestCase):

    def test_qt_runtime_detection(self):
        """Weryfikuje, że warstwa kompatybilności poprawnie wykrywa silnik Qt."""
        info = qt_compat.get_qt_runtime_info()
        self.assertIn(info["api"], ["PyQt5", "PyQt6", "PySide6"])
        self.assertIsNotNone(qt_compat.QApplication)
        self.assertIsNotNone(qt_compat.QWidget)
        self.assertIsNotNone(qt_compat.QPainter)

    def test_qt_core_primitives_availability(self):
        """Weryfikuje obecność kluczowych klas QtCore i QtGui."""
        self.assertIsNotNone(qt_compat.Qt)
        self.assertIsNotNone(qt_compat.QTimer)
        self.assertIsNotNone(qt_compat.QColor)
        self.assertIsNotNone(qt_compat.QImage)
        self.assertIsNotNone(qt_compat.QTransform)

    def test_create_font_compatibility(self):
        """Weryfikuje, że create_font poprawnie obsługuje rozmiary float i int bez rzucania TypeError w Pythonie 3.12."""
        # Float sizes
        font_float = qt_compat.create_font("Consolas", 7.5, bold=True)
        self.assertIsNotNone(font_float)
        self.assertEqual(font_float.family(), "Consolas")
        self.assertTrue(font_float.bold())
        self.assertAlmostEqual(font_float.pointSizeF(), 7.5, delta=0.1)

        # Micro float sizes
        font_micro = qt_compat.create_font("Consolas", 5.5, italic=True)
        self.assertIsNotNone(font_micro)
        self.assertTrue(font_micro.italic())
        self.assertAlmostEqual(font_micro.pointSizeF(), 5.5, delta=0.1)

        # Int sizes
        font_int = qt_compat.create_font("Segoe UI", 12)
        self.assertIsNotNone(font_int)
        self.assertEqual(font_int.family(), "Segoe UI")
    def test_watermark_color_and_shadow_config(self):
        """Weryfikuje, że paleta kolorów i parametry cienia watermarku są w pełni poprawne."""
        from timechain_config import ConfigManager
        import os
        import tempfile
        
        with tempfile.TemporaryDirectory() as tmpdir:
            cfg_path = os.path.join(tmpdir, "test_cfg.json")
            cfg = ConfigManager(cfg_path)
            
            # Weryfikacja domyślnych kluczy watermarka
            self.assertIn(cfg.get("hud_watermark_color"), ["neon_cyan", "gold", "white", "theme", "#00d4ff"])
            self.assertTrue(cfg.get("hud_watermark_shadow_enabled"))
            self.assertEqual(cfg.get("hud_watermark_shadow_style"), "drop_shadow")
            self.assertEqual(cfg.get("hud_watermark_shadow_color"), "black")
            
            # Test modyfikacji koloru na paletę i custom HEX
            test_colors = ["gold", "magenta", "green", "white", "sky_blue", "electric_violet", "crimson", "dim", "#123456"]
            for col in test_colors:
                cfg.set("hud_watermark_color", col)
                self.assertEqual(cfg.get("hud_watermark_color"), col)
                
            # Test modyfikacji stylów cienia
            test_styles = ["drop_shadow", "glow", "3d_offset", "outline", "none"]
            for style in test_styles:
                cfg.set("hud_watermark_shadow_style", style)
                self.assertEqual(cfg.get("hud_watermark_shadow_style"), style)

            # Test offsetów i przezroczystości
            cfg.set("hud_watermark_shadow_opacity", 90)
            cfg.set("hud_watermark_shadow_offset_x", 2.5)
            cfg.set("hud_watermark_shadow_offset_y", 2.5)
            self.assertEqual(cfg.get("hud_watermark_shadow_opacity"), 90)
            self.assertEqual(cfg.get("hud_watermark_shadow_offset_x"), 2.5)
            self.assertEqual(cfg.get("hud_watermark_shadow_offset_y"), 2.5)

if __name__ == "__main__":
    unittest.main()

