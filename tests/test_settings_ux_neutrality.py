# -*- coding: utf-8 -*-
"""
Testy UX i neutralności opisów XTB (Blake2b) vs BTC (SHA-256d) w oknie Ustawień.
Weryfikuje:
1. Poprawną inicjalizację PyQtSettingsDialog w trybie offscreen (PL/EN, różne motywy).
2. Brak języka polemicznego/stronniczego w zakładce Dane i Integracje (XTB i BTC) oraz Veritas.
3. Pełne, nieucięte etykiety głównych zakładek i podzakładek (ElideNone + szerokość >= szerokość tekstu).
4. Symetryczne, techniczne karty informacyjne dla Rail A (XTB) i Rail B (BTC).
5. Czytelne statusy (badges) obok przycisków testowania połączeń oraz neutralność w 7 plikach locales/*.json.
"""

import json
import os
import re
import sys

import pytest

os.environ["QT_QPA_PLATFORM"] = "offscreen"

from PyQt5.QtCore import Qt
from PyQt5.QtWidgets import QApplication, QLabel

from qt_dialogs import PyQtSettingsDialog
from timechain_config import ConfigManager


@pytest.fixture(scope="module")
def app():
    inst = QApplication.instance()
    if inst is None:
        inst = QApplication(sys.argv)
    return inst


def _collect_plain_text(widget) -> str:
    """Zbiera czysty tekst ze wszystkich QLabel wewnątrz przekazanego widgetu."""
    chunks = []
    for lbl in widget.findChildren(QLabel):
        raw = lbl.text() or ""
        plain = re.sub(r"<[^>]+>", " ", raw)
        plain = re.sub(r"\s+", " ", plain).strip()
        if plain:
            chunks.append(plain)
    return "\n".join(chunks)


def test_settings_dialog_instantiates_offscreen_all_tabs(app, tmp_path):
    """Okno ustawień tworzy się poprawnie w offscreen i pozwala przełączać wszystkie karty."""
    cfg = ConfigManager(filename=str(tmp_path / "settings_ux.json"))
    cfg.set("language", "pl")
    cfg.set("glass_neon_theme", "matrix")

    dlg = PyQtSettingsDialog(cfg, None)
    dlg.show()
    app.processEvents()

    assert dlg.tabs.count() == 6
    assert dlg.data_subtabs.count() == 3

    for i in range(dlg.tabs.count()):
        dlg.tabs.setCurrentIndex(i)
        app.processEvents()

    dlg.tabs.setCurrentIndex(2)
    for j in range(dlg.data_subtabs.count()):
        dlg.data_subtabs.setCurrentIndex(j)
        app.processEvents()

    dlg.close()


def test_data_tab_and_veritas_neutrality_no_polemics(app, tmp_path):
    """W tekstach Dane i Integracje (XTB i BTC) oraz Veritas nie ma sformułowań polemicznych/stronniczych."""
    cfg = ConfigManager(filename=str(tmp_path / "neutrality.json"))
    cfg.set("language", "pl")
    dlg = PyQtSettingsDialog(cfg, None)

    xtb_text = _collect_plain_text(dlg.subtab_chain_a).lower()
    btc_text = _collect_plain_text(dlg.subtab_chain_b).lower()
    veritas_text = _collect_plain_text(dlg.tab_veritas).lower()

    combined = "\n".join([xtb_text, btc_text, veritas_text])

    forbidden_phrases = [
        "spam",
        "zanieczyszczenia",
        "kanoniczny upgrade",
        "bezwzględna funkcja celu",
        "tylko pieniądz",
        "obciążony narzutem",
        "witness bloat",
        "łańcuch legacy",
        "legacy chain",
        "jedyny prawdziwy",
    ]
    for phrase in forbidden_phrases:
        assert phrase not in combined, f"Wykryto polemiczną/stronniczą frazę w UI ustawień: {phrase!r}"

    dlg.close()


def test_subtabs_and_main_tabs_unclipped_and_complete(app, tmp_path):
    """Podzakładki XTB (Blake2b), BTC (SHA-256d), Tor oraz główne zakładki mają pełne, nieucięte etykiety."""
    from i18n_engine import I18nEngine
    I18nEngine.get_instance().set_language("pl")
    cfg = ConfigManager(filename=str(tmp_path / "tabs_unclipped.json"))
    cfg.set("language", "pl")
    dlg = PyQtSettingsDialog(cfg, None)
    dlg.resize(1200, 900)
    dlg.tabs.setCurrentIndex(2)
    dlg.show()
    app.processEvents()

    sub_labels = [dlg.data_subtabs.tabText(i) for i in range(dlg.data_subtabs.count())]
    assert "XTB (Blake2b)" in sub_labels[0], f"Niepełna etykieta podzakładki 0: {sub_labels[0]!r}"
    assert "BTC (SHA-256d)" in sub_labels[1], f"Niepełna etykieta podzakładki 1: {sub_labels[1]!r}"
    assert "Tor" in sub_labels[2] and "Globalne" in sub_labels[2], f"Niepełna etykieta podzakładki 2: {sub_labels[2]!r}"
    # Sprawdź, że ampersand jest poprawnie ucieknięty (&&), aby Qt nie traktował go jako mnemonika
    if "&" in sub_labels[2]:
        assert "&&" in sub_labels[2], f"Nieucieknięty '&' w etykiecie podzakładki Tor: {sub_labels[2]!r}"

    for tw_name, tw in [("main_tabs", dlg.tabs), ("data_subtabs", dlg.data_subtabs)]:
        bar = tw.tabBar()
        assert bar.elideMode() == Qt.ElideNone, f"{tw_name} powinien mieć Qt.ElideNone"
        fm = bar.fontMetrics()
        for i in range(tw.count()):
            clean = tw.tabText(i).replace("&&", "&")
            rect = bar.tabRect(i)
            adv = fm.horizontalAdvance(clean) if hasattr(fm, "horizontalAdvance") else fm.width(clean)
            assert rect.width() >= adv + 16, (
                f"Zakładka {tw_name}[{i}] ({clean!r}) za wąska: rect_w={rect.width()}, text_w={adv}"
            )

    dlg.close()


