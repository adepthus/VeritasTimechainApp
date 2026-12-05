# -*- coding: utf-8 -*-
"""
Veritas Timechain Suite — Rust vs Python Performance Benchmarks
Porównanie czasu wykonania kluczowych operacji silnika:
1. Subtractive Synth DSP (Oscylatory + SVF 24dB/oct + ADSR + LFO + Tape Delay)
2. BIP-39 Mnemonic to Seed Derivation (2048 rund PBKDF2-HMAC-SHA512)
3. P2P Wire Framing + Blake2b-256 Personalised Checksum
"""
import sys
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
import time
import hashlib
import unicodedata
from sound_engine import KurantSoundResonator, generate_adsr_envelope, generate_lfo_signal, apply_state_variable_filter, apply_subtractive_synth_delay
from bip39_engine import WORDLIST, validate_mnemonic
try:
    import veritas_core
except ImportError:
    if __name__ != "__main__":
        import pytest
        pytest.skip(
            "veritas_core extension is not installed; Rust crate is covered by cargo test",
            allow_module_level=True,
        )
    raise
import wire_format


def benchmark_dsp(iterations=20):
    print(f"\n[1] Benchmark DSP Subtractive Synth ({iterations} generacji 1.5s audio 44.1kHz):")
    
    # Python pure loop benchmark
    t0 = time.perf_counter()
    for _ in range(iterations):
        num_samples = int(44100 * 1.5)
        lfo = generate_lfo_signal(num_samples, 44100, 4.5, "sine", 0.15)
        vcf_env = generate_adsr_envelope(num_samples, 44100, 0.015, 0.35, 0.25, 0.4)
        vca_env = generate_adsr_envelope(num_samples, 44100, 0.008, 0.4, 0.5, 0.6)
        raw = [0.0] * num_samples
        for i in range(num_samples):
            t = i / 44100.0
            raw[i] = ((2.0 * ((440.0 * t) % 1.0) - 1.0) * 0.8)
        filtered = apply_state_variable_filter(raw, 44100, "lowpass", 2800.0, 2.2, vcf_env, 0.65, 1.3)
        out = [filtered[i] * vca_env[i] * 0.8 for i in range(num_samples)]
        _ = apply_subtractive_synth_delay(out, 44100, 0.28, 0.35)
    py_duration = time.perf_counter() - t0
    
    # Rust native SIMD benchmark
    t0 = time.perf_counter()
    for _ in range(iterations):
        _ = veritas_core.py_synthesize_subtractive(
            frequency=440.0,
            duration=1.5,
            sample_rate=44100,
            vco1_wave="sawtooth",
            vco1_octave=0.0,
            vco1_detune=0.0,
            vco1_vol=0.8,
            vco2_wave="square",
            vco2_octave=0.0,
            vco2_detune=4.0,
            vco2_vol=0.7,
            vco_mix=0.5,
            noise_level=0.02,
            filter_type="lowpass",
            filter_cutoff=2800.0,
            filter_resonance=2.2,
            filter_drive=1.3,
            filter_env_amount=0.65,
            vcf_attack=0.015,
            vcf_decay=0.35,
            vcf_sustain=0.25,
            vcf_release=0.4,
            vca_attack=0.008,
            vca_decay=0.4,
            vca_sustain=0.5,
            vca_release=0.6,
            lfo_rate=4.5,
            lfo_depth=0.15,
            lfo_shape="sine",
            lfo_target="cutoff",
            delay_time=0.28,
            delay_feedback=0.35,
            volume=0.8,
        )
    rust_duration = time.perf_counter() - t0

    speedup = py_duration / max(0.0001, rust_duration)
    print(f"  • Python czas: {py_duration:.4f} s (średnio {py_duration/iterations*1000:.2f} ms / dźwięk)")
    print(f"  • Rust czas:   {rust_duration:.4f} s (średnio {rust_duration/iterations*1000:.2f} ms / dźwięk)")
    print(f"  ⚡ PRZYSPIESZENIE RUST: {speedup:.1f}x szybsze!")

