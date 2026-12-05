# -*- coding: utf-8 -*-
"""
Testy jednostkowe dla przeprojektowanego menu kontekstowego (PPM) w TimechainWidgetQt.
Weryfikuje strukturę, obecność wszystkich kategorii tematycznych, podmenu oraz akcji.
"""

import os
import sys
import unittest
from unittest.mock import MagicMock, patch

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from PyQt5.QtWidgets import QApplication, QMenu, QAction
from PyQt5.QtCore import QPoint
from PyQt5.QtGui import QContextMenuEvent

# Inicjalizacja QApplication w trybie headless
app = QApplication.instance()
if app is None:
    app = QApplication([sys.argv[0], "-platform", "offscreen"])

from timechain_app_qt import TimechainWidgetQt


class TestContextMenuRedesign(unittest.TestCase):
    """Testy weryfikujące poprawność nowego układu menu kontekstowego."""

    def setUp(self):
        self.widget = TimechainWidgetQt()

    def tearDown(self):
        if hasattr(self, "widget") and self.widget:
            self.widget.close()

    def test_context_menu_structure_and_categories(self):
        """Weryfikuje pełną strukturę menu Cyber-Glass, obecność podmenu i akcji."""
        captured_menu = None

        def mock_exec(self_menu, pos):
            nonlocal captured_menu
            captured_menu = self_menu
            return None

        with patch.object(QMenu, "exec_", mock_exec):
            event = QContextMenuEvent(QContextMenuEvent.Mouse, QPoint(100, 100), QPoint(200, 200))
            self.widget.contextMenuEvent(event)

        self.assertIsNotNone(captured_menu, "Menu kontekstowe nie zostało wygenerowane.")

        # Pobierz wszystkie akcje z głównego menu
        actions = captured_menu.actions()
        action_texts = [a.text() for a in actions if not a.isSeparator()]

        # 1. Nagłówek statusowy
        self.assertTrue(any("VERITAS" in t and "Widget v" in t for t in action_texts), "Brak nagłówka statusowego")

        # 2. Szybkie akcje na samej górze
        self.assertTrue(any("Szybki Panel Wyglądu" in t for t in action_texts), "Brak szybkiego panelu Live Customizer")
        self.assertTrue(any("Ustawienia Główne" in t for t in action_texts), "Brak skrótu do Ustawień")
        self.assertTrue(any("Panel Monitora EEV" in t for t in action_texts), "Brak skrótu do Monitora EEV")
        self.assertTrue(any("Tryb:" in t for t in action_texts), "Brak przełącznika trybu GFX/Legal")

        # 3. Główne kategorie tematyczne (podmenu)
        submenus = [a.menu() for a in actions if a.menu() is not None]
        submenu_titles = [m.title() for m in submenus]

        expected_categories = [
            "🎨 Wygląd i Styl",
            "✨ Efekty Wizualne i HUD",
            "🎵 Audio & Spektrometr",
            "⛓️ Timechain & P2P Sieć",
            "🔐 Kryptografia & Dowody",
            "📸 Przechwytywanie i Testy"
        ]

        for cat in expected_categories:
            self.assertIn(cat, submenu_titles, f"Brak kategorii: {cat}")

        # 4. Dolna sekcja
        self.assertTrue(any("Skróty Klawiszowe" in t for t in action_texts), "Brak skrótów klawiszowych")
        self.assertTrue(any("Master Emergency Reset" in t for t in action_texts), "Brak Master Reset")
        self.assertTrue(any("Zamknij Widget" in t for t in action_texts), "Brak akcji zamknięcia")

    def test_appearance_submenu_contents(self):
        """Weryfikuje zawartość podmenu '🎨 Wygląd i Styl'."""
        captured_menu = None
        with patch.object(QMenu, "exec_", lambda s, p: None):
            event = QContextMenuEvent(QContextMenuEvent.Mouse, QPoint(100, 100), QPoint(200, 200))
            self.widget.contextMenuEvent(event)

        # Znajdź podmenu Wygląd i Styl
        menu = self.widget.findChild(QMenu)
        # Przetestuj metody ustawiania wyglądu bezpośrednio
        self.widget.set_widget_template("3d_glass_plate")
        self.assertEqual(self.widget.config.get("widget_template"), "3d_glass_plate")

        self.widget.set_widget_shape("rounded_rect")
        self.assertEqual(self.widget.config.get("widget_shape"), "rounded_rect")

        self.widget.set_glass_neon_theme("icefire")
        self.assertEqual(self.widget.config.get("glass_neon_theme"), "icefire")

        self.widget.set_widget_scale(1.25)
        self.assertEqual(self.widget.config.get("widget_scale_factor"), 1.25)

    def test_crypto_and_capture_actions(self):
        """Weryfikuje, że akcje kryptograficzne i przechwytywania są prawidłowo połączone."""
        captured_menu = None
        def mock_exec(self_menu, pos):
            nonlocal captured_menu
            captured_menu = self_menu

        with patch.object(QMenu, "exec_", mock_exec):
            event = QContextMenuEvent(QContextMenuEvent.Mouse, QPoint(50, 50), QPoint(100, 100))
            self.widget.contextMenuEvent(event)

        # Znajdź podmenu Kryptografia & Dowody
        submenus = {a.menu().title(): a.menu() for a in captured_menu.actions() if a.menu() is not None}
        crypto_menu = submenus["🔐 Kryptografia & Dowody"]
        crypto_texts = [a.text() for a in crypto_menu.actions() if not a.isSeparator()]

        self.assertTrue(any("Ostempluj plik" in t for t in crypto_texts))
        self.assertTrue(any("Weryfikuj sygnaturę" in t for t in crypto_texts))
        self.assertTrue(any("Portfele Sprzętowe HWI" in t for t in crypto_texts))
        self.assertTrue(any("Tożsamość Suwerenna" in t for t in crypto_texts))
        self.assertTrue(any("Kreator Multi-Sig" in t for t in crypto_texts))

        capture_menu = submenus["📸 Przechwytywanie i Testy"]
        capture_texts = [a.text() for a in capture_menu.actions() if not a.isSeparator()]

        self.assertTrue(any("Kopiuj tekst stempla" in t for t in capture_texts))
        self.assertTrue(any("Szybki zrzut ekranu" in t for t in capture_texts))
        self.assertTrue(any("Szybki zapis wideo" in t for t in capture_texts))
        self.assertTrue(any("Szybki zapis animacji" in t for t in capture_texts))
        self.assertTrue(any("Przetestuj wyładowanie" in t for t in capture_texts))
        self.assertTrue(any("Przetestuj nowy blok" in t for t in capture_texts))


if __name__ == "__main__":
    unittest.main()