def test_symmetric_technical_info_cards_xtb_and_btc(app, tmp_path):
    """Obie karty (XTB i BTC) są obecne, symetryczne i zawierają rzetelne dane techniczne obu sieci."""
    cfg = ConfigManager(filename=str(tmp_path / "cards.json"))
    cfg.set("language", "pl")
    dlg = PyQtSettingsDialog(cfg, None)

    card_a = dlg.subtab_chain_a.findChild(object, "chain_info_card_a")
    card_b = dlg.subtab_chain_b.findChild(object, "chain_info_card_b")
    assert card_a is not None, "Brak karty informacyjnej chain_info_card_a (XTB)"
    assert card_b is not None, "Brak karty informacyjnej chain_info_card_b (BTC)"

    xtb_text = _collect_plain_text(card_a)
    for token in ("XTB", "Blake2b", "Rail A", "datacarrier=0", "The Carousel", "96%", "3%", "1%", "Stratum V1", "Stratum V2"):
        assert token in xtb_text, f"Brak elementu technicznego {token!r} w karcie XTB"

    btc_text = _collect_plain_text(card_b)
    for token in ("BTC", "SHA-256d", "Rail B", "Proof-of-Work", "OpenTimestamps", "OP_RETURN", "Taproot", "Bitcoin Core", "mempool.space"):
        assert token in btc_text, f"Brak elementu technicznego {token!r} w karcie BTC"

    dlg.close()


def test_ping_status_badges_no_empty_boxes(app, tmp_path):
    """Statusy obok przycisków testu połączenia pokazują czytelny badge zamiast pustej ramki."""
    cfg = ConfigManager(filename=str(tmp_path / "badges.json"))
    cfg.set("language", "pl")
    dlg = PyQtSettingsDialog(cfg, None)

    for attr in (
        "lbl_node_test_status",
        "lbl_node_b_test_status",
        "lbl_el_test_status",
        "lbl_el_b_test_status",
        "lbl_tor_status",
    ):
        lbl = getattr(dlg, attr)
        assert "Nie testowano" in lbl.text(), f"{attr} powinien pokazywać neutralny badge domyślny"

    dlg._set_ping_badge(dlg.lbl_node_test_status, "ok", "✅ OK — 12 ms")
    assert "OK" in dlg.lbl_node_test_status.text()
    assert "#2ECC71" in dlg.lbl_node_test_status.styleSheet()

    dlg._set_ping_badge(dlg.lbl_node_test_status, "error", "❌ Błąd — timeout")
    assert "Błąd" in dlg.lbl_node_test_status.text()
    assert "#E74C3C" in dlg.lbl_node_test_status.styleSheet()

    dlg.close()


def test_locales_neutral_opr_header_and_escaped_tor_tab():
    """Wszystkie 7 plików locales/*.json ma neutralny nagłówek OP_RETURN (bez 'Legacy') i poprawny tab Tor."""
    locales_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "locales")
    for lang in ("pl", "en", "de", "fr", "es", "nl", "sv"):
        with open(os.path.join(locales_dir, f"{lang}.json"), "r", encoding="utf-8") as fh:
            data = json.load(fh)
        opr_hdr = data.get("settings.veritas_opr_hdr", "")
        assert "legacy" not in opr_hdr.lower(), f"Klucz settings.veritas_opr_hdr w {lang}.json nadal zawiera 'legacy': {opr_hdr!r}"
        assert "BTC" in opr_hdr and "SHA-256d" in opr_hdr, f"Brak 'BTC' / 'SHA-256d' w {lang}.json: {opr_hdr!r}"

        tor_tab = data.get("settings.node_subtab_global", "")
        assert "Tor" in tor_tab
        # Jeżeli zawiera '&', musi być ucieknięte jako '&&'
        stripped_escaped = tor_tab.replace("&&", "")
        assert "&" not in stripped_escaped, f"Nieucieknięty '&' w settings.node_subtab_global ({lang}.json): {tor_tab!r}"
