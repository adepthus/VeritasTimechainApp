# -*- coding: utf-8 -*-
"""
Testy jednostkowe i wizualne dla kręgów pod myszką (glass_shadow + 3d_glass_plate)
oraz płynnej pętli 60 kl/s opartej na rzeczywistym dt.
"""
import math
import pytest
from PyQt5.QtCore import QPoint, QPointF, Qt
from PyQt5.QtGui import QImage

from timechain_app_qt import TimechainWidgetQt


class _FakeMouseMove:
    def __init__(self, x: float, y: float):
        self._pt = QPoint(int(round(x)), int(round(y)))
        self._lpt = QPointF(float(x), float(y))

    def pos(self):
        return self._pt

    def localPos(self):
        return self._lpt

    def x(self):
        return self._pt.x()

    def y(self):
        return self._pt.y()

    def buttons(self):
        return Qt.NoButton

    def globalPos(self):
        return self._pt


def _diff_centroid_and_energy(img_a: QImage, img_b: QImage):
    """Zwraca (total_diff, cx, cy, changed_pixels) między dwoma obrazami ARGB32."""
    a = img_a.convertToFormat(QImage.Format_ARGB32)
    b = img_b.convertToFormat(QImage.Format_ARGB32)
    w, h = min(a.width(), b.width()), min(a.height(), b.height())
    ptr_a = a.bits()
    ptr_a.setsize(a.byteCount())
    ptr_b = b.bits()
    ptr_b.setsize(b.byteCount())
    buf_a = memoryview(ptr_a)
    buf_b = memoryview(ptr_b)
    stride_a = a.bytesPerLine()
    stride_b = b.bytesPerLine()

    total_w = 0.0
    sum_x = 0.0
    sum_y = 0.0
    changed = 0
    for y in range(h):
        row_a = buf_a[y * stride_a : y * stride_a + w * 4]
        row_b = buf_b[y * stride_b : y * stride_b + w * 4]
        for x in range(w):
            off = x * 4
            d = (
                abs(row_a[off] - row_b[off])
                + abs(row_a[off + 1] - row_b[off + 1])
                + abs(row_a[off + 2] - row_b[off + 2])
                + abs(row_a[off + 3] - row_b[off + 3])
            )
            if d > 18:
                changed += 1
                total_w += d
                sum_x += x * d
                sum_y += y * d
    if total_w <= 0.0:
        return 0.0, 0.0, 0.0, 0
    return total_w, sum_x / total_w, sum_y / total_w, changed


def _make_widget(template: str, scale: float = 1.0, tilt: bool = False):
    w = TimechainWidgetQt()
    w.config.set("widget_template", template)
    w.config.set("widget_scale_factor", scale)
    w.config.set("water_ripples_enabled", True)
    w.config.set("frame_ripples_enabled", False)
    w.config.set("3d_tilt_enabled", tilt)
    w.config.set("glass_plate_shader_bg_enabled", False)
    w.adjust_window_size()
    c = w.canvas_widget
    c.anim_timer.stop()  # deterministyczny render w testach
    c.ambient_particles = []
    c.matrix_streams = []
    c.ripple_trail = []
    c.frame_ripple_trail = []
    c._last_ripple_pos = None
    return w


def test_anim_timer_configured_for_60fps(qapp):
    w = TimechainWidgetQt()
    try:
        canvas = w.canvas_widget
        assert canvas.anim_timer.isActive() is True
        assert canvas.anim_timer.interval() <= 17
        assert canvas.anim_timer.timerType() == Qt.PreciseTimer
        assert w.hasMouseTracking() is True
        assert w.main_container.hasMouseTracking() is True
        assert canvas.hasMouseTracking() is True
    finally:
        w.close()