def benchmark_keystore(iterations=200):
    print(f"\n[2] Benchmark BIP-39 PBKDF2-HMAC-SHA512 ({iterations} derywacji nasion):")
    mnemonic = "abandon abandon abandon abandon abandon abandon abandon abandon abandon abandon abandon about"
    passphrase = "TREZOR_TEST_PASSPHRASE_VERITAS_SUITE"

    # Python hashlib
    t0 = time.perf_counter()
    for _ in range(iterations):
        m_norm = unicodedata.normalize("NFKD", mnemonic)
        p_norm = unicodedata.normalize("NFKD", "mnemonic" + passphrase)
        _ = hashlib.pbkdf2_hmac("sha512", m_norm.encode("utf-8"), p_norm.encode("utf-8"), 2048, 64)
    py_duration = time.perf_counter() - t0

    # Rust
    t0 = time.perf_counter()
    for _ in range(iterations):
        _ = veritas_core.py_bip39_mnemonic_to_seed(mnemonic, passphrase)
    rust_duration = time.perf_counter() - t0

    speedup = py_duration / max(0.0001, rust_duration)
    print(f"  • Python czas: {py_duration:.4f} s (średnio {py_duration/iterations*1000:.2f} ms / derywację)")
    print(f"  • Rust czas:   {rust_duration:.4f} s (średnio {rust_duration/iterations*1000:.2f} ms / derywację)")
    print(f"  ⚡ PRZYSPIESZENIE RUST: {speedup:.1f}x szybsze!")

def benchmark_wire(iterations=10000):
    print(f"\n[3] Benchmark P2P Wire Framing + Blake2b ({iterations} pakunków):")
    payload = b"test payload for p2p mesh gossip protocol transmission"

    # Python pure framing
    t0 = time.perf_counter()
    for _ in range(iterations):
        h = hashlib.blake2b(digest_size=32, person=b"veritas-msg-v1")
        h.update(bytes([0x11]))
        h.update(payload)
        chk = h.digest()[:4]
        body = bytes([0x11]) + payload + chk
        _ = len(body).to_bytes(4, 'little') + body
    py_duration = time.perf_counter() - t0

    # Rust
    t0 = time.perf_counter()
    for _ in range(iterations):
        _ = veritas_core.py_pack_wire_frame(1, 0x01, payload)
    rust_duration = time.perf_counter() - t0

    speedup = py_duration / max(0.0001, rust_duration)
    print(f"  • Python czas: {py_duration:.4f} s (średnio {py_duration/iterations*1000000:.2f} µs / ramkę)")
    print(f"  • Rust czas:   {rust_duration:.4f} s (średnio {rust_duration/iterations*1000000:.2f} µs / ramkę)")
    print(f"  ⚡ PRZYSPIESZENIE RUST: {speedup:.1f}x szybsze!")

def benchmark_pbkdf2_600k(iterations=5):
    print(f"\n[4] Benchmark PBKDF2-HMAC-SHA256 (600 000 rund NIST) ({iterations} powtórzeń):")
    pw = "SuperSecureMasterPassphrase2026!"
    salt = b"0123456789abcdef"

    # Python
    t0 = time.perf_counter()
    for _ in range(iterations):
        _ = hashlib.pbkdf2_hmac("sha256", pw.encode("utf-8"), salt, 600_000, 32)
    py_duration = time.perf_counter() - t0

    # Rust
    t0 = time.perf_counter()
    for _ in range(iterations):
        _ = veritas_core.py_pbkdf2_hmac_sha256(pw, salt, 600_000, 32)
    rust_duration = time.perf_counter() - t0

    speedup = py_duration / max(0.0001, rust_duration)
    print(f"  • Python czas: {py_duration:.4f} s (średnio {py_duration/iterations*1000:.2f} ms / wyprowadzenie)")
    print(f"  • Rust czas:   {rust_duration:.4f} s (średnio {rust_duration/iterations*1000:.2f} ms / wyprowadzenie)")
    print(f"  ⚡ PRZYSPIESZENIE RUST: {speedup:.1f}x szybsze!")

