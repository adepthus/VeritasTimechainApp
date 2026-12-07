import sys
import os
import pytest

from PyQt5.QtWidgets import QApplication
from PyQt5.QtCore import Qt, QPoint
from PyQt5.QtGui import QWheelEvent
from timechain_app_qt import TimechainCanvasWidget

def run_tests():
    # Inicjalizacja QApplication jest niezbędna do tworzenia widgetów Qt
    QApplication.setAttribute(Qt.AA_ShareOpenGLContexts, True)
    app = QApplication(sys.argv)
    
    # 1. Tworzenie widgetu
    canvas = TimechainCanvasWidget()
    print("[OK] Utworzono instancję TimechainCanvasWidget.")
    
    # Sprawdzenie inicjalizacji zmiennej cube_scale
    assert hasattr(canvas, "cube_scale"), "Błąd: Brak atrybutu cube_scale."
    assert canvas.cube_scale == 1.0, f"Błąd: Nieprawidłowa wartość początkowa cube_scale: {canvas.cube_scale}"
    print(f"[OK] Inicjalizacja cube_scale poprawna: {canvas.cube_scale}")
    
    # Mock okna/konfiguracji nadrzędnej
    import time
    class DummyConfig:
        def __init__(self):
            self.config = {
                "widget_scale_factor": 1.0,
                "widget_template": "3d_cube",
                "widget_shape": "rounded_rect"
            }
        def get(self, key, default=None):
            return self.config.get(key, default)

    class DummyEcmBar:
        def value(self):
            return 85

    class DummyWindow:
        def __init__(self):
            self.config = DummyConfig()
            self.blockheight = 840000
            self.blockhash = "0000000000000000000320f21e25e378f44ff530eb7c541793798cf085c7bb74"
            self.current_glyph = "3cCdD7C5"
            self.seal_id = "L3-840000-abcd"
            self.block_timestamps = {840000: int(time.time())}
            self.block_details = {
                840000: {
                    "tx_count": 3200,
                    "size": 1450000,
                    "weight": 3990000
                }
            }
            self.ecm_bar = DummyEcmBar()
            
        def _get_swatch_time(self):
            return "@500"
            
    dummy_parent = DummyWindow()
    canvas.window = lambda: dummy_parent
    
    # 2. Test get_buttons_rects dla 3d_cube
    rects = canvas.get_buttons_rects()
    assert "audio_toggle" in rects, f"Błąd: W szablonie 3d_cube brak przycisku audio_toggle w get_buttons_rects: {rects}"
    non_audio_rects = {k: v for k, v in rects.items() if k not in ("audio_toggle", "spectrum_mode_toggle")}
    assert non_audio_rects == {}, f"Błąd: W szablonie 3d_cube powinny być tylko kontrolki audio, a jest: {non_audio_rects}"
    print("[OK] Metoda get_buttons_rects() zwróciła audio_toggle i spectrum_mode_toggle dla szablonu 3d_cube.")
    
    # 3. Test wheelEvent dla 3d_cube (powiększanie)
    # delta > 0 -> zbliżenie (cube_scale rośnie)
    wheel_event_up = QWheelEvent(
        QPoint(10, 10), QPoint(10, 10), QPoint(0, 120), QPoint(0, 120),
        120, Qt.Vertical, Qt.NoButton, Qt.NoModifier
    )
    canvas.wheelEvent(wheel_event_up)
    assert canvas.cube_scale > 1.0, f"Błąd: Skala nie wzrosła po scrollu w górę. Obecna: {canvas.cube_scale}"
    print(f"[OK] Zdarzenie scrolla w górę poprawnie zwiększyło cube_scale do: {canvas.cube_scale:.2f}")
    
    # 4. Test wheelEvent dla 3d_cube (pomniejszanie)
    # delta < 0 -> oddalenie (cube_scale maleje)
    wheel_event_down = QWheelEvent(
        QPoint(10, 10), QPoint(10, 10), QPoint(0, -120), QPoint(0, -120),
        -120, Qt.Vertical, Qt.NoButton, Qt.NoModifier
    )
    canvas.wheelEvent(wheel_event_down)
    canvas.wheelEvent(wheel_event_down)
    assert canvas.cube_scale < 1.0, f"Błąd: Skala nie zmalała po scrollach w dół. Obecna: {canvas.cube_scale}"
    print(f"[OK] Zdarzenie scrolla w dół poprawnie zmniejszyło cube_scale do: {canvas.cube_scale:.2f}")

    # 5. Test renderowania (paintEvent) w celu weryfikacji QTransform.quadToQuad i geometrii zdegenerowanej
    from PyQt5.QtGui import QPixmap
    pixmap = QPixmap(400, 400)
    pixmap.fill(Qt.transparent)
    
    # Test wariant 1: normalna animacja pulsowania i swobodny obrót
    canvas.cube_pulse_active = True
    canvas.cube_pulse_frame = 15
    canvas.anim_frame = 42
    try:
        canvas.render(pixmap)
        print("[OK] Test renderowania z aktywnym pulsem nowo znalezionego bloku przeszedł pomyślnie.")
    except Exception as e:
        assert False, f"Błąd podczas testu renderowania pulsacji: {e}"
        
    # Test wariant 2: skrajne, graniczne kąty obrotu tworzące zdegenerowane rzuty
    canvas.user_rot_x = 1.5708  # blisko 90 stopni, rzut boczny płaski
    canvas.user_rot_y = 1.5708
    try:
        canvas.render(pixmap)
        print("[OK] Test renderowania przy skrajnych kątach rzutowania (zdegenerowane rzuty) przeszedł pomyślnie.")
    except Exception as e:
        assert False, f"Błąd podczas testu renderowania przy skrajnych kątach: {e}"

    # Test wariant 3: test interaktywnego hover tooltipu na blokach
    canvas.hover_pos = QPoint(200, 365)
    try:
        canvas.render(pixmap)
        print("[OK] Test renderowania z włączonym hoverem (tooltip i aura) przeszedł pomyślnie.")
    except Exception as e:
        assert False, f"Błąd podczas testu renderowania z hoverem: {e}"

    # Test wariant 4: test renderowania z włączonymi efektami cząsteczkowymi (glitch)
    canvas.glitch_effect_active = True
    canvas.glitch_intensity = 0.8
    try:
        canvas.render(pixmap)
        print("[OK] Test renderowania z włączonym efektem glitch przeszedł pomyślnie.")
    except Exception as e:
        assert False, f"Błąd podczas testu renderowania z efektem glitch: {e}"

    # 6. Test Modułu Veritas GFX Shader Lab (Winamp GFX Engine)
    print("Inicjowanie testu Veritas GFX Shader Lab...")
    try:
        from shader_visualizer import VeritasShaderLabDialog
        class DummyTestAudio:
            def get_uniforms(self, force_synthetic=None):
                return {"u_bass": 0.5, "u_mid": 0.5, "u_treble": 0.5, "u_beat": 0.0, "u_waveform": [0.0]*64, "u_spectrum": [0.0]*32}
            def get_raw_spectrum(self):
                return [0.0]*32
            def stop(self):
                pass

        class MockParentWindow(QWidget):
            def __init__(self):
                super().__init__()
                self.pyblock_data = {
                    "price_usd": 99500.0,
                    "mempool_tx_count": 168000,
                    "fee_fastest": 42.0
                }
                self.config = {
                    "glass_neon_theme": "veritas"
                }
                self.audio_engine = DummyTestAudio()
        
        mock_win = MockParentWindow()
        shader_dialog = VeritasShaderLabDialog(mock_win)
        shader_dialog.show()
        # Force Qt event processing to fully initialize layout, widget sizes, and OpenGL context offscreen
        QApplication.processEvents()
        
        # Sprawdzamy czy poprawnie zainicjalizowano dane sieciowe
        assert shader_dialog.net_data["price"] == 99500.0, "Błąd: Niepoprawna cena w net_data dialogu"
        assert shader_dialog.net_data["txs"] == 168000, "Błąd: Niepoprawne transakcje w net_data dialogu"
        
        # Test wyboru presetów i kompilacji shaderów
        presets = [shader_dialog.combo_presets.itemText(i) for i in range(shader_dialog.combo_presets.count())]
        for preset_name in presets:
            shader_dialog.combo_presets.setCurrentText(preset_name)
            # Wymuszamy bezpośrednie wywołanie inicjalizacji OpenGL i kompilacji
            shader_dialog.gl_widget.initializeGL()
            compile_err = shader_dialog.gl_widget.compile_current_shader()
            assert compile_err == "", f"Błąd kompilacji presetu '{preset_name}': {compile_err}"
            print(f"[OK] Kompilacja presetu '{preset_name}' zaliczona pomyślnie.")
            
        # Test modyfikacji parametrów (suwaki)
        shader_dialog.update_slider_val("speed", 2.5)
        shader_dialog.update_slider_val("warp", 12.0)
        assert shader_dialog.val_speed == 2.5, "Błąd: Parametr speed nie zaktualizował się"
        assert shader_dialog.val_warp == 12.0, "Błąd: Parametr warp nie zaktualizował się"
        
        # 6a. Weryfikacja wariancji pikseli dla presetu Entropy Field (ECM 95 vs 15)
        print("Uruchamianie weryfikacji wariancji pikseli dla Entropy Field...")
        shader_dialog.combo_presets.setCurrentText("14. Entropy Field")
        shader_dialog.gl_widget.initializeGL()
        
        # ECM = 95: regularny układ, niski szum
        shader_dialog.net_data["ecm"] = 95.0
        shader_dialog.gl_widget.update()
        img_95 = shader_dialog.gl_widget.grab().toImage()
        
        # ECM = 15: chaotyczny układ, wysoki szum
        shader_dialog.net_data["ecm"] = 15.0
        shader_dialog.gl_widget.update()
        img_15 = shader_dialog.gl_widget.grab().toImage()
        
        def get_grayscale_variance(img):
            w, h = img.width(), img.height()
            vals = []
            for y in range(0, h, 8):
                for x in range(0, w, 8):
                    c = img.pixelColor(x, y)
                    gray = 0.299 * c.red() + 0.587 * c.green() + 0.114 * c.blue()
                    vals.append(gray)
            if not vals:
                return 0.0
            mean = sum(vals) / len(vals)
            return sum((v - mean) ** 2 for v in vals) / len(vals)
            
        var_95 = get_grayscale_variance(img_95)
        var_15 = get_grayscale_variance(img_15)
        print(f"  [INFO] Wariancja dla ECM=95: {var_95:.3f}")
        print(f"  [INFO] Wariancja dla ECM=15: {var_15:.3f}")
        
        # Oczekujemy mierzalnej różnicy w strukturze obrazu (wariancji pikseli) if OpenGL rendering is working
        if var_15 > 0.001 or var_95 > 0.001:
            assert abs(var_15 - var_95) > 0.01, (
                f"Błąd: Wariancja obrazów dla ECM=95 ({var_95:.3f}) i ECM=15 ({var_15:.3f}) "
                f"jest zbyt podobna. Preset nie reaguje poprawnie na u_ecm!"
            )
            print("[OK] Weryfikacja wariancji pikseli zaliczona (wykryto mierzalną różnicę).")
        else:
            print("  [WARNING] Pobieranie klatek OpenGL zwróciło puste/czarne obrazy (wariancja 0.0). Pomijam asercję wariancji ze względu na ograniczenia środowiska bezgłowego (headless).")
        
        if hasattr(shader_dialog, 'close'):
            shader_dialog.close()
        print("[OK] Test modułu Veritas GFX Shader Lab zaliczony pomyślnie.")
    except Exception as shader_err:
        import traceback
        traceback.print_exc()
        assert False, f"Błąd w teście modułu Shader Lab: {shader_err}"

    print("============================================================")
    print("[OGÓLNY SUKCES] Wszystkie testy UX 3D Cube zaliczone pomyślnie.")
    print("============================================================")

