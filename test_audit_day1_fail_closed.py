# -*- coding: utf-8 -*-
"""Dzień 1 audytu: P0-3, P0-4, P1-7(c), P1-1 — fail-closed, bez zmyślonych wartości."""
import json

import pytest

from audit_trail import VeritasAuditTrail


def _write_chain(path: str) -> None:
    VeritasAuditTrail.append_onchain_record(
        txid="ab" * 32,
        seal_id="0x01",
        payload_hex="6a04",
        broadcast_method="test",
        log_path=path,
    )


def _stamp(path: str, **fields) -> None:
    with open(path, "r", encoding="utf-8") as handle:
        record = json.loads(handle.readline())
    record.update(fields)
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(json.dumps(record, ensure_ascii=False) + "\n")


def _verify(path: str):
    return VeritasAuditTrail.verify_audit_trail_integrity(log_path=path)


def test_unsigned_chain_still_verifies(tmp_path):
    path = str(tmp_path / "audit.jsonl")
    _write_chain(path)
    ok, count, msg = _verify(path)
    assert ok is True
    assert count == 1
    assert "NIENARUSZONY" in msg
    assert _verify(path).entries[0]["signature_status"] == "UNSIGNED"


def test_damaged_schnorr_is_not_ok(tmp_path):
    path = str(tmp_path / "audit.jsonl")
    _write_chain(path)
    _stamp(path, signer_pubkey="11" * 32, schnorr_signature="22" * 64)
    result = _verify(path)
    ok, _count, msg = result
    assert ok is False
    assert "NIENARUSZONY" not in msg
    assert result.entries[0]["signature_status"] == "INVALID"


def test_verify_exception_is_unverifiable_not_ok(tmp_path, monkeypatch):
    path = str(tmp_path / "audit.jsonl")
    _write_chain(path)
    _stamp(path, signer_pubkey="11" * 32, schnorr_signature="22" * 64)

    def _boom(*_args, **_kwargs):
        raise RuntimeError("moduł weryfikacji niedostępny")

    monkeypatch.setattr("identity_engine.verify_schnorr_signature", _boom)
    result = _verify(path)
    ok, _count, msg = result
    assert ok is False
    assert "NIENARUSZONY" not in msg
    assert result.entries[0]["signature_status"] == "UNVERIFIABLE"
    assert "RuntimeError" in result.entries[0]["detail"]


def test_signature_without_pubkey_is_not_ok(tmp_path):
    path = str(tmp_path / "audit.jsonl")
    _write_chain(path)
    _stamp(path, signer_pubkey="", schnorr_signature="ab" * 64)
    result = _verify(path)
    ok, _count, msg = result
    assert ok is False
    assert "NIENARUSZONY" not in msg
    assert result.entries[0]["signature_status"] == "INVALID"


def test_pubkey_without_signature_is_not_ok(tmp_path):
    path = str(tmp_path / "audit.jsonl")
    _write_chain(path)
    _stamp(path, signer_pubkey="aa" * 32, schnorr_signature="")
    result = _verify(path)
    ok, _count, msg = result
    assert ok is False
    assert "NIENARUSZONY" not in msg
    assert result.entries[0]["signature_status"] == "INVALID"


def test_parse_psbt_without_embit_does_not_invent_signers(monkeypatch):
    import multisig_engine as engine

    monkeypatch.setattr(engine, "HAS_EMBIT", False)
    info = engine.parse_psbt_info("cHNidP" + ("A" * 400))
    assert info["valid"] is False
    assert info["signers"] == []
    assert info["signatures_collected"] == 0
    assert info["is_finalizable"] is False
    assert "embit" in info.get("error", "").lower()


def test_multisig_address_without_embit_raises(monkeypatch):
    import multisig_engine as engine

    monkeypatch.setattr(engine, "HAS_EMBIT", False)
    participant = engine.MultiSigKeyParticipant("Local", "xpub6test", "00000000")
    identity = engine.VeritasMultiSigIdentity("Suite", [participant, participant], threshold=2)
    with pytest.raises(ImportError, match="embit"):
        identity.calculate_multisig_address(0)


def test_multisig_address_error_does_not_return_fake_bc1q(monkeypatch):
    import multisig_engine as engine

    monkeypatch.setattr(engine, "HAS_EMBIT", True)

    def _broken(*_args, **_kwargs):
        raise RuntimeError("derywacja uszkodzona")

    monkeypatch.setattr(engine.bip32.HDKey, "from_base58", _broken)
    participant = engine.MultiSigKeyParticipant("Local", "xpub6test", "00000000")
    identity = engine.VeritasMultiSigIdentity("Suite", [participant, participant], threshold=2)
    with pytest.raises(RuntimeError, match="derywacja uszkodzona"):
        identity.calculate_multisig_address(0)


def test_estimate_fee_error_is_none_not_one_sat(monkeypatch):
    from electrum_client import ElectrumStratumClient

    client = ElectrumStratumClient("127.0.0.1", 50001, use_ssl=False, timeout=0.2)

    def _down(*_args, **_kwargs):
        raise ConnectionError("serwer nie odpowiada")

    monkeypatch.setattr(client, "request", _down)
    assert client.estimate_fee(6) is None


def test_fetch_telemetry_marks_fee_estimate_not_ok(monkeypatch):
    from electrum_client import ElectrumStratumClient

    client = ElectrumStratumClient("127.0.0.1", 50001, use_ssl=False, timeout=0.2)
    monkeypatch.setattr(client, "connect", lambda: None)
    monkeypatch.setattr(client, "close", lambda: None)
    monkeypatch.setattr(client, "server_version", lambda: ["Fulcrum", "1.4"])
    monkeypatch.setattr(client, "get_tip_header", lambda: {"height": 850000, "hash": "ab" * 32, "hex": ""})
    monkeypatch.setattr(client, "estimate_fee", lambda _blocks=6: None)
    data = client.fetch_telemetry()
    assert data["fee_estimate_ok"] is False
    assert data["fee_fastest"] is None
    assert data["fee_halfhour"] is None
    assert data["fee_hour"] is None
    assert data["fee_fastest"] != 1


def test_probe_records_non_import_error(monkeypatch):
    import dependency_probe

    real_import = dependency_probe.importlib.import_module

    def _boom(name, *args, **kwargs):
        if name == "veritas_probe_missing_mod":
            raise OSError("DLL load failed: _cffi_backend")
        return real_import(name, *args, **kwargs)

    monkeypatch.setattr(dependency_probe.importlib, "import_module", _boom)
    result = dependency_probe.probe_import("veritas_probe_missing_mod", "veritas-probe")
    assert result["ok"] is False
    assert result["error_type"] == "OSError"
    assert "DLL load failed" in result["error"]
    assert result["traceback"]


def test_frozen_missing_message_names_exception_and_skips_pip(tmp_path, monkeypatch):
    import dependency_probe

    monkeypatch.setattr(dependency_probe, "is_frozen", lambda: True)
    monkeypatch.setattr(dependency_probe, "startup_error_log_path", lambda: str(tmp_path / "startup_error.log"))
    probe = {
        "ok": False,
        "error_type": "ImportError",
        "error": "No module named urllib3",
        "traceback": "Traceback (most recent call last):\nImportError: No module named urllib3\n",
        "version": None,
        "module": "requests",
    }
    text = dependency_probe.missing_dependency_message("requests", probe)
    assert "ImportError: No module named urllib3" in text
    assert "pip install" not in text.lower()
    assert "ponownie" in text.lower()
    assert "startup_error.log" in text
    assert (tmp_path / "startup_error.log").is_file()