def benchmark_audio_fft(iterations=1000):
    print(f"\n[5] Benchmark Analizy Spektrogramu Audio 60 FPS ({iterations} klatek 512 próbek):")
    import numpy as np
    buf = np.random.randn(512).astype(np.float32)
    buf_list = buf.tolist()

    # Python numpy flow
    hanning = np.hanning(512).astype(np.float32)
    band_matrix = np.random.randn(257, 32).astype(np.float32)
    t0 = time.perf_counter()
    for _ in range(iterations):
        w = buf * hanning
        fft_c = np.fft.rfft(w)
        mag = np.abs(fft_c) / 256.0
        _ = np.dot(mag, band_matrix)
        recent = buf[-128:]
        _ = np.where((recent[:-1] < 0) & (recent[1:] >= 0))[0]
    py_duration = time.perf_counter() - t0

    # Rust flow
    t0 = time.perf_counter()
    for _ in range(iterations):
        _ = veritas_core.py_analyze_audio_frame(buf_list, 44100)
    rust_duration = time.perf_counter() - t0

    speedup = py_duration / max(0.0001, rust_duration)
    print(f"  • Python czas: {py_duration:.4f} s (średnio {py_duration/iterations*1000000:.2f} µs / klatkę)")
    print(f"  • Rust czas:   {rust_duration:.4f} s (średnio {rust_duration/iterations*1000000:.2f} µs / klatkę)")
    print(f"  ⚡ PRZYSPIESZENIE RUST: {speedup:.1f}x szybsze!")

def benchmark_schnorr_verify(iterations=500):
    print(f"\n[6] Benchmark Weryfikacji Podpisów BIP-340 Schnorr ({iterations} weryfikacji):")
    from embit import ec
    priv = ec.PrivateKey(bytes([0x01] * 31 + [0x02]))
    pub_xonly = priv.get_public_key().xonly()
    digest = hashlib.sha256(b"Test message to verify with BIP-340").digest()
    sig = veritas_core.py_sign_schnorr(priv.secret, digest)

    # Python embit
    t0 = time.perf_counter()
    for _ in range(iterations):
        pub_obj = ec.PublicKey.from_xonly(pub_xonly)
        sig_obj = ec.SchnorrSig.parse(sig)
        _ = pub_obj.schnorr_verify(sig_obj, digest)
    py_duration = time.perf_counter() - t0

    # Rust k256
    t0 = time.perf_counter()
    for _ in range(iterations):
        _ = veritas_core.py_verify_schnorr(pub_xonly, digest, sig)
    rust_duration = time.perf_counter() - t0

    speedup = py_duration / max(0.0001, rust_duration)
    print(f"  • Python czas: {py_duration:.4f} s (średnio {py_duration/iterations*1000000:.2f} µs / podpis)")
    print(f"  • Rust czas:   {rust_duration:.4f} s (średnio {rust_duration/iterations*1000000:.2f} µs / podpis)")
    print(f"  ⚡ PRZYSPIESZENIE RUST: {speedup:.1f}x szybsze!")

if __name__ == "__main__":
    print("=" * 65)
    print("  VERITAS TIMECHAIN SUITE — BENCHMARK WYDAJNOŚCI RUST VS PYTHON")
    print(f"  Wersja silnika: {veritas_core.__version__}")
    print(f"  Natywny backend: {veritas_core.BACKEND}")
    print("=" * 65)
    benchmark_dsp(iterations=10)
    benchmark_keystore(iterations=100)
    benchmark_wire(iterations=5000)
    benchmark_pbkdf2_600k(iterations=4)
    benchmark_audio_fft(iterations=500)
    benchmark_schnorr_verify(iterations=300)
    print("\n" + "=" * 65)
    print("  Wszystkie benchmarki zakończone sukcesem!")
    print("=" * 65)