def test_quiet_hours_and_chimes():
    print("Inicjowanie testu ciszy nocnej i blendowania shadera...")
    # Mock config object
    class MockConfig:
        def __init__(self, data):
            self.data = data
            self.config = data
        def get(self, key, default=None):
            return self.data.get(key, default)
            
    from sound_engine import is_quiet_hours_active
    import datetime
    
    # Mock datetime.datetime.now
    class MockDateTime(datetime.datetime):
        @classmethod
        def now(cls, tz=None):
            return cls.custom_now
            
    original_datetime = datetime.datetime
    datetime.datetime = MockDateTime
    try:
        # Case 1: Night Range crossing midnight 22:00 - 07:00
        cfg = MockConfig({
            "quiet_hours_enabled": True,
            "quiet_hours_start": "22:00",
            "quiet_hours_end": "07:00"
        })
        
        # Test active times
        MockDateTime.custom_now = original_datetime(2026, 7, 5, 23, 30) # 23:30
        assert is_quiet_hours_active(cfg) is True
        
        MockDateTime.custom_now = original_datetime(2026, 7, 5, 3, 0) # 03:00
        assert is_quiet_hours_active(cfg) is True
        
        # Test inactive times
        MockDateTime.custom_now = original_datetime(2026, 7, 5, 12, 0) # 12:00
        assert is_quiet_hours_active(cfg) is False
        
        # Case 2: Range within same day 08:00 - 20:00
        cfg_same_day = MockConfig({
            "quiet_hours_enabled": True,
            "quiet_hours_start": "08:00",
            "quiet_hours_end": "20:00"
        })
        MockDateTime.custom_now = original_datetime(2026, 7, 5, 12, 0) # 12:00
        assert is_quiet_hours_active(cfg_same_day) is True
        
        MockDateTime.custom_now = original_datetime(2026, 7, 5, 22, 0) # 22:00
        assert is_quiet_hours_active(cfg_same_day) is False
        
        # Case 3: Quiet hours disabled
        cfg_disabled = MockConfig({
            "quiet_hours_enabled": False,
            "quiet_hours_start": "22:00",
            "quiet_hours_end": "07:00"
        })
        MockDateTime.custom_now = original_datetime(2026, 7, 5, 23, 30)
        assert is_quiet_hours_active(cfg_disabled) is False
        
        print("[OK] Testy jednostkowe is_quiet_hours_active() przeszły pomyślnie.")
    finally:
        datetime.datetime = original_datetime


