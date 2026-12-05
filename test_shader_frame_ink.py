# -*- coding: utf-8 -*-
import os
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from PyQt5.QtGui import QColor, QImage
from PyQt5.QtWidgets import QApplication

from timechain_app_qt import shader_frame_has_ink

_APP = QApplication.instance() or QApplication([])


def test_black_frame_is_rejected():
    image = QImage(64, 32, QImage.Format_ARGB32)
    image.fill(QColor(0, 0, 0, 255))
    assert shader_frame_has_ink(image) is False


def test_colored_frame_is_kept():
    image = QImage(64, 32, QImage.Format_ARGB32)
    image.fill(QColor(0, 0, 0, 255))
    image.setPixelColor(32, 16, QColor(0, 220, 255, 255))
    assert shader_frame_has_ink(image) is True
