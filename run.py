#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Entry point — źródło (python run.py) i zamrożony EXE (PyInstaller).
"""
from __future__ import annotations

import multiprocessing
import os
import sys


def _ensure_std_streams() -> None:
    """Bind None stdout/stderr to os.devnull in consoleless (windowed) Windows EXEs."""
    if sys.stdout is None:
        sys.stdout = open(os.devnull, "w", encoding="utf-8")
    if sys.stderr is None:
        sys.stderr = open(os.devnull, "w", encoding="utf-8")


def _prepare_environment() -> None:
    _ensure_std_streams()
    if getattr(sys, "frozen", False):
        base = os.path.dirname(sys.executable)
        os.chdir(base)
        meipass = getattr(sys, "_MEIPASS", base)
        for candidate in (
            os.path.join(meipass, "PyQt5", "Qt5", "plugins"),
            os.path.join(meipass, "PyQt5", "Qt", "plugins"),
            os.path.join(base, "_internal", "PyQt5", "Qt5", "plugins"),
        ):
            if os.path.isdir(candidate):
                os.environ["QT_QPA_PLATFORM_PLUGIN_PATH"] = candidate
                break
        # OpenCV potrafi nadpisać plugin path — zdejmujemy, jeśli wskazuje na cv2
        qpa = os.environ.get("QT_QPA_PLATFORM_PLUGIN_PATH", "")
        if "cv2" in qpa.lower():
            os.environ.pop("QT_QPA_PLATFORM_PLUGIN_PATH", None)
    else:
        here = os.path.dirname(os.path.abspath(__file__))
        os.chdir(here)
        src_dir = os.path.join(here, "src")
        for path_entry in (here, src_dir):
            if os.path.isdir(path_entry) and path_entry not in sys.path:
                sys.path.insert(0, path_entry)

    import veritas_desktop
    veritas_desktop.install_legacy_import_aliases()

    if sys.platform == "win32":
        try:
            import ctypes
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(
                "veritas.timechain.widget.21.5"
            )
        except Exception:
            pass


def _run_selftest() -> int:
    from veritas_desktop.ui.dependency_probe import run_selftest
    ok, report = run_selftest()
    stream = sys.stdout
    if stream is not None:
        try:
            stream.write(report)
            stream.flush()
        except OSError:
            pass
    return 0 if ok else 1


def _run_selftest_full() -> int:
    code = _run_selftest()
    if code != 0:
        return code
    lines = ["", "=== Extended Cryptographic & Capability Self-Test ==="]
    try:
        import veritas_lite
        from veritas_lite import pqc_core

        has_multi_pqc = hasattr(pqc_core, "PQC_SUPPORTED_ALGS")
        supported_algs = getattr(pqc_core, "PQC_SUPPORTED_ALGS", ("SLH-DSA-SHA2-128s",))
        for alg in supported_algs:
            backend = pqc_core.require_pqc_backend(alg=alg) if has_multi_pqc else pqc_core.require_pqc_backend()
            pk, sk = backend.keygen()
            sig = backend.sign(sk, b"veritas-selftest")
            if not backend.verify(pk, b"veritas-selftest", sig):
                raise RuntimeError(f"{alg} round-trip verify returned False")
            lines.append(f"OK   PQC {alg} [{backend.name}] (sig={len(sig)} B)")

        try:
            from veritas_lite.extensions.zk_shield import build_smt_shield, verify_smt_proof

            smt, _ = build_smt_shield({"rec_a": {"x": 1}})
            proof = smt.create_non_membership_proof("rec_absent")
            ok_smt, errs_smt = verify_smt_proof(proof, expected_root=smt.root_hex)
            if not ok_smt:
                raise RuntimeError(f"ZK-SHIELD SMT failed: {errs_smt}")
            lines.append("OK   VERITAS-ZK-SHIELD-V1 (256-bit SMT non-membership)")
        except ImportError:
            lines.append("SKIP VERITAS-ZK-SHIELD-V1 (requires veritas-lite >= 1.2.3)")

        from veritas_desktop.signing.adaptor_schnorr import (
            adaptor_adapt,
            adaptor_extract,
            adaptor_point_from_secret,
            adaptor_presign_digest,
            adaptor_verify_digest,
        )
        from veritas_desktop.signing.taproot_mast import build_taproot_mast
        from veritas_desktop.signing.executable_capability import CapabilityEnforcer
        from veritas_desktop.ai.domain_model_pack import DOMAIN_TEMPLATES, DomainModelGate
        from veritas_desktop.notary.bci_adapter import compute_eeg_band_powers
        from veritas_desktop.workbench.avs_mind_machine import config_from_preset, synthesize_avs_stereo
        from veritas_lite.crypto_core import xonly_pubkey_from_privkey
        import numpy as np

        sk_a = b"\x11" * 32
        pk_a = xonly_pubkey_from_privkey(sk_a)
        t_sec = b"\x22" * 32
        t_pt = adaptor_point_from_secret(t_sec)
        msg32 = b"\x33" * 32
        pre = adaptor_presign_digest(sk_a, msg32, t_pt)
        if not adaptor_verify_digest(pk_a, msg32, pre):
            raise RuntimeError("BIP-340 Adaptor verify failed")
        final_sig = adaptor_adapt(pre, t_sec)
        rec_t = adaptor_extract(pre, final_sig, pubkey_xonly=pk_a, msg32=msg32)
        if rec_t != t_sec:
            raise RuntimeError("BIP-340 Adaptor witness extraction mismatch")
        mast = build_taproot_mast(pk_a.hex(), [("l1", bytes.fromhex("51"))])
        if len(mast.output_pubkey_xonly_hex) != 64:
            raise RuntimeError("Taproot MAST output key invalid")
        assert CapabilityEnforcer is not None and DomainModelGate is not None and len(DOMAIN_TEMPLATES) >= 4
        lines.append("OK   Executable Signatures (BIP-340 Adaptor + Taproot MAST + Capability AST + DomainModelGate)")

        t_axis = np.linspace(0.0, 1.0, 256, endpoint=False)
        eeg_sig = (15.0 * np.sin(2.0 * np.pi * 10.0 * t_axis))[None, :]
        bands = compute_eeg_band_powers(eeg_sig, sampling_rate_hz=256.0)
        assert isinstance(bands, dict)
        cfg = config_from_preset("alpha_calm", duration_s=0.25)
        avs_pcm = synthesize_avs_stereo(cfg)
        assert avs_pcm.shape[1] == 2
        lines.append("OK   Domain Model Pack + BCI/EEG Band Analyzer + AVS Mind Machine")

        for opt_mod in ("veritas_core", "cv2", "serial"):
            __import__(opt_mod)
            lines.append(f"OK   Native/Sensor module: {opt_mod}")

        lines.append(f"Extended Self-Test OK (veritas_lite {veritas_lite.__version__}).\n")
    except Exception as exc:
        lines.append(f"FAIL Extended Self-Test: {type(exc).__name__}: {exc}\n")
        try:
            sys.stdout.write("\n".join(lines))
            sys.stdout.flush()
        except OSError:
            pass
        return 1

    try:
        sys.stdout.write("\n".join(lines))
        sys.stdout.flush()
    except OSError:
        pass
    return 0


def main() -> None:
    if "--selftest-full" in sys.argv:
        _prepare_environment()
        raise SystemExit(_run_selftest_full())
    if "--selftest" in sys.argv:
        _prepare_environment()
        raise SystemExit(_run_selftest())
    if "--notary-widget" in sys.argv:
        _prepare_environment()
        from veritas_desktop.ui.notary_widget import run_notary_widget
        compact = "--compact" in sys.argv
        extra = [a for a in sys.argv[1:] if not a.startswith("-")]
        raise SystemExit(run_notary_widget(initial_path=extra[0] if extra else None, compact=compact))
    _prepare_environment()
    try:
        from veritas_desktop.ui.timechain_app_qt import main as qt_main
        qt_main()
    except Exception as err:
        import logging
        logging.critical(f"Krytyczny błąd startu aplikacji: {err}", exc_info=True)
        if sys.platform == "win32":
            try:
                import ctypes
                ctypes.windll.user32.MessageBoxW(
                    0,
                    f"Nie udało się uruchomić aplikacji Veritas Timechain:\n\n{err}\n\nUruchom: check_deps.py lub scripts\\04_install_python_deps.bat aby zainstalować wymagane biblioteki.",
                    "Błąd Startu — Veritas Timechain",
                    0x10 | 0x10000
                )
            except Exception:
                pass
        raise


if __name__ == "__main__":
    multiprocessing.freeze_support()
    main()
