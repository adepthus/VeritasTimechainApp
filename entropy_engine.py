# -*- coding: utf-8 -*-
"""
Veritas Protocol — Sovereign Entropy Harvester & Pooling Engine (v1.0)
======================================================================
Wieloźródłowy Silnik Akumulacji Entropii Kryptograficznej dla Tożsamości Suwerennej:
  1. Ruchy Myszki (Mouse Dynamics) — współrzędne X, Y, wektory prędkości, delty czasowe ns.
  2. Pisanie na Klawiaturze (Keystroke Dynamics) — kody klawiszy, precyzyjne interwały czasowe.
  3. Szum Systemowy & CSPRNG (OS Noise) — os.urandom, perf_counter_ns, statystyki systemowe.
  4. Rzuty Kośćmi (Dice Rolls) — opcjonalne wprowadzanie wyników rzutów fizyczną kością (1-6).
  5. Conditioning Engine — HKDF-SHA512 z wymogiem 256 bitów zmierzonej entropii.
"""

import os
import sys
import time
import math
import hashlib
import hmac
import logging
import secrets

try:
    from PyQt5.QtWidgets import (
        QWidget, QVBoxLayout, QHBoxLayout, QLabel, QProgressBar,
        QTextEdit, QLineEdit, QPushButton, QGroupBox, QFrame, QMessageBox
    )
    from PyQt5.QtCore import Qt, pyqtSignal, QPoint
    from PyQt5.QtGui import QPainter, QPen, QColor, QBrush, QFont, QMouseEvent, QKeyEvent
    HAS_PYQT5 = True
except ImportError:
    HAS_PYQT5 = False


try:
    import veritas_core as _vc
    _RUST_CORE_AVAILABLE = True
except ImportError:
    try:
        import sys, os
        _rust_target = os.path.join(os.path.dirname(__file__), "crates", "veritas_core", "target", "release")
        if os.path.exists(_rust_target) and _rust_target not in sys.path:
            sys.path.insert(0, _rust_target)
        import veritas_core as _vc
        _RUST_CORE_AVAILABLE = True
    except Exception:
        _vc = None
        _RUST_CORE_AVAILABLE = False


def _hkdf_extract(salt: bytes, ikm: bytes) -> bytes:
    """HKDF-Extract (RFC 5869) z użyciem HMAC-SHA512."""
    if not salt:
        salt = bytes(64)  # HashLen dla SHA-512 to 64 bajty
    return hmac.new(salt, ikm, hashlib.sha512).digest()

def _hkdf_expand(prk: bytes, info: bytes, length: int) -> bytes:
    """HKDF-Expand (RFC 5869) z użyciem HMAC-SHA512."""
    okm = bytearray()
    t = b""
    i = 1
    while len(okm) < length:
        t = hmac.new(prk, t + info + bytes([i]), hashlib.sha512).digest()
        okm.extend(t)
        i += 1
    return bytes(okm[:length])

def hkdf_sha512(ikm: bytes, length: int, salt: bytes = None, info: bytes = b"VeritasEntropyV1") -> bytes:
    """Wyprowadza kryptograficznie czystą entropię przy użyciu HKDF-SHA512 (Rust SIMD / Pure Python fallback)."""
    if _RUST_CORE_AVAILABLE and _vc is not None and hasattr(_vc, "py_hkdf_sha512"):
        try:
            return bytes(_vc.py_hkdf_sha512(bytes(ikm), int(length), bytes(salt) if salt else b"", bytes(info) if info else b"VeritasEntropyV1"))
        except Exception:
            pass
    salt = salt or b""
    prk = _hkdf_extract(salt, ikm)
    return _hkdf_expand(prk, info, length)


HKDF_INFO_PRIMARY = b"VeritasSovereignMnemonicEntropyV1"
HKDF_INFO_RECOVERY = b"VeritasSovereignMnemonicRecoveryV1"
BIP39_ENTROPY_LENGTHS = (16, 20, 24, 32)


def wipe_buffer(buf: bytearray) -> None:
    """Trzy przebiegi po mutowalnym buforze oraz natywne zerowanie w RAM (Rust volatile write)."""
    if not isinstance(buf, bytearray) or not buf:
        return
    if _RUST_CORE_AVAILABLE and _vc is not None and hasattr(_vc, "py_secure_wipe_memory"):
        try:
            _vc.py_secure_wipe_memory(buf)
            if not any(buf):
                return
            # Fail-closed: natywny moduł nie wyzerował bufora (np. nieaktualny build
            # veritas_core.pyd) - kontynuuj czyszczenie w Pythonie poniżej.
        except Exception:
            pass
    n = len(buf)
    rnd = secrets.token_bytes(n)
    for i in range(n):
        buf[i] = rnd[i]
    for i in range(n):
        buf[i] = 0xFF
    for i in range(n):
        buf[i] = 0
    try:
        import ctypes
        ctypes.memset((ctypes.c_char * n).from_buffer(buf), 0, n)
    except Exception:
        pass