def test_dt_driven_ripple_evolution_is_framerate_independent(qapp):
    w = _make_widget("3d_glass_plate", scale=1.0)
    try:
        c = w.canvas_widget
        c._spawn_mouse_ripples(QPointF(200.0, 150.0), now=10.0)
        assert len(c.ripple_trail) == 1
        snap_start = dict(c.ripple_trail[0])

        # 30 kroków po 1/60s = 0.5s
        for _ in range(30):
            c.step_ripples(1.0 / 60.0)
        age_60 = c.ripple_trail[0]["age"]
        rad_60 = c.ripple_trail[0]["radius"]

        # Reset i 15 kroków po 1/30s = 0.5s -> identyczny wynik!
        c.ripple_trail = [dict(snap_start)]
        for _ in range(15):
            c.step_ripples(1.0 / 30.0)
        age_30 = c.ripple_trail[0]["age"]
        rad_30 = c.ripple_trail[0]["radius"]

        assert age_60 == pytest.approx(age_30, abs=1e-6)
        assert rad_60 == pytest.approx(rad_30, abs=1e-6)
        assert rad_60 > snap_start["radius"]

        # Po pełnym cyklu życia (> 1s) krąg znika czysto
        for _ in range(60):
            c.step_ripples(1.0 / 60.0)
        assert len(c.ripple_trail) == 0
    finally:
        w.close()


def test_fast_mouse_sweep_interpolates_uniform_collinear_trail(qapp):
    w = _make_widget("glass_shadow", scale=1.0)
    try:
        c = w.canvas_widget
        c._spawn_mouse_ripples(QPointF(50.0, 80.0), now=1.0)
        # Szybki ruch po przekątnej o ~90 px w 16 ms
        c._spawn_mouse_ripples(QPointF(122.0, 134.0), now=1.016)
        assert len(c.ripple_trail) >= 5

        pts = [(r["x"], r["y"]) for r in c.ripple_trail]
        # Wszystkie punkty muszą leżeć współliniowo wzdłuż wektora ruchu i mieć równe odstępy Euklidesowe
        dists = [math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]) for i in range(1, len(pts))]
        for d in dists:
            assert d == pytest.approx(18.0, abs=1e-4)

        # Opuszczamy widget -> brak sztucznego mostu po powrocie w innym miejscu
        c.leaveEvent(None)
        assert c._last_ripple_pos is None
        before = len(c.ripple_trail)
        c._spawn_mouse_ripples(QPointF(300.0, 40.0), now=1.032)
        assert len(c.ripple_trail) == before + 1
        assert c.ripple_trail[-1]["x"] == pytest.approx(300.0)
        assert c.ripple_trail[-1]["y"] == pytest.approx(40.0)
    finally:
        w.close()


@pytest.mark.parametrize("scale", [1.0, 1.5])
def test_glass_shadow_ripple_centered_under_cursor_at_any_scale(qapp, scale):
    """Weryfikuje brak błędu podwójnego skalowania i dokładne centrowanie w glass_shadow."""
    w = _make_widget("glass_shadow", scale=scale, tilt=False)
    try:
        c = w.canvas_widget
        c.resize(int(round(460 * scale)), int(round(180 * scale)))
        mx = c.width() * 0.45
        my = c.height() * 0.52

        base_img = c.grab().toImage()

        c.mouseMoveEvent(_FakeMouseMove(mx, my))
        assert len(c.ripple_trail) == 1
        c.step_ripples(0.22)  # rozszerz krąg do wyraźnego pierścienia

        rip_img = c.grab().toImage()
        energy, cx, cy, changed = _diff_centroid_and_energy(base_img, rip_img)

        # Fail-closed baseline: unrippled redraw must produce zero diff against base_img
        c.ripple_trail = []
        base_energy, _, _, base_changed = _diff_centroid_and_energy(base_img, c.grab().toImage())
        assert base_changed == 0 and base_energy == 0.0

        # 1.0x DPR headless Linux offscreen produces ~107 changed ring pixels at scale=1.0 (vs ~340 on Windows HiDPI)
        assert changed >= 90, f"Krąg niewidoczny w glass_shadow (scale={scale}, changed={changed})"
        assert energy > 5000
        assert abs(cx - mx) <= 2.5, f"Przesunięcie X w glass_shadow (scale={scale}): cx={cx:.1f}, mx={mx:.1f}"
        assert abs(cy - my) <= 2.5, f"Przesunięcie Y w glass_shadow (scale={scale}): cy={cy:.1f}, my={my:.1f}"
    finally:
        w.close()


