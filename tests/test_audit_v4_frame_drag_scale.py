# -*- coding: utf-8 -*-
"""
Audyt V4 / sesja /7777 v3 — Frame Wheel Scale (port z /3333):
kółko myszy na szklanej płytce 3D skaluje CAŁE okno (widget_scale_factor);
tryb cube skaluje wewnętrzny obiekt 3D (cube_scale); Ctrl wymusza okno.
"""
import pytest
from PyQt5.QtCore import QPoint, Qt

from timechain_app_qt import TimechainWidgetQt


class _FakeWheelEvent:
    class _AD:
        def __init__(self, y):
            self._y = y

        def y(self):
            return self._y

        def x(self):
            return 0

    def __init__(self, x, y, delta_y, modifiers=Qt.NoModifier):
        self._p = QPoint(x, y)
        self._ad = self._AD(delta_y)
        self._mod = modifiers

    def pos(self):
        return self._p

    def position(self):
        class _P:
            def __init__(self, p):
                self._p = p

            def toPoint(self):
                return self._p
        return _P(self._p)

    def modifiers(self):
        return self._mod

    def angleDelta(self):
        return self._AD(self._ad.y())

    def accept(self):
        pass

    def ignore(self):
        pass


@pytest.fixture
def widget(qapp):
    import gc
    from PyQt5 import sip
    from PyQt5.QtCore import QEvent

    w = TimechainWidgetQt()
    w.resize(420, 360)
    w.config.set("widget_scale_factor", 1.0)
    w.canvas_widget.resize(420, 360)
    w.canvas_widget.cube_scale = 1.0
    try:
        yield w
    finally:
        try:
            if not sip.isdeleted(w):
                w.close()
                w.deleteLater()
        except RuntimeError:
            pass
        qapp.sendPostedEvents(None, QEvent.DeferredDelete)
        gc.collect()


def test_v4_wheel_on_glass_plate_scales_window(widget):
    """PORT v3: kółko na płytce 3D = skalowanie CAŁEGO okna (jak w /3333)."""
    widget.config.set("widget_template", "3d_glass_plate")
    canvas = widget.canvas_widget
    canvas.wheelEvent(_FakeWheelEvent(210, 180, 120))
    assert float(widget.config.get("widget_scale_factor")) == pytest.approx(1.05)
    canvas.wheelEvent(_FakeWheelEvent(210, 180, -120))
    assert float(widget.config.get("widget_scale_factor")) == pytest.approx(1.0)


def test_v4_wheel_on_cube_scales_cube_not_window(widget):
    """Tryb cube: kółko skaluje obiekt 3D, nie okno."""
    widget.config.set("widget_template", "3d_cube")
    canvas = widget.canvas_widget
    canvas.wheelEvent(_FakeWheelEvent(210, 180, 120))
    assert canvas.cube_scale == pytest.approx(1.05)
    assert float(widget.config.get("widget_scale_factor")) == 1.0


def test_v4_ctrl_wheel_on_cube_scales_window(widget):
    """Ctrl + kółko w trybie cube = skalowanie okna (wymuszone)."""
    widget.config.set("widget_template", "3d_cube")
    canvas = widget.canvas_widget
    canvas.wheelEvent(_FakeWheelEvent(210, 180, 120, modifiers=Qt.ControlModifier))
    assert float(widget.config.get("widget_scale_factor")) == pytest.approx(1.05)


def test_v4_wheel_window_scale_clamped(widget):
    widget.config.set("widget_template", "3d_glass_plate")
    canvas = widget.canvas_widget
    for _ in range(200):
        canvas.wheelEvent(_FakeWheelEvent(210, 180, 120))
    assert float(widget.config.get("widget_scale_factor")) <= 3.5
    for _ in range(200):
        canvas.wheelEvent(_FakeWheelEvent(210, 180, -120))
    assert float(widget.config.get("widget_scale_factor")) >= 0.5


def test_v4_wheel_persists_to_config(widget):
    widget.config.set("widget_template", "3d_glass_plate")
    canvas = widget.canvas_widget
    canvas.wheelEvent(_FakeWheelEvent(210, 180, 120))
    # set_widget_scale zapisuje config — wartość musi być na dysku po ponownym odczycie
    from timechain_config import ConfigManager
    fresh = ConfigManager(filename=widget.config.config_path)
    assert float(fresh.get("widget_scale_factor")) == pytest.approx(1.05)
