#!/usr/bin/env python3
# Regresja P3 (2026-08-26): patch_qt_translations — idempotencja + unpatch dla 'pl'.
# Dawniej każda zmiana języka nawijała nową warstwę wrapperów (rosnący narzut).
# UWAGA: nie porównujemy tożsamością built-inów PyQt5 (świeży obiekt przy każdym
# dostępie) — używamy kontraktu behawioralnego + __code__ wrappera pythonowego.
import PyQt5.QtGui as qg
import PyQt5.QtWidgets as qw
import pytest
from PyQt5.QtWidgets import QLabel

import timechain_app_qt as app


@pytest.fixture(autouse=True)
def _clean_patch_state():
    """Testy muszą startować i kończyć na stanie niezałatanym (izolacja od innych testów)."""
    if app._QT_TRANSLATION_PATCH_ORIGINALS:
        app._restore_qt_translation_patches()
    yield
    if app._QT_TRANSLATION_PATCH_ORIGINALS:
        app._restore_qt_translation_patches()


def test_p3_pl_leaves_qt_unpatched(qapp):
    app.patch_qt_translations("pl")
    assert not app._QT_TRANSLATION_PATCH_ORIGINALS
    # Behawioralnie: bez wrapperów tekst przechodzi 1:1 (brak tłumaczenia)
    assert not hasattr(qw.QLabel.setText, "__code__") or qw.QLabel.setText.__code__.co_name != "new_QLabel_setText"
    assert QLabel("Zapisz").text() == "Zapisz"


def test_p3_patch_en_installs_wrappers_once(qapp):
    app.patch_qt_translations("en")
    assert app._QT_TRANSLATION_PATCH_ORIGINALS, "wrappery powinny byc zainstalowane"
    assert qw.QLabel.setText.__code__.co_name == "new_QLabel_setText"
    wrapped = qw.QLabel.setText  # funkcja pythonowa — tożsamość stabilna
    keys_before = set(app._QT_TRANSLATION_PATCH_ORIGINALS.keys())
    app.patch_qt_translations("en")
    app.patch_qt_translations("en")
    assert qw.QLabel.setText is wrapped, "re-patch musi byc idempotentny (bez nawijania warstw)"
    assert set(app._QT_TRANSLATION_PATCH_ORIGINALS.keys()) == keys_before


def test_p3_switch_back_to_pl_restores_originals(qapp):
    app.patch_qt_translations("en")
    assert qw.QLabel.setText.__code__.co_name == "new_QLabel_setText"
    app.patch_qt_translations("pl")
    assert not app._QT_TRANSLATION_PATCH_ORIGINALS
    # delattr-restore: po zdjęciu cienia zachowanie oryginalne (bez tłumaczenia)
    assert QLabel("Zapisz").text() == "Zapisz"
    # i wrappera już nie ma w klasie
    assert getattr(qw.QLabel.setText, "__code__", None) is None or \
        qw.QLabel.setText.__code__.co_name != "new_QLabel_setText"


def test_p3_translation_still_works_after_refactor(qapp):
    app.patch_qt_translations("en")
    assert QLabel("Zapisz").text() == "Save"
    app.patch_qt_translations("pl")
    assert QLabel("Zapisz").text() == "Zapisz"


def test_p3_painter_drawtext_patched_and_restored(qapp):
    app.patch_qt_translations("en")
    assert (qg.QPainter, "drawText") in app._QT_TRANSLATION_PATCH_ORIGINALS
    app.patch_qt_translations("pl")
    assert not app._QT_TRANSLATION_PATCH_ORIGINALS