@pytest.mark.parametrize("scale,tilt", [(1.0, False), (1.25, False), (1.0, True)])
def test_3d_glass_plate_ripple_visible_and_centered_under_cursor(qapp, scale, tilt):
    """Kręgi na płytce 3D są widoczne ponad panelem szkła i dokładnie wycentrowane pod kursorem."""
    w = _make_widget("3d_glass_plate", scale=scale, tilt=tilt)
    try:
        c = w.canvas_widget
        # Punkt wewnątrz szklanej płytki (środek obszaru wyświetlacza)
        mx = c.width() * 0.46
        my = c.height() * 0.48

        # Najpierw ustawiamy ten sam tilt (żeby porównać WYŁĄCZNIE obecność kręgów)
        c.mouseMoveEvent(_FakeMouseMove(mx, my))
        saved_ripples = [dict(r) for r in c.ripple_trail]
        assert len(saved_ripples) == 1

        c.ripple_trail = []
        base_img = c.grab().toImage()

        c.ripple_trail = saved_ripples
        c.step_ripples(0.20)
        rip_img = c.grab().toImage()

        energy, cx, cy, changed = _diff_centroid_and_energy(base_img, rip_img)
        assert changed > 100, f"Krąg niewidoczny na płytce 3D (scale={scale}, tilt={tilt})"
        assert energy > 4000
        assert abs(cx - mx) <= 3.5, f"Rozjazd X na płytce 3D (scale={scale}, tilt={tilt}): cx={cx:.1f}, mx={mx:.1f}"
        assert abs(cy - my) <= 3.5, f"Rozjazd Y na płytce 3D (scale={scale}, tilt={tilt}): cy={cy:.1f}, my={my:.1f}"
    finally:
        w.close()


def test_3d_glass_plate_water_ripples_toggle_respected(qapp):
    """Wyłączenie water_ripples_enabled blokuje zarówno tworzenie, jak i renderowanie kręgów na płytce 3D."""
    w = _make_widget("3d_glass_plate", scale=1.0, tilt=False)
    try:
        w.config.set("water_ripples_enabled", False)
        c = w.canvas_widget
        c.mouseMoveEvent(_FakeMouseMove(c.width() * 0.46, c.height() * 0.48))
        assert len(c.ripple_trail) == 0
    finally:
        w.close()


def test_3d_glass_plate_hover_tilt_uses_affine_offscreen_buffer_and_caches(qapp):
    """Najechanie na płytkę 3D z włączonym tilt używa zbuforowanego renderu afinicznego i cache cienia/kręgów."""
    w = _make_widget("3d_glass_plate", scale=1.25, tilt=True)
    try:
        c = w.canvas_widget
        mx = c.width() * 0.72
        my = c.height() * 0.30
        c.mouseMoveEvent(_FakeMouseMove(mx, my))
        assert abs(c.tilt_x) > 0.05 or abs(c.tilt_y) > 0.05
        assert len(c.ripple_trail) == 1
        c.step_ripples(0.15)

        img = c.grab().toImage()
        assert not img.isNull()
        assert c._plate_tilt_buf is not None and not c._plate_tilt_buf.isNull()
        assert c._plate_shadow_cache_img is not None and not c._plate_shadow_cache_img.isNull()
        assert c._plate_layer1_cache_img is not None and not c._plate_layer1_cache_img.isNull()
        assert c._plate_layer2_cache_img is not None and not c._plate_layer2_cache_img.isNull()
        assert len(c._ripple_sprite_cache) >= 1

        # Opuszczenie widgetu zeruje tilt i przywraca neutralny stan kursora/tooltipa
        c.leaveEvent(None)
        assert c.tilt_x == 0.0
        assert c.tilt_y == 0.0
        assert c._cached_tooltip == ""
    finally:
        w.close()
