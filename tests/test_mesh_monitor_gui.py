# -*- coding: utf-8 -*-
"""GUI monitora Veritas Mesh — peery, start/stop, dry-run bez gniazd."""
import pytest
from PyQt5.QtCore import Qt

from mesh_runtime import MeshRuntime
from qt_dialogs import PyQtMeshMonitorDialog


def test_mesh_runtime_dry_run_start_stop():
    rt = MeshRuntime(dry_run=True)
    assert rt.running is False
    assert rt.start() is True
    snap = rt.snapshot()
    assert snap["running"] is True
    assert snap["dry_run"] is True
    assert snap["node_id"]
    peer = rt.add_peer_manual("10.0.0.8", 8333)
    assert peer is not None
    snap = rt.snapshot()
    assert any(p.get("address") == "10.0.0.8" for p in snap["peers"])
    assert rt.connect_peer("10.0.0.8", 8333) is True
    rt.stop()
    assert rt.running is False


def test_mesh_monitor_dialog_constructs(qapp):
    rt = MeshRuntime(dry_run=True)
    dlg = PyQtMeshMonitorDialog(parent=None, runtime=rt)
    dlg.setAttribute(Qt.WA_DeleteOnClose, False)
    assert dlg.table.columnCount() == 8
    assert dlg.btn_start is not None
    dlg.btn_start.click()
    assert rt.running is True
    dlg.refresh()
    assert "WŁĄCZONY" in dlg.lbl_status.text() or "ON" in dlg.lbl_status.text() or "EIN" in dlg.lbl_status.text()
    dlg.btn_stop.click()
    assert rt.running is False
    dlg.close()


def test_main_window_has_mesh_runtime_and_menu_hook():
    from timechain_app_qt import TimechainWidgetQt
    assert hasattr(TimechainWidgetQt, "open_mesh_dialog")
    assert hasattr(TimechainWidgetQt, "_ensure_mesh_runtime")
