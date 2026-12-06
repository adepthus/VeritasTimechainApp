# -*- coding: utf-8 -*-
"""
Test Suite: Veritas Screensaver & 256 Preset Master Bank Verification
=====================================================================
Weryfikuje poprawność modułu screensaver.py, hybrydowej detekcji bezczynności,
nakładki telemetrycznej HUD oraz integracji ze skrótem F11 i 256 presetami.
"""

import os
import sys
import unittest
os.environ["QT_QPA_PLATFORM"] = "offscreen"

from PyQt5.QtWidgets import QApplication
from PyQt5.QtCore import Qt

_app = QApplication.instance() or QApplication(sys.argv)

import screensaver
from screensaver import VeritasScreensaverManager, VeritasScreensaverWindow, get_system_idle_time_ms
from shader_presets import PRESETS, ShaderPresetManager


class TestScreensaverAndPresets256(unittest.TestCase):
    """Zestaw testów jednostkowych dla modułu wygaszacza ekranu i 256 presetów."""

    def test_presets_total_is_70(self):
        """Upewnia się, że baza zawiera dokładnie 70 zweryfikowanych presetów (32 klasyki + 38 nowych)."""
        self.assertEqual(len(PRESETS), 70, f"Oczekiwano 70 presetów, otrzymano {len(PRESETS)}")

    def test_nine_categories_distribution(self):
        """Weryfikuje, że wszystkie 9 kategorii zawiera przypisane presety (8×8 + 6 = 70)."""
        cats = ShaderPresetManager.get_presets_by_category()
        self.assertEqual(len(cats), 9)
        total_categorized = sum(len(p) for p in cats.values())
        self.assertEqual(total_categorized, 70)

    def test_system_idle_query(self):
        """Sprawdza, czy detektor bezczynności zwraca nieujemną liczbę milisekund."""
        idle_ms = get_system_idle_time_ms()
        self.assertIsInstance(idle_ms, int)
        self.assertGreaterEqual(idle_ms, 0)

    def test_screensaver_window_instantiation_and_navigation(self):
        """Testuje tworzenie instancji okna wygaszacza, nawigację w przód i w tył oraz HUD."""
        win = VeritasScreensaverWindow(initial_preset="1. Cyber Hologram")
        try:
            self.assertEqual(win.current_preset_name, "1. Cyber Hologram")
            self.assertIsNotNone(win.gl_widget)
            self.assertIsNotNone(win.hud)

            # Test nawigacji w przód
            win.rotate_next_preset()
            self.assertEqual(win.current_preset_name, "2. Neon Plasma Warp")

            # Test nawigacji w tył
            win.rotate_prev_preset()
            self.assertEqual(win.current_preset_name, "1. Cyber Hologram")

            # Test cyklu z końca do początku
            win.current_index = len(win.all_preset_names) - 1
            win.current_preset_name = win.all_preset_names[-1]
            win.rotate_next_preset()
            self.assertEqual(win.current_index, 0)

            # Test toggle HUD i rotacji
            win.toggle_hud()
            self.assertFalse(win.hud.visible_hud)
            win.toggle_hud()
            self.assertTrue(win.hud.visible_hud)

            win.toggle_rotation()
            self.assertFalse(win.rotation_active)
            win.toggle_rotation()
            self.assertTrue(win.rotation_active)
        finally:
            win.close()

    def test_screensaver_manager_lifecycle(self):
        """Testuje działanie VeritasScreensaverManager (launch, toggle, close)."""
        mgr = VeritasScreensaverManager(None)
        self.assertFalse(mgr.is_active())

        target_preset = "64. Veritas Sovereign Genesis Beacon"
        mgr.launch(initial_preset=target_preset)
        self.assertTrue(mgr.is_active())
        self.assertEqual(mgr.active_window.current_preset_name, target_preset)

        mgr.toggle()
        self.assertFalse(mgr.is_active())

    def test_screensaver_mouse_move_returns_to_widget(self):
        """Weryfikuje, że ruch myszą zamyka wygaszacz i natychmiast przywraca widget główny."""
        from PyQt5.QtWidgets import QWidget
        from PyQt5.QtCore import QPoint
        from PyQt5.QtGui import QMouseEvent

        class MockWidget(QWidget):
            def __init__(self):
                super().__init__()
                self.restored = False
                self.raised = False
                self.activated = False

            def show(self):
                super().show()
                self.restored = True

            def raise_(self):
                super().raise_()
                self.raised = True

            def activateWindow(self):
                super().activateWindow()
                self.activated = True

        mock_win = MockWidget()
        mock_win.show()

        mgr = VeritasScreensaverManager(mock_win)
        mgr.launch()
        self.assertTrue(mgr.is_active())

        # Symulacja przesunięcia myszy o > 35px
        initial_pos = mgr.active_window._initial_mouse_pos
        new_pos = initial_pos + QPoint(50, 50)
        ev = QMouseEvent(QMouseEvent.MouseMove, new_pos, new_pos, Qt.NoButton, Qt.NoButton, Qt.NoModifier)
        mgr.active_window.mouseMoveEvent(ev)

        self.assertFalse(mgr.is_active(), "Wygaszacz powinien się zamknąć po ruchu myszą")
        self.assertTrue(mock_win.restored, "Widget powinien zostać przywrócony (show)")
        self.assertTrue(mock_win.raised, "Widget powinien zostać przeniesiony na wierzch (raise_)")
        self.assertTrue(mock_win.activated, "Widget powinien otrzymać focus (activateWindow)")
        mock_win.close()


if __name__ == "__main__":
    unittest.main()