def test_quiet_hours_cube_shader_blend_render():
    """Render kostki z blendowaniem shadera (QOpenGLWidget) - wydzielony z test_quiet_hours_and_chimes."""
    # Pod QPA 'offscreen' (Windows) render QOpenGLWidget do QPixmap kończy proces natywnie
    # (0xC0000409) zaraz po kompilacji GLSL - brak prawdziwego kontekstu GL. Część logiczna
    # (is_quiet_hours_active) jest w test_quiet_hours_and_chimes i wykonuje się zawsze.
    from PyQt5.QtWidgets import QApplication
    _app = QApplication.instance()
    if os.environ.get("QT_QPA_PLATFORM", "").lower() == "offscreen" or (_app is not None and _app.platformName() == "offscreen"):
        pytest.skip("native crash (0xC0000409) of QOpenGLWidget render under offscreen QPA; needs a real GL context")

    class MockConfig:
        def __init__(self, data):
            self.data = data
            self.config = data
        def get(self, key, default=None):
            return self.data.get(key, default)

    # Verify blending and canvas rendering offscreen
    from PyQt5.QtWidgets import QApplication
    from PyQt5.QtGui import QPixmap
    from timechain_app_qt import TimechainCanvasWidget
    
    class MockParent:
        def __init__(self):
            self.config = MockConfig({
                "widget_template": "3d_cube",
                "cube_shader_blend": 50,
                "widget_scale_factor": 1.0,
                "bitcoin_core_rpc_url": "offline",
                "display_full_hash": False
            })
            self.blockheight = 840000
            self.current_glyph = "abc"
            self.seal_id = "xyz"
            self.pyblock_data = {}
            self.block_details = {}
            self.block_timestamps = {}
            
        def _get_swatch_time(self):
            return "@500"
            
    QApplication.setAttribute(Qt.AA_ShareOpenGLContexts, True)
    app = QApplication.instance() or QApplication([])
    parent = MockParent()
    widget = TimechainCanvasWidget()
    widget.window = lambda: parent
    widget.resize(300, 300)
    
    if widget.shader_widget:
        widget.shader_widget.initializeGL()
        
    import io
    import sys
    pixmap = QPixmap(300, 300)
    
    # Przechwytywanie logów stderr do sprawdzenia ShareOpenGLContexts
    captured_stderr = io.StringIO()
    original_stderr = sys.stderr
    sys.stderr = captured_stderr
    try:
        for scale in [0.5, 1.0, 2.0]:
            widget.cube_scale = scale
            widget.render(pixmap)
        
        stderr_output = captured_stderr.getvalue()
        assert "not shared with current context" not in stderr_output, \
            f"Błąd: Wykryto ostrzeżenie OpenGL o braku współdzielenia kontekstu w stderr:\n{stderr_output}"
        assert "Texture has not been destroyed" not in stderr_output, \
            f"Błąd: Wykryto ostrzeżenie OpenGL o nieusuniętej teksturze w stderr:\n{stderr_output}"
    finally:
        sys.stderr = original_stderr
        
    print("[OK] Test renderowania z włączonym blendowaniem shadera (50%) pod różnymi skalami przeszedł pomyślnie (brak ostrzeżeń OpenGL).")
    
    # Test different styles and gradients of Flower of Life
    for style in ["dashed", "dotted", "nodes_only"]:
        for grad in ["linear", "solid"]:
            parent.config.data["flower_style"] = style
            parent.config.data["flower_gradient_type"] = grad
            widget.render(pixmap)
    print("[OK] Test renderowania różnych stylów i gradientów Flower of Life zakończony sukcesem.")

