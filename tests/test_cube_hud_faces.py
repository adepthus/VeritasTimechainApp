# -*- coding: utf-8 -*-
"""Kostka 3D: jedna ściana = jeden panel, aktualne pola Timechain, bez starego AES-GCM/Bitwarden."""

from PyQt5.QtCore import Qt
from PyQt5.QtGui import QPixmap

from timechain_app_qt import TimechainCanvasWidget, _cube_hud_usd, build_cube_hud_faces


class _Cfg:
    def __init__(self, data):
        self.config = dict(data)

    def get(self, key, default=None):
        return self.config.get(key, default)


class _Bar:
    def value(self):
        return 85


def _parent(**overrides):
    data = {
        "cube_watermark_face_enabled": True,
        "glyph_type": "text",
        "glyph_seed": "adepthus-was-here",
        "glyph_private_key": "keyring:glyph_private_key:test",
        "ots_enabled": True,
        "opreturn_enabled": False,
        "use_custom_node": True,
        "bitcoin_core_rpc_url": "http://127.0.0.1:8332",
        "app_mode": "full",
        "widget_template": "3d_cube",
        "widget_scale_factor": 1.0,
        "chain_watermark_overlay_enabled": False,
        "hud_show_watermark": False,
        "flower_enabled": False,
        "cube_shadow": False,
    }
    data.update(overrides)

    class Parent:
        blockheight = 984943
        blockheight_b = 978931
        blockhash = "ab" * 32
        blockhash_b = "cd" * 32
        current_glyph = "7a76A10f"
        glyph_seed = "adepthus-was-here"
        seal_id = "0x" + "ab" * 8
        block_timestamps = {}
        block_details = {}
        pyblock_data = {
            # Skala z telemetrii aplikacji: BTC z mempool, last NonKYC, katalog sats/XBT.
            # 1.25 i 43_181 były placeholderem podglądu — nie kursem.
            "price_usd": 81542.0,
            "price_usd_core": 81542.0,
            "sats_per_usd": 1226,
            "sats_per_usd_core": 1226,
            "price_usd_xtb": 608.62,
            "xtb_sats_per_coin": 363450,
            "xtb_quote_ok": True,
            "fee_estimate_ok": True,
            "fee_fastest": 12,
            "fee_hour": 4,
            "mempool_tx_count": 91363,
            "mempool_vsize_mb": 39.4,
            "is_offline": False,
        }
        ecm_bar = _Bar()
        is_offline = False

        def _get_swatch_time(self):
            return "@916"

    parent = Parent()
    parent.config = _Cfg(data)
    return parent


def _bodies(faces):
    return [row for face in faces for row in face[1:]]


def test_cube_faces_match_current_notary_and_do_not_repeat():
    faces = build_cube_hud_faces(_parent())
    assert [face[0] for face in faces] == ["RAILS", "VAULT", "WITNESS", "ECM", "TIME", "CORE"]
    for face in faces:
        assert 2 <= len(face) <= 6
    bodies = _bodies(faces)
    assert len(bodies) == len(set(bodies))
    blob = "\n".join(bodies)
    for stale in ("BITWARDEN", "AES-GCM", "DECRYPTED", "STDEV", "PEERS", "UPLINK"):
        assert stale not in blob
    vault = "\n".join(faces[1])
    assert "BIP-340" in vault
    assert "FAIL-CLOSED" in vault
    assert "1.2.2" in vault or "LITE" in vault
    witness = "\n".join(faces[2])
    assert "adepthus-was-here" in witness
    assert "984943" in witness
    assert "978931" in witness
    assert "ababab|cdcdcd" in witness
    assert "984943" not in "\n".join(faces[0] + faces[1] + faces[3] + faces[4] + faces[5])


def test_rails_mkt_keeps_xtb_last_and_btc_scale():
    """MKT to last price_usd_xtb. Kurs w skali BTC nie może zwinąć się do $1.25."""
    assert _cube_hud_usd(608.62) == "$608.62"
    assert _cube_hud_usd(1250) == "$1,250.00"
    assert _cube_hud_usd(81542.37) == "$81,542.37"
    assert _cube_hud_usd(0) == "—"
    assert _cube_hud_usd(None) == "—"
    for quote in (608.62, 1250, 81542.37):
        assert _cube_hud_usd(quote) != "$1.25"
        assert abs(float(_cube_hud_usd(quote).replace("$", "").replace(",", "")) - quote) < 0.001

    parent = _parent()
    rails = "\n".join(build_cube_hud_faces(parent)[0])
    assert "$81,542" in rails
    assert "1,226/$" in rails
    assert "$608.62" in rails
    assert "363,450 sats/XBT" in rails
    assert "$1.25" not in rails
    assert "43,181" not in rails

    parent.pyblock_data["price_usd_xtb"] = 81542.37
    scaled = "\n".join(build_cube_hud_faces(parent)[0])
    assert "$81,542.37" in scaled
    assert "$1.25" not in scaled
    assert "$81.54" not in scaled


def test_engine_face_replaces_witness_when_watermark_disabled():
    faces = build_cube_hud_faces(_parent(cube_watermark_face_enabled=False))
    assert faces[2][0] == "ENGINE"
    blob = "\n".join(_bodies(faces))
    assert "adepthus-was-here" not in blob
    assert "FAIL-CLOSED" in "\n".join(faces[1])
    assert len(_bodies(faces)) == len(set(_bodies(faces)))


def _render_cube(parent):
    canvas = TimechainCanvasWidget()
    canvas.resize(520, 460)
    canvas.window = lambda: parent
    canvas.anim_frame = 12
    pixmap = QPixmap(520, 460)
    pixmap.fill(Qt.transparent)
    canvas.render(pixmap)
    canvas.anim_timer.stop()
    canvas.blink_timer.stop()
    return pixmap.toImage()


def test_cube_shadow_reads_flower_opacity_when_flower_disabled(qapp):
    """Cień kostki używa flower_opacity poza gałęzią kwiatu. Wyłączony kwiat nie może rzucać UnboundLocalError."""
    image = _render_cube(_parent(flower_enabled=False, cube_shadow=True, flower_opacity=80))
    assert image.width() == 520 and image.height() == 460
    dark = 0
    for y in range(0, image.height(), 4):
        for x in range(0, image.width(), 4):
            c = image.pixelColor(x, y)
            if c.alpha() > 15 and c.red() < 40 and c.green() < 40 and c.blue() < 40:
                dark += 1
    assert dark > 0

    flower_on = _render_cube(_parent(
        flower_enabled=True,
        cube_shadow=True,
        flower_opacity=40,
        flower_density=1,
        flower_scale=80.0,
        flower_spheres=False,
        flower_glow=False,
        flower_pulse=False,
    ))
    assert flower_on.width() == 520 and not flower_on.isNull()


def test_cube_paint_keeps_panels_inside_faces(qapp):
    canvas = TimechainCanvasWidget()
    canvas.resize(520, 460)
    parent = _parent()
    canvas.window = lambda: parent
    canvas.anim_frame = 12
    pixmap = QPixmap(520, 460)
    pixmap.fill(Qt.transparent)
    canvas.render(pixmap)
    image = pixmap.toImage()
    assert image.width() == 520 and image.height() == 460
    lit = 0
    for y in range(0, image.height(), 4):
        for x in range(0, image.width(), 4):
            c = image.pixelColor(x, y)
            if c.alpha() > 20 and (c.green() > 40 or c.red() > 40):
                lit += 1
    assert lit > 40
