# -*- mode: python ; coding: utf-8 -*-
"""
PyInstaller 6.22 / Windows 11.
NIE wołamy collect_submodules('OpenGL') — to ładuje Tk/Togl/GLES3 i wisi.
NIE wołamy collect_all('PyQt5') — hook-PyQt5.py już zbiera pluginy.
UPX OFF — psuje Qt5Core.dll / qwindows.dll.
"""
import inspect
import os
import sys
from PyInstaller.building.build_main import Analysis
from PyInstaller.building.api import PYZ, EXE, COLLECT
from PyInstaller.utils.hooks import collect_submodules
try:
    from PyInstaller.utils.hooks import collect_data_files, copy_metadata
except Exception:
    collect_data_files = None
    copy_metadata = None

block_cipher = None
ROOT = os.path.abspath(".")
SRC = os.path.join(ROOT, "src")
if SRC not in sys.path:
    sys.path.insert(0, SRC)

HIDDEN = [
    "PyQt5", "PyQt5.QtCore", "PyQt5.QtGui", "PyQt5.QtWidgets", "PyQt5.QtOpenGL",
    "PyQt5.sip",
    "PyQt5._QOpenGLFunctions_2_0", "PyQt5._QOpenGLFunctions_2_1",
    "OpenGL", "OpenGL.GL", "OpenGL.GL.shaders", "OpenGL.GLU",
    "OpenGL.platform", "OpenGL.platform.win32", "OpenGL.platform.ctypesloader",
    "OpenGL.arrays", "OpenGL.arrays.ctypesarrays", "OpenGL.arrays.numpymodule",
    "OpenGL.converters", "OpenGL.raw.GL", "OpenGL.raw.GL._types",
    "embit", "embit.bip39", "embit.bip32", "embit.ec", "embit.script",
    "embit.transaction", "embit.psbt",
    "cryptography", "cryptography.fernet",
    "cryptography.hazmat.primitives.ciphers.aead",
    "numpy", "PIL", "PIL.Image", "PIL.ImageDraw", "PIL.ImageFont", "PIL.ImageGrab",
    "requests", "urllib3", "certifi", "idna", "charset_normalizer", "qrcode", "socks", "websocket", "cffi",
    "pikepdf", "reportlab", "opentimestamps", "keyring", "hwilib", "mss",
    "veritas_lite", "veritas_lite._json_strict", "veritas_lite.pqc_core",
    "veritas_lite.stream", "veritas_lite._stream_merkle",
    "veritas_lite.extensions", "veritas_lite.extensions.dual_rail",
    "veritas_lite.extensions.zk_shield",
    "veritas_core",
    "veritas_desktop", "veritas_desktop._compat", "veritas_desktop._paths",
    # notary zone
    "veritas_desktop.notary", "veritas_desktop.notary._veritas_lite_bridge",
    "veritas_desktop.notary.audit_trail", "veritas_desktop.notary.bci_adapter",
    "veritas_desktop.notary.live_capture", "veritas_desktop.notary.streaming_seal_engine",
    "veritas_desktop.notary.timestamp_engine", "veritas_desktop.notary.veritas_engine",
    "veritas_desktop.notary.veritas_manifest", "veritas_desktop.notary.veritas_stream_engine",
    "veritas_desktop.notary.wire_format",
    # signing zone
    "veritas_desktop.signing", "veritas_desktop.signing.adaptor_schnorr",
    "veritas_desktop.signing.airgap_qr",
    "veritas_desktop.signing.bip39_engine", "veritas_desktop.signing.bip47_taproot_payment",
    "veritas_desktop.signing.derivation_paths", "veritas_desktop.signing.dual_chain_wallet",
    "veritas_desktop.signing.duress_lock", "veritas_desktop.signing.entropy_engine",
    "veritas_desktop.signing.executable_capability",
    "veritas_desktop.signing.hwi_engine", "veritas_desktop.signing.identity_engine",
    "veritas_desktop.signing.multisig_engine", "veritas_desktop.signing.sign_and_broadcast",
    "veritas_desktop.signing.signature_utils", "veritas_desktop.signing.taproot_mast",
    "veritas_desktop.signing.verify_taproot",
    "veritas_desktop.signing.wallet_utxo",
    # ai zone
    "veritas_desktop.ai", "veritas_desktop.ai.domain_model_pack",
    "veritas_desktop.ai.veritas_ai_bundle",
    "veritas_desktop.ai.veritas_ai_receipt", "veritas_desktop.ai.veritas_ai_verify",
    "veritas_desktop.ai.veritas_check", "veritas_desktop.ai.veritas_iteration_loop",
    # network zone
    "veritas_desktop.network", "veritas_desktop.network.electrum_client",
    "veritas_desktop.network.gossip_protocol", "veritas_desktop.network.mesh_runtime",
    "veritas_desktop.network.mesh_transport", "veritas_desktop.network.nip05_engine",
    "veritas_desktop.network.node_engine", "veritas_desktop.network.nostr_gossip",
    "veritas_desktop.network.peer_discovery", "veritas_desktop.network.pyblock_quote",
    "veritas_desktop.network.tor_engine",
    # ui zone
    "veritas_desktop.ui", "veritas_desktop.ui.capture_engine",
    "veritas_desktop.ui.dependency_probe", "veritas_desktop.ui.dual_chain_wallet_dialog",
    "veritas_desktop.ui.glass_terminal", "veritas_desktop.ui.i18n_engine",
    "veritas_desktop.ui.notary_widget", "veritas_desktop.ui.notary_widget.bci_avs_dialog",
    "veritas_desktop.ui.notary_widget.camera_dialogs",
    "veritas_desktop.ui.notary_widget.capability_dialog",
    "veritas_desktop.ui.notary_widget.controller",
    "veritas_desktop.ui.notary_widget.domain_pack_dialog",
    "veritas_desktop.ui.notary_widget.epistemic_card", "veritas_desktop.ui.notary_widget.workers",
    "veritas_desktop.ui.notary_widget.widget", "veritas_desktop.ui.qt_compat",
    "veritas_desktop.ui.qt_customizer", "veritas_desktop.ui.qt_dialogs",
    "veritas_desktop.ui.timechain_app_qt", "veritas_desktop.ui.timechain_config",
    "veritas_desktop.ui.ui_theme", "veritas_desktop.ui.watermark_ticker",
    # workbench zone
    "veritas_desktop.workbench", "veritas_desktop.workbench.audio_reactive",
    "veritas_desktop.workbench.avs_mind_machine",
    "veritas_desktop.workbench.block_fx_engine", "veritas_desktop.workbench.gel_cyber_presets",
    "veritas_desktop.workbench.gel_prism", "veritas_desktop.workbench.gpu_engine",
    "veritas_desktop.workbench.screensaver", "veritas_desktop.workbench.shader_cache",
    "veritas_desktop.workbench.shader_presets", "veritas_desktop.workbench.shader_step_budget",
    "veritas_desktop.workbench.shader_visualizer", "veritas_desktop.workbench.sound_engine",
]