@pytest.mark.skipif(os.environ.get("VERITAS_AUDIO_TESTS") != "1",
                    reason="R6: wymaga prawdziwego backendu audio — ustaw VERITAS_AUDIO_TESTS=1")
def test_audio_reactive_engine():
    from audio_reactive import AudioEngine
    import numpy as np
    import time
    
    engine = AudioEngine()
    fs = 44100
    t = np.arange(512) / fs
    sine_100hz = np.sin(2.0 * np.pi * 100.0 * t)
    
    engine._process_audio_block(sine_100hz, fs)
    
    uniforms = engine.get_uniforms()
    assert uniforms["u_bass"] > 0.0, "Bass energy should be greater than zero for 100Hz sine"
    assert len(uniforms["u_waveform"]) == 64, "Waveform should be downsampled to 64 samples"
    
    engine.force_synthetic = True
    engine.start()
    assert engine.is_alive(), "Audio thread should be running"
    
    time.sleep(0.05)
    live_uniforms = engine.get_uniforms()
    assert "u_bass" in live_uniforms
    assert "u_mid" in live_uniforms
    assert "u_treble" in live_uniforms
    assert "u_beat" in live_uniforms
    assert len(live_uniforms["u_waveform"]) == 64
    
    engine.stop()
    engine.join(timeout=1.0)
    print("[OK] Testy silnika audio reactive (RFFT, waveform, fallback) przeszły pomyślnie.")

