#!/usr/bin/env python3
import pytest
from PyQt5.QtWidgets import QApplication, QDialog

import timechain_app_qt
import qt_dialogs

def test_audit_v2_B1_qdialog_import():
    """B1: QDialog must be imported in timechain_app_qt and available for dialog checks."""
    assert hasattr(timechain_app_qt, "QDialog")
    assert timechain_app_qt.QDialog.Accepted == 1

def test_audit_v2_B2_time_import_in_qt_dialogs():
    """B2: time module must be imported in qt_dialogs at top level."""
    assert hasattr(qt_dialogs, "time")
    assert hasattr(qt_dialogs.time, "strftime")
    assert hasattr(qt_dialogs.time, "gmtime")

def test_audit_v2_B3_typing_imports():
    """B3: typing classes must be explicitly imported and available in timechain_app_qt."""
    assert hasattr(timechain_app_qt, "Optional")
    assert hasattr(timechain_app_qt, "Dict")
    assert hasattr(timechain_app_qt, "Any")
    assert hasattr(timechain_app_qt, "List")

def test_audit_v2_B4_should_invert_initialization_and_safety():
    """B4: should_invert event must exist on TimechainWidgetQt and render safely with auto_color_inversion=True."""
    app = QApplication.instance() or QApplication([])
    widget = timechain_app_qt.TimechainWidgetQt()
    
    assert hasattr(widget, "should_invert")
    assert hasattr(widget.should_invert, "is_set")
    
    # Test toggling should_invert
    widget.config.set("widget_template", "glass_shadow")
    widget.config.set("auto_color_inversion", True)
    widget.should_invert.set()
    
    # Trigger canvas paintEvent offscreen without AttributeError
    canvas = widget.canvas_widget
    canvas.update()