# Tylko małe paczki — NIE OpenGL, NIE soundcard, NIE PyQt5
# Pakiety, których cichy brak w bundlu jest krytyczny dla działania aplikacji
# (patrz check_deps.py) — jeśli collect_submodules() zawiedzie dla któregoś
# z nich, build MUSI się zatrzymać z jawnym błędem, a nie po cichu wydać
# .exe bez tej biblioteki. To dokładnie ten rodzaj "fałszywego działa"
# zamiast jawnego "nie działa", którego ta aplikacja z zasady unika.
CRITICAL_PKGS = {"veritas_lite", "requests", "urllib3", "certifi", "idna", "charset_normalizer"}
_collect_failures = []
for pkg in ("veritas_desktop", "veritas_lite", "veritas_lite.extensions", "embit", "cryptography", "qrcode", "requests", "urllib3", "certifi", "idna", "charset_normalizer"):
    try:
        HIDDEN.extend(collect_submodules(pkg))
    except Exception as e:
        _collect_failures.append((pkg, str(e)))
        print(f"[timechain.spec] OSTRZEZENIE: collect_submodules('{pkg}') nie powiodlo sie: {e}")

_critical_failures = [pkg for pkg, _ in _collect_failures if pkg in CRITICAL_PKGS]
if _critical_failures:
    raise SystemExit(
        "[timechain.spec] BLAD KRYTYCZNY: nie udalo sie zebrac modulow dla: "
        + ", ".join(_critical_failures)
        + ". Najczesciejsza przyczyna: pakiet nie jest zainstalowany w aktywnym "
        + "venv uzywanym do budowania (sprawdz requirements.txt i uruchom "
        + "'pip install -r requirements.txt' w tym samym srodowisku, ktorym "
        + "wolasz pyinstaller). Build zatrzymany celowo, zeby nie wyprodukowac "
        + ".exe brakujacego krytycznej zaleznosci w milczeniu."
    )