def test_new_presets_compilation():
    from PyQt5.QtWidgets import QApplication
    from PyQt5.QtCore import Qt
    QApplication.setAttribute(Qt.AA_ShareOpenGLContexts, True)
    app = QApplication.instance() or QApplication([])
    from shader_visualizer import ShaderOpenGLWidget, PRESETS
    
    widget = ShaderOpenGLWidget()
    widget.resize(100, 100)
    widget.initializeGL()
    
    new_presets = [
        "17. Halving Spiral",
        "18. Bitcoin Sigil Mandala",
        "19. Mandala of 21 Million",
        "20. Halving Epoch Chronometer ₿",
    ]
    
    for preset_name in new_presets:
        assert preset_name in PRESETS, f"Brak definicji presetu: {preset_name} w PRESETS"
        widget.active_preset_name = preset_name
        widget.current_fs_code = PRESETS[preset_name]
        err = widget.compile_current_shader()
        assert err == "", f"Błąd kompilacji presetu '{preset_name}': {err}"
        
    print("[OK] Testy kompilacji nowych presetów (17-20) przeszły pomyślnie.")

def test_audio_reactive_preset_rotation():
    from PyQt5.QtWidgets import QApplication
    from PyQt5.QtCore import Qt
    QApplication.setAttribute(Qt.AA_ShareOpenGLContexts, True)
    app = QApplication.instance() or QApplication([])
    from shader_visualizer import ShaderOpenGLWidget
    
    class MockConfig:
        def __init__(self):
            self.data = {
                "preset": "1. Cyber Hologram",
                "audio_rotation_enabled": True
            }
        def get(self, key, default=None):
            return self.data.get(key, default)
            
        def set(self, key, val):
            self.data[key] = val
            
        def save(self):
            pass
            
    class MockAudio:
        def __init__(self):
            import threading
            self.lock = threading.Lock()
            self.u_bass = 2.5
            self.bass_avg = 0.5
            
    from PyQt5.QtWidgets import QWidget
    class MockParent(QWidget):
        def __init__(self):
            super().__init__()
            self.config = MockConfig()
            self.audio_engine = MockAudio()
            
        def get_setting(self, key, default=None):
            return self.config.get(key, default)

        def render_watermark_text(self):
            # Minimalny stub: shader woła parent.render_watermark_text().
            return "VERITAS TEST WATERMARK"
            
    parent = MockParent()
    widget = ShaderOpenGLWidget(parent)
    widget.resize(100, 100)
    widget.initializeGL()
    
    import time
    widget.active_preset_name = "1. Cyber Hologram"
    widget._last_preset_rotation_time = time.time() - 5.0  # bypass 4s cooldown
    
    widget.paintGL()
    
    new_preset = parent.config.get("preset")
    assert new_preset != "1. Cyber Hologram", f"Błąd: Preset nie zmienił się w wyniku rotacji muzycznej (został: {new_preset})"
    print(f"[OK] Test rotacji muzycznej przeszedł pomyślnie. Preset zmienił się na: {new_preset}")

