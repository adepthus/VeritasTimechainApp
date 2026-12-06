# -*- coding: utf-8 -*-
"""
Veritas Timechain Suite — Unified Qt Compatibility Layer (Qt5 / Qt6 / PySide)
==============================================================================
Zapewnia przezroczyste działanie aplikacji na:
  - PyQt5 (domyślne LTS)
  - PyQt6 (nowoczesne środowiska z akceleracją Vulkan / Metal)
  - PySide6 (oficjalne Qt for Python z pełnym wsparciem QRhi)

Automatycznie harmonizuje przestrzenie nazw enumów, sygnałów i widgetów OpenGL.
"""

import sys
import logging

QT_API = None

# 1. Próba importu PyQt6 / PySide6 / PyQt5 w kolejności dostępności
try:
    import PyQt6.QtCore as _qc
    import PyQt6.QtGui as _qg
    import PyQt6.QtWidgets as _qw
    QT_API = "PyQt6"
except ImportError:
    try:
        import PySide6.QtCore as _qc
        import PySide6.QtGui as _qg
        import PySide6.QtWidgets as _qw
        QT_API = "PySide6"
    except ImportError:
        try:
            import PyQt5.QtCore as _qc
            import PyQt5.QtGui as _qg
            import PyQt5.QtWidgets as _qw
            QT_API = "PyQt5"
        except ImportError:
            QT_API = "None"
            logging.error("[Qt Compat] Nie znaleziono żadnego silnika Qt (PyQt5, PyQt6 ani PySide6).")


if QT_API in ("PyQt6", "PySide6"):
    # ── Mapowanie Qt6 -> Qt5 aliasy wstecznej kompatybilności ──────────────
    QtCore = _qc
    QtGui = _qg
    QtWidgets = _qw

    # Sygnały
    pyqtSignal = getattr(_qc, "pyqtSignal", getattr(_qc, "Signal", None))
    pyqtSlot = getattr(_qc, "pyqtSlot", getattr(_qc, "Slot", None))

    # Podstawowe typy QtCore
    Qt = _qc.Qt
    QTimer = _qc.QTimer
    QTime = _qc.QTime
    QDateTime = _qc.QDateTime
    QPoint = _qc.QPoint
    QPointF = _qc.QPointF
    QRect = _qc.QRect
    QRectF = _qc.QRectF
    QSize = _qc.QSize
    QSizeF = _qc.QSizeF
    QThread = _qc.QThread
    QByteArray = _qc.QByteArray

    # Podstawowe typy QtGui
    QColor = _qg.QColor
    QFont = _qg.QFont
    QPixmap = _qg.QPixmap
    QImage = _qg.QImage
    QPainter = _qg.QPainter
    QPen = _qg.QPen
    QBrush = _qg.QBrush
    QPainterPath = _qg.QPainterPath
    QPolygon = _qg.QPolygon
    QPolygonF = _qg.QPolygonF
    QLinearGradient = _qg.QLinearGradient
    QRadialGradient = _qg.QRadialGradient
    QTransform = _qg.QTransform
    QSurfaceFormat = _qg.QSurfaceFormat
    QWheelEvent = _qg.QWheelEvent
    QMouseEvent = _qg.QMouseEvent
    QVector2D = getattr(_qg, "QVector2D", None)
    QVector3D = getattr(_qg, "QVector3D", None)

    # QtWidgets
    QApplication = _qw.QApplication
    QWidget = _qw.QWidget
    QDialog = _qw.QDialog
    QVBoxLayout = _qw.QVBoxLayout
    QHBoxLayout = _qw.QHBoxLayout
    QGridLayout = _qw.QGridLayout
    QLabel = _qw.QLabel
    QPushButton = _qw.QPushButton
    QLineEdit = _qw.QLineEdit
    QTextEdit = _qw.QTextEdit
    QCheckBox = _qw.QCheckBox
    QComboBox = _qw.QComboBox
    QSlider = _qw.QSlider
    QProgressBar = _qw.QProgressBar
    QTabWidget = _qw.QTabWidget
    QGroupBox = _qw.QGroupBox
    QRadioButton = _qw.QRadioButton
    QFileDialog = _qw.QFileDialog
    QMessageBox = _qw.QMessageBox
    QInputDialog = _qw.QInputDialog
    QMenu = _qw.QMenu
    QAction = getattr(_qw, "QAction", getattr(_qg, "QAction", None))

    # OpenGL Widget (Qt6: QOpenGLWidgets w QtOpenGLWidgets)
    try:
        if QT_API == "PyQt6":
            import PyQt6.QtOpenGLWidgets as _qglw
            QOpenGLWidget = _qglw.QOpenGLWidget
            import PyQt6.QtOpenGL as _qgl
            QOpenGLShader = _qgl.QOpenGLShader
            QOpenGLShaderProgram = _qgl.QOpenGLShaderProgram
            QOpenGLContext = _qg.QOpenGLContext
        else:
            import PySide6.QtOpenGLWidgets as _qglw
            QOpenGLWidget = _qglw.QOpenGLWidget
            import PySide6.QtOpenGL as _qgl
            QOpenGLShader = _qgl.QOpenGLShader
            QOpenGLShaderProgram = _qgl.QOpenGLShaderProgram
            QOpenGLContext = _qg.QOpenGLContext
    except Exception:
        QOpenGLWidget = None
        QOpenGLShader = None
        QOpenGLShaderProgram = None
        QOpenGLContext = None

    # SVG Widget
    try:
        if QT_API == "PyQt6":
            from PyQt6.QtSvgWidgets import QSvgWidget
        else:
            from PySide6.QtSvgWidgets import QSvgWidget
    except Exception:
        QSvgWidget = None