# Jawna weryfikacja w interpreterze budujacym .exe -- ten sam warunek, ktory
# przy braku 'requests' generowal wczesniej mylacy dialog "-m pip install
# requests" na skompilowanym .exe (co nie dziala dla zamrozonej binarki
# PyInstallera -- nie ma tam srodowiska pip). Lepiej zlapac to TERAZ, przy
# budowaniu, niz pozwolic uzytkownikowi koncowemu na to trafic.
EXTRA_PATHEX = []
for _pkg in CRITICAL_PKGS:
    try:
        _mod = __import__(_pkg)
        if _pkg == "veritas_lite" and getattr(_mod, "__file__", None):
            _vl_parent = os.path.dirname(os.path.dirname(os.path.abspath(_mod.__file__)))
            if os.path.isdir(_vl_parent) and _vl_parent not in EXTRA_PATHEX:
                EXTRA_PATHEX.append(_vl_parent)
    except ImportError as e:
        raise SystemExit(
            f"[timechain.spec] BLAD KRYTYCZNY: pakiet '{_pkg}' nie jest zainstalowany "
            f"w interpreterze uzywanym do budowania ({e}). Zainstaluj go w aktywnym "
            f"venv PRZED uruchomieniem pyinstaller: pip install {_pkg}"
        )

# z3-solver jest opcjonalny. Brak paczki albo DLL nie moze przerwac buildu
# ani Notary Desk. Hidden import zbieramy tylko gdy `import z3` sie uda.
# Nigdy nie dodawac z3 do CRITICAL_PKGS.
try:
    __import__("z3")
except Exception as _z3_err:
    print(f"[timechain.spec] z3 opcjonalne, pominieto: {_z3_err}")
else:
    try:
        HIDDEN.extend(collect_submodules("z3"))
    except Exception as _z3_err:
        print(f"[timechain.spec] z3 collect_submodules pominiete (opcjonalne): {_z3_err}")
        HIDDEN.append("z3")

# Opcjonalne pakiety natywne/leniwie ładowane (PQC FIPS 204/205, OpenCV QR/kamera,
# pyserial dla sensorów). Gdy obecne w venv budującym, trafiają do bundla.
for _opt_pkg, _collect_all_subs in (
    ("pqcrypto", True),
    ("serial", True),
    ("cv2", False),
):
    try:
        __import__(_opt_pkg)
    except Exception as _opt_err:
        print(f"[timechain.spec] {_opt_pkg} opcjonalne, pominieto: {_opt_err}")
    else:
        HIDDEN.append(_opt_pkg)
        if _collect_all_subs:
            try:
                HIDDEN.extend(collect_submodules(_opt_pkg))
            except Exception as _opt_err:
                print(f"[timechain.spec] {_opt_pkg} collect_submodules pominiete: {_opt_err}")

seen, hiddenimports = set(), []
for h in HIDDEN:
    if h and h not in seen:
        seen.add(h)
        hiddenimports.append(h)

datas = []
for rel in ("celtic_knot.png", "celtic_knot.ico", "requirements.txt", "requirements-core.txt", "LICENSE", "NOTICE"):
    if os.path.isfile(rel):
        datas.append((rel, "."))

if collect_data_files is not None:
    for pkg in ("certifi", "requests", "urllib3", "charset_normalizer", "idna", "qrcode", "veritas_lite"):
        try:
            datas.extend(collect_data_files(pkg))
        except Exception as e:
            print(f"[timechain.spec] OSTRZEZENIE: collect_data_files('{pkg}') nie powiodlo sie: {e}")
        if copy_metadata is not None:
            meta_name = "veritas-lite" if pkg == "veritas_lite" else pkg
            try:
                datas.extend(copy_metadata(meta_name))
            except Exception as e:
                print(f"[timechain.spec] OSTRZEZENIE: copy_metadata('{meta_name}') nie powiodlo sie: {e}")

