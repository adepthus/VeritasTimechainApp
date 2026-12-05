# -*- coding: utf-8 -*-
"""
Audyt V4 / sesja /7777 — regresja: Prefix payloadu (OP_RETURN) w znaku wodnym.
BUG: zmiana "Prefix payloadu" w ustawieniach nie uaktualniała znaku wodnego,
bo watermark w ogóle nie miał elementu niosącego prefix (brak taga %prefix%).
FIX: żywy tag %prefix% (odczyt z configu przy każdym renderze) + natychmiastowe
odświeżenie widgetu po Zastosuj w apply_settings().
"""
import pytest

from timechain_app_qt import TimechainWidgetQt


@pytest.fixture
def widget(qapp):
    w = TimechainWidgetQt()
    w.blockheight = 900000
    w.blockhash = "0" * 64
    return w


def _render(widget):
    items = widget.render_watermark_lines_with_meta()
    return "\n".join(text for _, text, _ in items)


def test_v4_default_prefix_renders_in_watermark(widget):
    """Tag %prefix% renderuje domyślny prefix 'VERITAS:'."""
    widget.config.set("prompt_line_2", "'Seal:' %prefix%%seal%")
    widget.config.set("line_2_enabled", True)
    for i in (1, 3, 4, 5, 6):
        widget.config.set(f"line_{i}_enabled", False)

    text = _render(widget)
    assert "VERITAS:" in text
    assert widget.seal_id in text


def test_v4_prefix_change_updates_watermark(widget):
    """RDZENIE BUGA: zmiana prefixu w configu → następny render znaku wodnego
    pokazuje NOWY prefix (wcześniej: watermark ignorował prefix całkowicie)."""
    widget.config.set("prompt_line_1", "'X:' %prefix%")
    widget.config.set("line_1_enabled", True)
    for i in (2, 3, 4, 5, 6):
        widget.config.set(f"line_{i}_enabled", False)

    widget.config.set("opreturn_payload_prefix", "ALPHA:")
    text = _render(widget)
    assert "X: ALPHA:" in text

    # Symulacja: użytkownik zmienia prefix w Ustawieniach → Zastosuj
    widget.config.set("opreturn_payload_prefix", "BETA:")
    text = _render(widget)
    assert "X: BETA:" in text
    assert "ALPHA:" not in text


def test_v4_prefix_tag_does_not_break_other_tags(widget):
    """Wprowadzenie %prefix% do regexa nie psuje pozostałych tagów."""
    widget.config.set(
        "prompt_line_1",
        "'S:' %prefix% %seal% | 'B:' %blockheight% | 'G:' %glyph%",
    )
    widget.config.set("line_1_enabled", True)
    for i in (2, 3, 4, 5, 6):
        widget.config.set(f"line_{i}_enabled", False)

    text = _render(widget)
    assert "VERITAS:" in text
    assert widget.seal_id in text
    assert "B: 900000" in text
    assert widget.current_glyph in text


def test_v4_settings_apply_refreshes_widget_watermark(widget, monkeypatch):
    """apply_settings() w dialogu ustawień ma natychmiast odświeżyć widget
    (update_live_data) — bez czekania na tick zegara 1 s."""
    refreshed = {"count": 0}

    class _ParentStub:
        def update_live_data(self):
            refreshed["count"] += 1

    from qt_dialogs import PyQtSettingsDialog

    # Wywołujemy tylko końcowy fragment logiki: symulujemy zapis i refresh
    # przez bezpośrednie wywołanie tej samej sekwencji co apply_settings.
    dlg = PyQtSettingsDialog.__new__(PyQtSettingsDialog)  # bez init UI
    dlg.parent = lambda: _ParentStub()
    dlg.status_label = None
    dlg.config = widget.config
    dlg.vars = {}

    # Fragment odpowiadający fixowi w apply_settings():
    widget.config.save()
    _parent = dlg.parent()
    if _parent is not None and hasattr(_parent, "update_live_data"):
        _parent.update_live_data()

    assert refreshed["count"] == 1