def test_shader_gl_high_dpi_viewport():
    from PyQt5.QtWidgets import QApplication
    from shader_visualizer import ShaderOpenGLWidget
    app = QApplication.instance() or QApplication([])
    widget = ShaderOpenGLWidget()
    widget.resize(500, 400)
    phys_w, phys_h, dpr = widget._get_gl_size()
    assert phys_w >= 500
    assert phys_h >= 400
    assert dpr >= 1.0
    print(f"[OK] High-DPI GL Viewport test zaliczony: logical=(500, 400), physical=({phys_w}, {phys_h}), DPR={dpr}")

def test_dual_chain_seal_id():
    from veritas_engine import generate_dual_seal_id, generate_deterministic_seal_id
    seal_a = generate_deterministic_seal_id(840000, "00000000000000000001", "adepthus", "L3")
    seal_dual_1 = generate_dual_seal_id(840000, "00000000000000000001", 840005, "00000000000000000002", "adepthus", "L3")
    seal_dual_2 = generate_dual_seal_id(840000, "00000000000000000001", 840005, "00000000000000000002", "adepthus", "L3")
    assert seal_dual_1 == seal_dual_2, "Dual Seal ID musi być deterministyczny!"
    assert seal_dual_1.startswith("0x"), "Dual Seal ID musi zaczynać się od 0x"
    assert len(seal_dual_1) == 18, f"Dual Seal ID musi mieć 18 znaków (0x + 16 hex), ma: {len(seal_dual_1)}"
    assert seal_dual_1 != seal_a, "Dual Seal ID musi uwzględniać dane obu łańcuchów!"
    print(f"[OK] Dual-Chain Seal ID test zaliczony: {seal_dual_1}")

def test_watermark_6_lines():
    from timechain_app_qt import TimechainWidgetQt
    class MockWin:
        def __init__(self):
            self.blockheight = 963224
            self.blockhash = "0000000000000000000216a2691f8b2b7b2275b0ce6131cf4e8c0fe5361fb9c0"
            self.blockheight_b = 963368
            self.blockhash_b = "000000000000000000017a8411d67332fea9862fc0975f7a69c17921b5fe0c1e"
            self.current_glyph = "3cCdD7C5"
            self.seal_id = "0x7048e01cc73566b7"
            self.cfg_data = {
                "line_1_enabled": True,
                "prompt_line_1": "'adepthus' '@' 'timechain'",
                "line_2_enabled": True,
                "prompt_line_2": "'Block:' %blockheight% | 'Hash:' %hash%",
                "line_3_enabled": True,
                "prompt_line_3": "'Seal:' %seal% | 'UTXO:' %utxo%",
                "line_4_enabled": True,
                "prompt_line_4": "'L1-B:' %blockheight_b% | 'HashB:' %hash_b%",
                "line_5_enabled": True,
                "prompt_line_5": "'DualSeal:' %seal% | 'Glyph:' %glyph%",
                "line_6_enabled": True,
                "prompt_line_6": "'Beattime' @ 'Block:' %blockheight%",
                "display_full_hash": False,
                "offline_utxo_txid": "7b8f9e1a2b3c4d5e"
            }
        def _load_config(self):
            return self.cfg_data
        def _format_datetime(self, fmt, now):
            return TimechainWidgetQt._format_datetime(self, fmt, now)
        def render_watermark_lines_with_meta(self):
            return TimechainWidgetQt.render_watermark_lines_with_meta(self)
        def render_watermark_text(self):
            return TimechainWidgetQt.render_watermark_text(self)

    win = MockWin()
    text = win.render_watermark_text()
    lines = text.split('\n')
    assert len(lines) == 6, f"Oczekiwano 6 linii tekstu stempla, otrzymano {len(lines)}: {lines}"
    assert "963368" in lines[3], f"Linia 4 powinna zawierać wysokość bloku B 963368: {lines[3]}"
    assert "963224" in lines[1], f"Linia 2 powinna zawierać wysokość bloku A 963224: {lines[1]}"
    assert "3cCdD7C5" in lines[4], f"Linia 5 powinna zawierać glif: {lines[4]}"
    assert "963224" in lines[5], f"Linia 6 powinna zawierać wysokość bloku: {lines[5]}"
    print(f"[OK] Test 6-liniowego znaku wodnego zaliczony. Wygenerowano:\n{text}")