def wipe_secret_attr(obj, name: str) -> None:
    """Zrywa referencję. CPython str może przeżyć w interned pool — to limit VM, nie ukrywamy go."""
    val = getattr(obj, name, None)
    if isinstance(val, bytearray):
        wipe_buffer(val)
    elif isinstance(val, (bytes, memoryview)):
        ba = bytearray(val)
        wipe_buffer(ba)
    setattr(obj, name, "" if isinstance(val, str) else b"")


def gc_burn() -> None:
    import gc
    gc.collect()


class VeritasEntropyHarvester:
    """
    Silnik Akumulacji Entropii zbierający bajty surowe z zdefiniowanych źródeł
    oraz szacujący rzeczywistą entropię (w bitach) do osiągnięcia 256 bitów.
    """

    REQUIRED_ENTROPY_BITS = 256.0

    def __init__(self):
        self._raw_pool = bytearray()
        self.mouse_event_count = 0
        self.keystroke_event_count = 0
        self.dice_rolls = []
        self._last_mouse_pos = None
        self._last_mouse_time_ns = None
        self._last_key_time_ns = None

    def reset(self):
        """Resetuje stan zgromadzonej entropii (najpierw overwrite puli)."""
        wipe_buffer(self._raw_pool)
        self._raw_pool = bytearray()
        self.mouse_event_count = 0
        self.keystroke_event_count = 0
        self.dice_rolls.clear()
        self._last_mouse_pos = None
        self._last_mouse_time_ns = None
        self._last_key_time_ns = None

    def wipe(self):
        """Nadpisuje pulę i zrywa liczniki. Wołać po zapisie tożsamości."""
        self.reset()
        gc_burn()

    def add_mouse_movement(self, x: int, y: int):
        """Dodaje zdarzenie ruchu myszy z dokładnym czasem w nanosekundach."""
        now_ns = time.perf_counter_ns()
        self.mouse_event_count += 1
        
        # Tworzymy pakiet surowy z pozycji i czasu
        packet = bytearray()
        packet.extend(x.to_bytes(4, 'big', signed=True))
        packet.extend(y.to_bytes(4, 'big', signed=True))
        packet.extend(now_ns.to_bytes(8, 'big'))

        if self._last_mouse_pos is not None and self._last_mouse_time_ns is not None:
            dx = x - self._last_mouse_pos[0]
            dy = y - self._last_mouse_pos[1]
            dt_ns = now_ns - self._last_mouse_time_ns
            dist_sq = dx * dx + dy * dy
            packet.extend(dx.to_bytes(4, 'big', signed=True))
            packet.extend(dy.to_bytes(4, 'big', signed=True))
            packet.extend(dist_sq.to_bytes(8, 'big'))
            packet.extend(dt_ns.to_bytes(8, 'big'))

        self._last_mouse_pos = (x, y)
        self._last_mouse_time_ns = now_ns
        
        self._raw_pool.extend(packet)

    def add_keystroke(self, key_code: int, key_text: str = ""):
        """Dodaje zdarzenie pisania na klawiaturze z kodem klawisza i interwałem czasowym."""
        now_ns = time.perf_counter_ns()
        self.keystroke_event_count += 1
        
        packet = bytearray()
        packet.extend(key_code.to_bytes(4, 'big', signed=True))
        packet.extend(now_ns.to_bytes(8, 'big'))
        if key_text:
            packet.extend(key_text.encode('utf-8'))

        if self._last_key_time_ns is not None:
            dt_ns = now_ns - self._last_key_time_ns
            packet.extend(dt_ns.to_bytes(8, 'big'))

        self._last_key_time_ns = now_ns
        self._raw_pool.extend(packet)

    def add_dice_roll(self, value: int) -> bool:
        """Dodaje wynik rzutu kością sześcienną (1-6). Zwraca True jeśli poprawna wartość."""
        if value < 1 or value > 6:
            return False
        now_ns = time.perf_counter_ns()
        self.dice_rolls.append(value)
        
        packet = bytearray()
        packet.append(value)
        packet.extend(now_ns.to_bytes(8, 'big'))
        self._raw_pool.extend(packet)
        return True

    def get_estimated_entropy_bits(self) -> float:
        """
        Konserwatywne szacowanie zgromadzonej entropii w bitach.
        - Ruch myszy: ~2.5 bita na zdarzenie ruchu.
        - Pisanie na klawiaturze: ~4.0 bity na naciśnięcie klawisza.
        - Rzut kością (1-6): log2(6) ≈ 2.585 bita na rzut.
        
        Górna granica informacyjna: rozmiar paczki surowych danych po kompresji zlib
        (Shannonowski stopień kompresji) ogranicza naiwny estymator, zapobiegając
        nadmiarowemu szacunkowi min-entropii fizycznej.
        """
        import zlib
        
        entropy_mouse = self.mouse_event_count * 2.5
        entropy_keyboard = self.keystroke_event_count * 4.0
        entropy_dice = len(self.dice_rolls) * math.log2(6)
        naive_total = entropy_mouse + entropy_keyboard + entropy_dice
        
        # Kompresyjna górna granica min-entropii (Shannon)
        # zlib.compress na najwyższym poziomie daje górną granicę informacyjną
        # surowej puli — jeśli dane się kompresują, naiwny estymator zawyża entropię.
        if len(self._raw_pool) > 16:
            # zlib dodaje 6 bajtów stałego narzutu (2B nagłówek RFC 1950 + 4B suma Adler32)
            compressed_bytes = zlib.compress(bytes(self._raw_pool), 9)
            effective_payload_len = max(1, len(compressed_bytes) - 6)
            compression_bound_bits = float(effective_payload_len * 8)
            total = min(naive_total, compression_bound_bits)
        else:
            total = naive_total
        
        return min(self.REQUIRED_ENTROPY_BITS, total)

    def get_progress_percentage(self) -> float:
        """Zwraca procent naładowania entropii (0.0 do 100.0)."""
        bits = self.get_estimated_entropy_bits()
        return min(100.0, (bits / self.REQUIRED_ENTROPY_BITS) * 100.0)

    def is_complete(self) -> bool:
        """Czy zebrano wymagane 256 bitów user-pool. To NIE jest warunek istnienia CSPRNG."""
        return self.get_estimated_entropy_bits() >= self.REQUIRED_ENTROPY_BITS

    def finalize_entropy(self, requested_bytes: int = 32, info: bytes = None) -> bytes:
        """
        Kondycjonuje zebraną surową entropię przy użyciu HKDF-SHA512.
        Miksuje pulę użytkownika ze świeżą entropią CSPRNG (secrets.token_bytes).
        Pula pusta = CSPRNG-only — kryptograficznie poprawne, nie degradacja.
        `info` rozdziela primary vs recovery (ten sam pool, dwa seed'y).
        """
        if requested_bytes not in BIP39_ENTROPY_LENGTHS:
            raise ValueError(
                f"BIP-39 entropy: 16/20/24/32 B, dostano {requested_bytes}"
            )
        os_entropy = secrets.token_bytes(64)
        time_entropy = time.perf_counter_ns().to_bytes(8, 'big') + time.time_ns().to_bytes(8, 'big')

        combined_ikm = bytes(self._raw_pool) + os_entropy + time_entropy
        salt = hashlib.sha512(os_entropy + bytes(self.dice_rolls)).digest()
        used_info = info if info is not None else HKDF_INFO_PRIMARY

        conditioned_bytes = hkdf_sha512(
            ikm=combined_ikm,
            length=requested_bytes,
            salt=salt,
            info=used_info,
        )
        wipe_buffer(bytearray(os_entropy))
        return conditioned_bytes