else:
    # ── Domyślne PyQt5 ───────────────────────────────────────────────────────
    from PyQt5 import QtCore, QtGui, QtWidgets
    from PyQt5.QtCore import (
        Qt, pyqtSignal, pyqtSlot, QTimer, QTime, QDateTime,
        QPoint, QPointF, QRect, QRectF, QSize, QSizeF, QThread, QByteArray
    )
    from PyQt5.QtGui import (
        QColor, QFont, QPixmap, QImage, QPainter, QPen, QBrush,
        QPainterPath, QPolygon, QPolygonF, QLinearGradient, QRadialGradient,
        QTransform, QSurfaceFormat, QWheelEvent, QMouseEvent,
        QVector2D, QVector3D,
        QOpenGLShader, QOpenGLShaderProgram, QOpenGLContext
    )
    from PyQt5.QtWidgets import (
        QApplication, QWidget, QDialog, QVBoxLayout, QHBoxLayout, QGridLayout,
        QLabel, QPushButton, QLineEdit, QTextEdit, QCheckBox, QComboBox,
        QSlider, QProgressBar, QTabWidget, QGroupBox, QRadioButton,
        QFileDialog, QMessageBox, QInputDialog, QMenu, QAction, QOpenGLWidget
    )
    try:
        from PyQt5.QtSvg import QSvgWidget
    except Exception:
        QSvgWidget = None


# ── Font cache (sesja /8888): create_font wywoływany dziesiątki razy na klatkę
# renderu — QFont z rodziny+rozmiarem jest deterministyczny, więc cache słownikowy
# eliminuje powtarzaną konstrukcję i metryki Qt bez zmiany semantyki.
_FONT_CACHE = {}


def create_font(family: str = "Consolas", point_size: float = 9.0, weight: int = -1, italic: bool = False, bold: bool = False) -> QFont:
    """
    Bezpieczna fabryka QFont zgodna z rygorem typowania SIP w Pythonie 3.12 (PyQt5 / PyQt6 / PySide6).
    Eliminuje błąd TypeError przy przekazywaniu float do QFont(family, pointSize: int).
    Sesja /8888: cache (family, size, weight, italic, bold) — brak alokacji przy trafieniu.
    """
    try:
        ps = float(point_size)
    except (TypeError, ValueError):
        ps = 9.0
    key = (str(family), round(ps, 2), int(weight), bool(italic), bool(bold))
    hit = _FONT_CACHE.get(key)
    if hit is not None:
        # FIX (2026-08-26): ścieżka HIT też musi zwracać KOPIĘ — wcześniej tylko MISS
        # klonował, więc pierwszy caller trafiający na HIT dostawał ORYGINAŁ i mutacje
        # (auto-fit setPointSizeF / setLetterSpacing w watermarku) psuły obiekt w cache.
        return QFont(hit)
    f = QFont(str(family))
    if not ps.is_integer():
        f.setPointSizeF(ps)
    else:
        try:
            f.setPointSize(int(round(ps)))
        except Exception:
            f.setPointSize(9)
    if bold:
        f.setBold(True)
    elif weight > 0:
        f.setWeight(weight)
    if italic:
        f.setItalic(True)
    if len(_FONT_CACHE) > 512:  # bezpiecznik rotacji (nigdy nie powinien osiągnąć)
        _FONT_CACHE.clear()
    _FONT_CACHE[key] = f
    # FIX (sesja /8888): zwracamy KOPIĘ — auto-fit loop w watermarku mutuje
    # pointSize, co trwale psuło cached obiekt po kilku iteracjach.
    return QFont(f)


def get_qt_runtime_info() -> dict:
    """Zwraca metadane środowiska uruchomieniowego Qt."""
    return {
        "api": QT_API,
        "available": (QT_API in ("PyQt5", "PyQt6", "PySide6")),
        "python_version": sys.version,
        "has_opengl": (QOpenGLWidget is not None),
        "has_svg": (QSvgWidget is not None)
    }


def get_alignment_flags(horizontal: str = "left", vertical: str = "vcenter"):
    """Zwraca flagi wyrównania tekstu Qt w sposób kompatybilny z Qt5 i Qt6."""
    h_map = {
        "left": Qt.AlignLeft,
        "right": Qt.AlignRight,
        "center": Qt.AlignHCenter,
        "justify": Qt.AlignJustify,
    }
    v_map = {
        "top": Qt.AlignTop,
        "bottom": Qt.AlignBottom,
        "vcenter": Qt.AlignVCenter,
        "center": Qt.AlignVCenter,
    }
    h_flag = h_map.get(str(horizontal).lower(), Qt.AlignLeft)
    v_flag = v_map.get(str(vertical).lower(), Qt.AlignVCenter)
    return h_flag | v_flag