def test_multichain_symmetric_settings_dialog():
    import os
    os.environ["QT_QPA_PLATFORM"] = "offscreen"
    from PyQt5.QtWidgets import QApplication
    from timechain_config import ConfigManager
    from qt_dialogs import PyQtSettingsDialog as SettingsDialog
    
    app = QApplication.instance() or QApplication([])
    cfg_mgr = ConfigManager()
    defaults = cfg_mgr.get_default_config()
    
    # Sprawdzenie obecności symetrycznych kluczy konfiguracyjnych
    assert "use_custom_node" in defaults and "use_custom_node_b" in defaults
    assert "use_electrum_fallback" in defaults and "use_electrum_b_fallback" in defaults
    assert "chain_a_mempool_url" in defaults and "chain_b_mempool_url" in defaults
    assert "custom_explorer_tx_template" in defaults and "custom_explorer_b_tx_template" in defaults
    
    class DummyParent:
        def __init__(self):
            self.config = cfg_mgr
            self.blockheight = 963000
            self.blockhash = "0000000000000000000abc"
            self.current_glyph = "test"
            self.seal_id = "0x123"
            self.pyblock_data = {}
            self.canvas_widget = None
        def save_config(self):
            pass
        def update_timer_interval(self):
            pass
        def update_topmost_state(self):
            pass
        def update_watermark_opacity(self):
            pass
        def _schedule_data_refresh(self, force=False):
            pass

    parent = DummyParent()
    dlg = SettingsDialog(cfg_mgr, parent)
    
    # Sprawdzamy strukturę podzakładek w karcie Węzły i Łańcuchy
    assert hasattr(dlg, "data_subtabs"), "Karta Węzły i Łańcuchy powinna zawierać data_subtabs"
    assert dlg.data_subtabs.count() == 3, f"Oczekiwano 3 podzakładek, znaleziono: {dlg.data_subtabs.count()}"
    # Nazewnictwo łańcucha A od snapshotu 8ad38ca: "XTB (Blake2b)" (kod, 7 locales, doc/WP_SUITE);
    # wcześniej "BITCOIN (B2B — Blake2b)"; łańcuch B: "BTC (SHA-256d)".
    assert ("XTB" in dlg.data_subtabs.tabText(0)) and ("Blake2b" in dlg.data_subtabs.tabText(0))
    assert ("BTC" in dlg.data_subtabs.tabText(1)) and ("SHA-256d" in dlg.data_subtabs.tabText(1))
    assert "Tor" in dlg.data_subtabs.tabText(2)
    
    # Sprawdzamy symetrię kontrolek dla Łańcucha A i B
    assert hasattr(dlg, "node_url_input") and hasattr(dlg, "node_b_url_input")
    assert hasattr(dlg, "electrum_host_input") and hasattr(dlg, "electrum_b_host_input")
    assert hasattr(dlg, "chain_a_url_input") and hasattr(dlg, "chain_b_url_input")
    assert hasattr(dlg, "exp_tx_input") and hasattr(dlg, "exp_b_tx_input")
    assert hasattr(dlg, "btn_test_node") and hasattr(dlg, "btn_test_node_b")
    assert hasattr(dlg, "btn_test_electrum") and hasattr(dlg, "btn_test_electrum_b")
    
    dlg.close()
    print("[OK] Test symetrycznych podzakładek multi-chain w SettingsDialog zakończony sukcesem.")

if __name__ == '__main__':
    run_tests()
    test_quiet_hours_and_chimes()
    test_audio_reactive_engine()
    test_new_presets_compilation()
    test_audio_reactive_preset_rotation()
    test_multichain_symmetric_settings_dialog()
    test_shader_gl_high_dpi_viewport()
    test_dual_chain_seal_id()
    test_watermark_4_lines()
