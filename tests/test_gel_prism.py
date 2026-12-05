# -*- coding: utf-8 -*-
from gel_prism import recipe_from_block, step_gel, warp_unit_corners


def test_same_block_casts_same_gel():
    a = recipe_from_block(975059)
    b = recipe_from_block(975059)
    assert a == b
    assert a != recipe_from_block(975060)


def test_channels_stay_in_range():
    rec = recipe_from_block(1)
    assert 0.2 < rec["density"] < 1.0
    assert 1.0 < rec["refraction"] < 2.2
    assert 0.0 <= rec["inclusion"] <= 1.0
    r, g, b = rec["rgb"]
    assert all(0 <= c <= 255 for c in (r, g, b))


def test_corners_stay_finite_and_rounder_when_dense():
    corners = [(-1, -1, -1), (1, 1, 1)]
    soft = warp_unit_corners(corners, 0.0, {"density": 0.95, "surface": 0.0})
    hard = warp_unit_corners(corners, 0.0, {"density": 0.05, "surface": 0.0})
    for x, y, z in soft + hard:
        assert abs(x) < 2 and abs(y) < 2 and abs(z) < 2
    # gęsty żel ściąga róg (1,1,1) bliżej środka niż rzadki kryształ
    assert abs(soft[1][0]) < abs(hard[1][0])


def test_cyber_gel_series_sits_above_145():
    from gel_cyber_presets import GEL_CYBER_PRESETS
    numbers = sorted(int(name.split(".", 1)[0]) for name in GEL_CYBER_PRESETS)
    assert numbers == list(range(257, 269))
    bodies = set()
    for name, src in GEL_CYBER_PRESETS.items():
        assert src.count("{") == src.count("}")
        assert "void main" in src and "gl_FragColor" in src
        assert "Cyber Gel" in name
        start = src.index("float map(")
        end = src.index("vec3 calcNormal")
        bodies.add(src[start:end])
    assert len(bodies) == 12


def test_impulse_fades_toward_drift():
    vx, vy = step_gel(0.0, 0.0, impulse=1.8, bass=0.0)
    assert abs(vx) > 0.01
    for _ in range(240):
        vx, vy = step_gel(vx, vy, 0.0, 0.0)
    assert abs(vx) < 0.01
    assert abs(vy) < 0.01


def _qt_app():
    import os
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from PyQt5.QtWidgets import QApplication
    return QApplication.instance() or QApplication([])


def test_paint_gel_shell_skips_missing_projection():
    """Bez 8 wierzchołków skorupa nie maluje i nie rzuca."""
    _qt_app()
    from PyQt5.QtCore import Qt
    from PyQt5.QtGui import QPainter, QPixmap
    from timechain_app_qt import TimechainCanvasWidget

    canvas = TimechainCanvasWidget()
    rec = recipe_from_block(975059)
    pix = QPixmap(120, 120)
    pix.fill(Qt.transparent)
    painter = QPainter(pix)
    try:
        canvas._paint_gel_shell(painter, None, None, rec)
        canvas._paint_gel_shell(painter, [(0, 0, 0)], [[0, 1, 2, 3]], rec)
        canvas._paint_gel_shell(painter, [(0, 0, 0)] * 8, [], rec)
    finally:
        painter.end()
        canvas.deleteLater()


def test_paint_gel_shell_accepts_valid_projection():
    _qt_app()
    from PyQt5.QtCore import Qt
    from PyQt5.QtGui import QPainter, QPixmap
    from timechain_app_qt import TimechainCanvasWidget

    canvas = TimechainCanvasWidget()
    rec = recipe_from_block(1)
    projected = [
        (10, 10, -1), (50, 10, -1), (50, 50, -1), (10, 50, -1),
        (16, 16, 1), (44, 16, 1), (44, 44, 1), (16, 44, 1),
    ]
    faces = [[0, 1, 2, 3], [4, 5, 6, 7], [0, 1, 5, 4], [2, 3, 7, 6], [0, 3, 7, 4], [1, 2, 6, 5]]
    pix = QPixmap(80, 80)
    pix.fill(Qt.transparent)
    painter = QPainter(pix)
    try:
        canvas._paint_gel_shell(painter, projected, faces, rec)
    finally:
        painter.end()
        canvas.deleteLater()


def test_glass_plate_leftover_gel_recipe_does_not_unbound():
    """3d_glass_plate + leftover _gel_recipe: brak projekcji, bez UnboundLocalError.

    restore() nie może iść częściej niż save() — drain przed end() zalewał terminal.
    """
    _qt_app()
    from PyQt5.QtCore import Qt
    from PyQt5.QtGui import QPainter, QPixmap
    from timechain_app_qt import TimechainWidgetQt

    win = TimechainWidgetQt()
    canvas = win.canvas_widget
    win.config.set("widget_template", "3d_glass_plate")
    canvas._gel_recipe = recipe_from_block(975059)
    pix = QPixmap(320, 240)
    pix.fill(Qt.transparent)
    painter = QPainter(pix)
    n_save = [0]
    n_restore = [0]
    orig_save = painter.save
    orig_restore = painter.restore

    def counted_save():
        n_save[0] += 1
        return orig_save()

    def counted_restore():
        n_restore[0] += 1
        assert n_restore[0] <= n_save[0], "QPainter.restore more times than save"
        return orig_restore()

    painter.save = counted_save
    painter.restore = counted_restore
    try:
        canvas._render_canvas(painter, win, "3d_glass_plate")
        assert n_restore[0] == n_save[0]
    finally:
        painter.end()
        win.close()


def test_paint_event_skips_reentrant_call():
    _qt_app()
    from timechain_app_qt import TimechainWidgetQt

    win = TimechainWidgetQt()
    canvas = win.canvas_widget
    rendered = []
    orig = canvas._render_canvas

    def wrapped(*args, **kwargs):
        rendered.append(1)
        return orig(*args, **kwargs)

    canvas._render_canvas = wrapped
    canvas._in_paint = True
    try:
        canvas.paintEvent(None)
        assert rendered == []
    finally:
        canvas._render_canvas = orig
        canvas._in_paint = False
        win.close()