locales_dir = os.path.join(ROOT, "locales")
if os.path.isdir(locales_dir):
    datas.append((locales_dir, "locales"))

veritas_map_dir = os.path.join(ROOT, "doc", "veritas_map")
if os.path.isdir(veritas_map_dir):
    for fn in sorted(os.listdir(veritas_map_dir)):
        full = os.path.join(veritas_map_dir, fn)
        if os.path.isfile(full):
            datas.append((full, os.path.join("doc", "veritas_map")))

binaries = []
try:
    import embit.util.ctypes_secp256k1 as _embit_csecp
    _secp_lib = _embit_csecp._find_library()
    if _secp_lib and os.path.isfile(_secp_lib):
        binaries.append((_secp_lib, os.path.join("embit", "util", "prebuilt")))
except Exception as _secp_err:
    print(f"[timechain.spec] OSTRZEZENIE: nie znaleziono natywnego libsecp256k1 z embit: {_secp_err}")

_veritas_core_dirs = (
    ".",
    os.path.join("crates", "veritas_core", "target", "release"),
    os.path.join("target", "release"),
)
_selected_core = None
for _exts in ((".pyd", ".so"), (".dll", ".dylib")):
    for pyd_dir in _veritas_core_dirs:
        if not os.path.isdir(pyd_dir):
            continue
        for f in sorted(os.listdir(pyd_dir)):
            if f.startswith("veritas_core") and f.endswith(_exts):
                _selected_core = os.path.join(pyd_dir, f)
                break
        if _selected_core:
            break
    if _selected_core:
        break
if _selected_core:
    binaries.append((_selected_core, "."))

hook = os.path.join(ROOT, "packaging", "pyi_rth_veritas.py")
runtime_hooks = [hook] if os.path.isfile(hook) else []

icon_file = next((c for c in ("celtic_knot.ico", "celtic_knot.png") if os.path.isfile(c)), None)

EXCLUDES = [
    "tkinter", "tkinterdnd2", "matplotlib", "scipy", "pandas", "IPython",
    "OpenGL.Tk", "OpenGL.GLUT", "OpenGL.EGL",
    "OpenGL.GLES1", "OpenGL.GLES2", "OpenGL.GLES3",
    "OpenGL.raw.GLES1", "OpenGL.raw.GLES2", "OpenGL.raw.GLES3",
    "PyQt5.QtWebEngine", "PyQt5.QtWebEngineWidgets", "PyQt5.QtWebEngineCore",
    "PyQt5.QtBluetooth", "PyQt5.QtNfc", "PyQt5.QtPositioning",
    "PyQt5.QtMultimedia", "PyQt5.QtMultimediaWidgets",
    "PyQt5.QtQml", "PyQt5.QtQuick", "PyQt5.QtQuickWidgets",
    "PyQt5.QtSql", "PyQt5.QtTest", "PyQt5.QtXml", "PyQt5.QtDesigner",
    "PyQt5.QtHelp", "PyQt5.Qsci",
]


def _make_analysis(scripts, **kwargs):
    sig = inspect.signature(Analysis.__init__)
    # Remove deprecated params not accepted by this PyInstaller version
    filtered = {k: v for k, v in kwargs.items() if k in sig.parameters}
    if 'scripts' in sig.parameters:
        filtered['scripts'] = scripts
        return Analysis(**filtered)
    if any(p.kind == p.VAR_KEYWORD for p in sig.parameters.values()):
        return Analysis(scripts, **kwargs)
    return Analysis(scripts, **filtered)


a = _make_analysis(
    ["run.py"],
    pathex=[ROOT, SRC] + EXTRA_PATHEX,
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=runtime_hooks,
    excludes=EXCLUDES,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="VeritasTimechain",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=icon_file,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.zipfiles,
    a.datas,
    strip=False,
    upx=False,
    upx_exclude=["*.dll"],
    name="VeritasTimechain",
)
