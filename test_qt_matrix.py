# -*- coding: utf-8 -*-
"""
Veritas Timechain Suite — Qt Multi-Binding Matrix Test Suite
============================================================
Weryfikuje warstwę kompatybilności qt_compat.py pod kątem:
  - Identyfikacji aktywnego silnika Qt (PyQt5 / PyQt6 / PySide6)
  - Mapowania enumów i flag (AlignmentFlag, WindowType)
  - Fabryki fontów create_font() i obsługi float point sizes
  - Tworzenia widgetów i layoutów w trybie headless offscreen
"""

import sys
import pytest
from PyQt5.QtWidgets import QApplication, QWidget, QVBoxLayout, QLabel, QPushButton
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QColor, QFont

import qt_compat
from qt_compat import create_font, get_qt_runtime_info, get_alignment_flags


def test_qt_runtime_info():
    """Weryfikuje poprawność wykrywania informacji o środowisku Qt."""
    info = get_qt_runtime_info()
    assert isinstance(info, dict)
    assert info["api"] in ("PyQt5", "PyQt6", "PySide6")
    assert info["available"] is True


def test_font_factory_precision_and_styles():
    """Testuje precyzję punktową czcionek (int i float) oraz warianty stylistyczne."""
    # 1. Rozmiar ułamkowy float (np. 7.5pt dla HUD)
    f_hud = create_font("Consolas", 7.5, bold=True)
    assert isinstance(f_hud, QFont)
    assert f_hud.bold() is True
    assert abs(f_hud.pointSizeF() - 7.5) < 0.1

    # 2. Rozmiar mikro (np. 5.5pt dla etykiet telemetrii)
    f_micro = create_font("Monospace", 5.5, italic=True)
    assert isinstance(f_micro, QFont)
    assert f_micro.italic() is True
    assert abs(f_micro.pointSizeF() - 5.5) < 0.1

    # 3. Standardowy rozmiar int
    f_std = create_font("Arial", 11)
    assert isinstance(f_std, QFont)
    assert f_std.pointSize() == 11


def test_alignment_flags_mapping():
    """Testuje mapowanie flag wyrównania tekstu."""
    flags = get_alignment_flags("center", "vcenter")
    assert flags == (Qt.AlignHCenter | Qt.AlignVCenter)

    left_flags = get_alignment_flags("left", "top")
    assert left_flags == (Qt.AlignLeft | Qt.AlignTop)


def test_offscreen_widget_layout_composition():
    """Testuje kompozycję hierarchii widgetów Qt w trybie offscreen."""
    app = QApplication.instance() or QApplication([])

    window = QWidget()
    layout = QVBoxLayout(window)
    
    lbl = QLabel("Veritas Epistemic Timechain Widget")
    btn = QPushButton("Zatwierdź Poświadczenie")
    
    layout.addWidget(lbl)
    layout.addWidget(btn)
    
    window.resize(300, 200)
    assert window.width() == 300
    assert window.height() == 200
    assert layout.count() == 2