if HAS_PYQT5:

    class EntropyCanvasWidget(QFrame):
        """
        Płótno rysunkowe Qt z cząsteczkami, na którym użytkownik porusza myszą,
        zbierając entropię kryptograficzną.
        """
        entropyUpdated = pyqtSignal()

        def __init__(self, harvester: VeritasEntropyHarvester, parent=None):
            super().__init__(parent)
            self.harvester = harvester
            self.setMinimumSize(320, 160)
            self.setMouseTracking(True)
            self.points = []  # Lista (QPoint, opacity, color_hue)
            self.setStyleSheet("background-color: #030712; border: 1px solid #00ffcc; border-radius: 6px;")

        def mouseMoveEvent(self, event: QMouseEvent):
            pos = event.pos()
            self.harvester.add_mouse_movement(pos.x(), pos.y())
            
            hue = (len(self.points) * 7) % 360
            self.points.append((pos, 1.0, hue))
            if len(self.points) > 120:
                self.points.pop(0)

            self.entropyUpdated.emit()
            self.update()

        def mousePressEvent(self, event: QMouseEvent):
            pos = event.pos()
            self.harvester.add_mouse_movement(pos.x(), pos.y())
            self.entropyUpdated.emit()
            self.update()

        def paintEvent(self, event):
            super().paintEvent(event)
            painter = QPainter(self)
            painter.setRenderHint(QPainter.Antialiasing)

            try:
                if not self.points:
                    painter.setPen(QPen(QColor("#475569"), 1, Qt.DashLine))
                    painter.drawText(
                        self.rect(),
                        Qt.AlignCenter,
                        "🖱️ PORUSZAJ MYSZĄ PO TYM POLU,\nABY WYGENEROWAĆ LOSOWĄ ENTROPIĘ..."
                    )
                    return

                for i in range(1, len(self.points)):
                    pt1, op1, h1 = self.points[i-1]
                    pt2, op2, h2 = self.points[i]
                    
                    color = QColor.fromHsv(h2, 220, 255, int(op2 * 220))
                    pen = QPen(color, 2, Qt.SolidLine, Qt.RoundCap)
                    painter.setPen(pen)
                    painter.drawLine(pt1, pt2)
                    
                    # Rysowanie punktu na końcu
                    if i == len(self.points) - 1:
                        painter.setBrush(QBrush(QColor("#00ffcc")))
                        painter.drawEllipse(pt2, 4, 4)
            finally:
                painter.end()


    class EntropyHarvesterWidget(QWidget):
        """
        Pełny Widget Qt zbierania entropii z ruchem myszy, wpisywaniem z klawiatures
        oraz opcjonalnymi rzutami kością.
        """
        entropyComplete = pyqtSignal(bytes)
        entropyChanged = pyqtSignal(float)

        def __init__(self, requested_entropy_bytes: int = 16, parent=None):
            super().__init__(parent)
            self.requested_bytes = requested_entropy_bytes
            self.harvester = VeritasEntropyHarvester()
            self._csprng_only = False
            self._ready_emitted = False
            self.setup_ui()

        def setup_ui(self):
            layout = QVBoxLayout(self)
            layout.setContentsMargins(8, 8, 8, 8)
            layout.setSpacing(8)

            # Pasek postępu entropii
            progress_layout = QHBoxLayout()
            progress_layout.addWidget(QLabel("USER-POOL (256b konserwatywnie · obrona w głąb):"))
            
            self.lbl_percentage = QLabel("0.0%")
            self.lbl_percentage.setStyleSheet("color: #00ffcc; font-weight: bold;")
            progress_layout.addWidget(self.lbl_percentage)
            layout.addLayout(progress_layout)

            self.progress_bar = QProgressBar()
            self.progress_bar.setRange(0, 100)
            self.progress_bar.setValue(0)
            self.progress_bar.setStyleSheet("""
                QProgressBar {
                    background-color: #0f172a;
                    border: 1px solid #334155;
                    border-radius: 4px;
                    height: 16px;
                    text-align: center;
                    color: #ffffff;
                    font-size: 10px;
                }
                QProgressBar::chunk {
                    background-color: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #0284c7, stop:1 #00ffcc);
                    border-radius: 3px;
                }
            """)
            layout.addWidget(self.progress_bar)

            # Kanwa dla myszki
            self.canvas = EntropyCanvasWidget(self.harvester, self)
            self.canvas.entropyUpdated.connect(self.on_entropy_updated)
            layout.addWidget(self.canvas)

            # Pola wpisywania losowego z klawiatury oraz kości
            inputs_box = QHBoxLayout()

            # Pole wpisywania z klawiatury
            kbd_box = QVBoxLayout()
            kbd_box.addWidget(QLabel("⌨️ PISZ LOSOWO NA KLAWIATURZE:"))
            self.txt_keyboard_input = QLineEdit()
            self.txt_keyboard_input.setPlaceholderText("Naciskaj losowe klawisze...")
            self.txt_keyboard_input.textChanged.connect(self.on_keystroke_typed)
            kbd_box.addWidget(self.txt_keyboard_input)
            inputs_box.addLayout(kbd_box, stretch=2)

            # Pole dla rzutów kością
            dice_box = QVBoxLayout()
            dice_box.addWidget(QLabel("🎲 RZUT KOŚCIĄ (1-6):"))
            dice_controls = QHBoxLayout()
            self.txt_dice_input = QLineEdit()
            self.txt_dice_input.setPlaceholderText("1-6")
            self.txt_dice_input.setMaximumWidth(50)
            
            btn_add_dice = QPushButton("➕ Dodaj")
            btn_add_dice.clicked.connect(self.action_add_dice)
            
            dice_controls.addWidget(self.txt_dice_input)
            dice_controls.addWidget(btn_add_dice)
            dice_box.addLayout(dice_controls)
            inputs_box.addLayout(dice_box, stretch=1)

            layout.addLayout(inputs_box)

            # Etykieta statusu źródeł
            self.lbl_stats = QLabel(
                "Klucz = HKDF-SHA512(CSPRNG ⊕ pool). Mysz nie zastępuje OS RNG. Źródła: Mysz (0) | Klawiatura (0) | Kości (0)"
            )
            self.lbl_stats.setStyleSheet("color: #94a3b8; font-size: 9px;")
            self.lbl_stats.setWordWrap(True)
            layout.addWidget(self.lbl_stats)

            self.btn_csprng = QPushButton("Tylko OS CSPRNG")
            self.btn_csprng.setToolTip(
                "H∞ systemu (secrets.token_bytes). User-mix pomijamy świadomie — to nie degradacja."
            )
            self.btn_csprng.clicked.connect(self._ack_csprng_only)
            layout.addWidget(self.btn_csprng)

        def _ack_csprng_only(self):
            r = QMessageBox.question(
                self,
                "CSPRNG only",
                "Pominąć zbiór z myszy?\n\n"
                "To jest poprawne kryptograficznie (secrets.token_bytes).\n"
                "Mix z myszy to obrona w głąb, nie wymóg BIP-39.\n\nKontynuować?",
                QMessageBox.Yes | QMessageBox.No,
                QMessageBox.No,
            )
            if r == QMessageBox.Yes:
                self._csprng_only = True
                self.lbl_stats.setText("Źródło: wyłącznie OS CSPRNG. User-pool = ∅. To jest OK.")
                self.progress_bar.setValue(100)
                self.lbl_percentage.setText("CSPRNG")
                if not self._ready_emitted:
                    self._ready_emitted = True
                    self.entropyComplete.emit(b"")

        def on_keystroke_typed(self, text: str):
            if text:
                last_char = text[-1]
                key_code = ord(last_char) if len(last_char) == 1 else 0
                self.harvester.add_keystroke(key_code, last_char)
                self.on_entropy_updated()

        def action_add_dice(self):
            val_str = self.txt_dice_input.text().strip()
            if val_str.isdigit():
                val = int(val_str)
                if self.harvester.add_dice_roll(val):
                    self.txt_dice_input.clear()
                    self.on_entropy_updated()

        def on_entropy_updated(self):
            pct = self.harvester.get_progress_percentage()
            bits = self.harvester.get_estimated_entropy_bits()

            self.progress_bar.setValue(int(pct))
            self.lbl_percentage.setText(f"{pct:.1f}% ({bits:.0f}/256b)")

            m_cnt = self.harvester.mouse_event_count
            k_cnt = self.harvester.keystroke_event_count
            d_cnt = len(self.harvester.dice_rolls)
            self.lbl_stats.setText(
                f"Klucz = HKDF-SHA512(CSPRNG ⊕ pool). Źródła: Mysz ({m_cnt}) | Klawiatura ({k_cnt}) | Kości ({d_cnt})"
            )

            self.entropyChanged.emit(pct)
            if self.harvester.is_complete() and not self._ready_emitted:
                self._ready_emitted = True
                self.entropyComplete.emit(b"")

        def get_finalized_entropy(self, info: bytes = None) -> bytes:
            """Finalizacja na żądanie (ceremonia). info rozdziela primary / recovery."""
            return self.harvester.finalize_entropy(self.requested_bytes, info=info)

        def wipe(self):
            self.harvester.wipe()
            self.txt_keyboard_input.clear()
            self.canvas.points.clear()
            self.canvas.update()
            self._csprng_only = False
            self._ready_emitted = False
            self.on_entropy_updated()

        def reset_harvester(self):
            self.harvester.reset()
            self.txt_keyboard_input.clear()
            self.canvas.points.clear()
            self.canvas.update()
            self._csprng_only = False
            self._ready_emitted = False
            self.on_entropy_updated()
