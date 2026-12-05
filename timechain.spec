# -*- mode: python ; coding: utf-8 -*-
"""
PyInstaller 6.22 / Windows 11.
NIE wołamy collect_submodules('OpenGL') — to ładuje Tk/Togl/GLES3 i wisi.
NIE wołamy collect_all('PyQt5') — hook-PyQt5.py już zbiera pluginy.
UPX OFF — psuje Qt5Core.dll / qwindows.dll.
"""
import inspect
import os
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
    "veritas_lite", "veritas_lite._json_strict", "veritas_lite.extensions", "veritas_lite.extensions.dual_rail",
    "_veritas_lite_bridge",
    "notary_widget", "notary_widget.controller", "notary_widget.epistemic_card",
    "notary_widget.workers", "notary_widget.widget",
    "veritas_core",
    "airgap_qr", "audio_reactive", "audit_trail", "bip39_engine",
    "block_fx_engine", "capture_engine", "derivation_paths",
    "dual_chain_wallet", "dual_chain_wallet_dialog",
    "electrum_client", "entropy_engine", "glass_terminal",
    "gossip_protocol", "gpu_engine",
    "hwi_engine", "i18n_engine", "identity_engine", "mesh_runtime", "mesh_transport",
    "multisig_engine", "nip05_engine", "node_engine", "nostr_gossip",
    "peer_discovery", "qt_compat", "qt_customizer", "qt_dialogs",
    "shader_cache", "shader_presets", "shader_visualizer", "screensaver",
    "sign_and_broadcast", "signature_utils", "sound_engine", "streaming_seal_engine",
    "timechain_app_qt", "timechain_config", "timestamp_engine",
    "tor_engine", "ui_theme", "veritas_engine", "veritas_stream_engine",
    "wire_format",
    "pyblock_quote", "wallet_utxo", "bip47_taproot_payment", "dependency_probe",
    "gel_prism", "watermark_ticker", "shader_step_budget",
    "veritas_ai_bundle", "veritas_ai_receipt", "veritas_ai_verify",
    "veritas_check", "veritas_iteration_loop", "veritas_manifest", "duress_lock",
]

# Tylko małe paczki — NIE OpenGL, NIE soundcard, NIE PyQt5
# Pakiety, których cichy brak w bundlu jest krytyczny dla działania aplikacji
# (patrz check_deps.py) — jeśli collect_submodules() zawiedzie dla któregoś
# z nich, build MUSI się zatrzymać z jawnym błędem, a nie po cichu wydać
# .exe bez tej biblioteki. To dokładnie ten rodzaj "fałszywego działa"
# zamiast jawnego "nie działa", którego ta aplikacja z zasady unika.
CRITICAL_PKGS = {"veritas_lite", "requests", "urllib3", "certifi", "idna", "charset_normalizer"}
_collect_failures = []
for pkg in ("veritas_lite", "veritas_lite.extensions", "embit", "cryptography", "qrcode", "requests", "urllib3", "certifi", "idna", "charset_normalizer"):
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
    pathex=[ROOT] + EXTRA_PATHEX,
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
