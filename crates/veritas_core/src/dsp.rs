use pyo3::prelude::*;
use pyo3::types::PyDict;
use std::f64::consts::PI;
use realfft::RealFftPlanner;

/// Generuje przebieg LFO (oscylatora niskiej częstotliwości)
pub fn generate_lfo_signal(
    num_samples: usize,
    sample_rate: usize,
    rate_hz: f64,
    shape: &str,
    depth: f64,
) -> Vec<f64> {
    if num_samples == 0 || depth <= 0.0001 {
        return vec![0.0; num_samples];
    }

    let mut out = Vec::with_capacity(num_samples);
    let mut sh_val = 0.0;
    let sh_step = (sample_rate as f64 / rate_hz.max(0.1)).max(1.0) as usize;

    for i in 0..num_samples {
        let t = i as f64 / sample_rate as f64;
        let phase = (t * rate_hz) % 1.0;

        let v = match shape {
            "triangle" => 2.0 * (2.0 * phase - 1.0).abs() - 1.0,
            "square" => if phase < 0.5 { 1.0 } else { -1.0 },
            "saw" => 2.0 * phase - 1.0,
            "random" => {
                if i % sh_step == 0 {
                    sh_val = (i as f64 * 12.9898 + t * 78.233).sin();
                }
                sh_val
            }
            _ => (2.0 * PI * phase).sin(), // default: sine
        };
        out.push(v * depth);
    }
    out
}

/// Generuje 4-fazową obwiednię ADSR (Attack, Decay, Sustain, Release)
pub fn generate_adsr_envelope(
    num_samples: usize,
    sample_rate: usize,
    attack_s: f64,
    decay_s: f64,
    sustain_level: f64,
    release_s: f64,
) -> Vec<f64> {
    if num_samples == 0 {
        return Vec::new();
    }

    let attack_len = (attack_s * sample_rate as f64).max(1.0) as usize;
    let decay_len = (decay_s * sample_rate as f64).max(1.0) as usize;
    let release_len = (release_s * sample_rate as f64).max(1.0) as usize;

    let sustain_start = attack_len + decay_len;
    let release_start = sustain_start.max(if num_samples > release_len { num_samples - release_len } else { 0 });

    let mut env = Vec::with_capacity(num_samples);
    for i in 0..num_samples {
        let val = if i < attack_len {
            0.5 * (1.0 - (PI * (i as f64 / attack_len as f64)).cos())
        } else if i < sustain_start {
            let t_decay = (i - attack_len) as f64 / decay_len.max(1) as f64;
            let decay_curve = (-3.0 * t_decay).exp();
            sustain_level + (1.0 - sustain_level) * decay_curve
        } else if i < release_start {
            sustain_level
        } else {
            let t_rel = (i - release_start) as f64 / (num_samples.saturating_sub(release_start)).max(1) as f64;
            sustain_level * (-4.0 * t_rel).exp()
        };
        env.push(val);
    }
    env
}

/// Chamberlin State Variable Filter (SVF) z nasyceniem przesteru
pub fn apply_state_variable_filter(
    samples: &[f64],
    sample_rate: usize,
    filter_type: &str,
    cutoff_hz: f64,
    resonance: f64,
    filter_env: Option<&[f64]>,
    env_amount: f64,
    drive: f64,
) -> Vec<f64> {
    let n = samples.len();
    if n == 0 {
        return Vec::new();
    }

    let mut out = Vec::with_capacity(n);
    let mut low = 0.0;
    let mut band = 0.0;
    let q_inv = 1.0 / resonance.clamp(0.1, 10.0);

    for (i, &sample) in samples.iter().enumerate() {
        let mut s_in = sample;
        if drive > 1.0 {
            s_in = (s_in * drive).tanh();
        }

        let mut cur_cutoff = cutoff_hz;
        if let Some(f_env) = filter_env {
            if i < f_env.len() {
                let env_val = f_env[i];
                if env_amount >= 0.0 {
                    cur_cutoff += env_amount * (18000.0 - cutoff_hz) * env_val;
                } else {
                    cur_cutoff += env_amount * (cutoff_hz - 30.0) * env_val;
                }
            }
        }
        cur_cutoff = cur_cutoff.clamp(30.0, 18000.0);

        let f1 = 2.0 * (PI * (cur_cutoff / sample_rate as f64).min(0.45)).sin();
        let hp = s_in - low - q_inv * band;
        band += f1 * hp;
        low += f1 * band;

        band = band.clamp(-4.0, 4.0);
        low = low.clamp(-4.0, 4.0);

        let filtered = match filter_type {
            "highpass" => hp,
            "bandpass" => band,
            "notch" => hp + low,
            _ => low, // default: lowpass
        };
        out.push(filtered);
    }
    out
}

/// Analog Tape Delay ze sprzężeniem zwrotnym
pub fn apply_subtractive_synth_delay(
    samples: &[f64],
    sample_rate: usize,
    delay_time: f64,
    feedback: f64,
) -> Vec<f64> {
    if delay_time <= 0.005 || feedback <= 0.01 {
        return samples.to_vec();
    }

    let delay_samples = (sample_rate as f64 * delay_time.min(1.5)) as usize;
    let tail_len = (sample_rate as f64 * (delay_time * 4.0).min(2.5)) as usize;
    let total_len = samples.len() + tail_len;

    let mut out = vec![0.0; total_len];
    out[..samples.len()].copy_from_slice(samples);

    for i in delay_samples..total_len {
        let delayed_sample = out[i - delay_samples];
        out[i] += delayed_sample * feedback;
    }
    out
}

#[inline]
fn osc_sample(wave: &str, freq: f64, t: f64) -> f64 {
    let phase = (freq * t) % 1.0;
    match wave {
        "square" => if phase < 0.5 { 1.0 } else { -1.0 },
        "triangle" => 2.0 * (2.0 * phase - 1.0).abs() - 1.0,
        "sine" => (2.0 * PI * phase).sin(),
        "noise" => (t * 9876.54).sin() * 12345.67 % 2.0 - 1.0,
        _ => 2.0 * phase - 1.0, // default: sawtooth
    }
}

/// Główny silnik syntezy subtraktywnej generujący próbki f64
pub fn synthesize_subtractive(
    frequency: f64,
    duration: f64,
    sample_rate: usize,
    vco1_wave: &str,
    vco1_octave: f64,
    vco1_detune: f64,
    vco1_vol: f64,
    vco2_wave: &str,
    vco2_octave: f64,
    vco2_detune: f64,
    vco2_vol: f64,
    vco_mix: f64,
    noise_level: f64,
    filter_type: &str,
    filter_cutoff: f64,
    filter_resonance: f64,
    filter_drive: f64,
    filter_env_amount: f64,
    vcf_attack: f64,
    vcf_decay: f64,
    vcf_sustain: f64,
    vcf_release: f64,
    vca_attack: f64,
    vca_decay: f64,
    vca_sustain: f64,
    vca_release: f64,
    lfo_rate: f64,
    lfo_depth: f64,
    lfo_shape: &str,
    lfo_target: &str,
    delay_time: f64,
    delay_feedback: f64,
    volume: f64,
) -> Vec<f64> {
    let num_samples = (sample_rate as f64 * duration) as usize;
    if num_samples == 0 {
        return Vec::new();
    }

    // 1. LFO
    let lfo_signal = generate_lfo_signal(num_samples, sample_rate, lfo_rate, lfo_shape, lfo_depth);

    // 2. ADSR VCF & VCA
    let vcf_envelope = generate_adsr_envelope(num_samples, sample_rate, vcf_attack, vcf_decay, vcf_sustain, vcf_release);
    let vca_envelope = generate_adsr_envelope(num_samples, sample_rate, vca_attack, vca_decay, vca_sustain, vca_release);

    let freq1_base = frequency * (2.0f64.powf(vco1_octave)) * (2.0f64.powf(vco1_detune / 1200.0));
    let freq2_base = frequency * (2.0f64.powf(vco2_octave)) * (2.0f64.powf(vco2_detune / 1200.0));

    let mut raw_samples = Vec::with_capacity(num_samples);

    // 3. Generowanie i mieszanie oscylatorów
    for i in 0..num_samples {
        let t = i as f64 / sample_rate as f64;
        let lfo_mod = lfo_signal[i];

        let f1 = if lfo_target == "pitch" { freq1_base * (1.0 + lfo_mod * 0.05) } else { freq1_base };
        let f2 = if lfo_target == "pitch" { freq2_base * (1.0 + lfo_mod * 0.05) } else { freq2_base };

        let s1 = osc_sample(vco1_wave, f1, t) * vco1_vol;
        let s2 = osc_sample(vco2_wave, f2, t) * vco2_vol;
        let s_noise = if noise_level > 0.001 {
            (t * 9876.54).sin() * 12345.67 % 2.0 - 1.0
        } else {
            0.0
        };

        let osc_mixed = (1.0 - vco_mix) * s1 + vco_mix * s2 + noise_level * s_noise;
        raw_samples.push(osc_mixed);
    }

    // 4. Modulacja odcięcia
    let vcf_envelope_mod = if lfo_target == "cutoff" {
        vcf_envelope.iter().zip(lfo_signal.iter()).map(|(&env, &lfo)| (env + lfo * 0.5).max(0.0)).collect::<Vec<_>>()
    } else {
        vcf_envelope
    };

    // 5. Filtracja rezonansowa SVF
    let filtered_samples = apply_state_variable_filter(
        &raw_samples,
        sample_rate,
        filter_type,
        filter_cutoff,
        filter_resonance,
        Some(&vcf_envelope_mod),
        filter_env_amount,
        filter_drive,
    );

    // 6. VCA i Tremolo
    let mut out_samples = Vec::with_capacity(num_samples);
    for i in 0..num_samples {
        let amp_mod = if lfo_target == "amp" { (1.0 + lfo_signal[i]).max(0.0) } else { 1.0 };
        out_samples.push(filtered_samples[i] * vca_envelope[i] * amp_mod * volume);
    }

    // 7. Delay
    if delay_time > 0.005 && delay_feedback > 0.01 {
        apply_subtractive_synth_delay(&out_samples, sample_rate, delay_time, delay_feedback)
    } else {
        out_samples
    }
}

// ─── Eksport PyO3 ───────────────────────────────────────────────────────────

#[pyfunction]
#[pyo3(signature = (num_samples, sample_rate=44100, rate_hz=4.0, shape="sine", depth=0.5))]
pub fn py_generate_lfo_signal(
    num_samples: usize,
    sample_rate: usize,
    rate_hz: f64,
    shape: &str,
    depth: f64,
) -> Vec<f64> {
    generate_lfo_signal(num_samples, sample_rate, rate_hz, shape, depth)
}

#[pyfunction]
#[pyo3(signature = (num_samples, sample_rate=44100, attack_s=0.01, decay_s=0.3, sustain_level=0.3, release_s=0.4))]
pub fn py_generate_adsr_envelope(
    num_samples: usize,
    sample_rate: usize,
    attack_s: f64,
    decay_s: f64,
    sustain_level: f64,
    release_s: f64,
) -> Vec<f64> {
    generate_adsr_envelope(num_samples, sample_rate, attack_s, decay_s, sustain_level, release_s)
}

#[pyfunction]
#[pyo3(signature = (samples, sample_rate=44100, filter_type="lowpass", cutoff_hz=2400.0, resonance=2.0, filter_env=None, env_amount=0.0, drive=1.0))]
pub fn py_apply_state_variable_filter(
    samples: Vec<f64>,
    sample_rate: usize,
    filter_type: &str,
    cutoff_hz: f64,
    resonance: f64,
    filter_env: Option<Vec<f64>>,
    env_amount: f64,
    drive: f64,
) -> Vec<f64> {
    apply_state_variable_filter(
        &samples,
        sample_rate,
        filter_type,
        cutoff_hz,
        resonance,
        filter_env.as_deref(),
        env_amount,
        drive,
    )
}

#[pyfunction]
#[pyo3(signature = (samples, sample_rate=44100, delay_time=0.25, feedback=0.35))]
pub fn py_apply_subtractive_synth_delay(
    samples: Vec<f64>,
    sample_rate: usize,
    delay_time: f64,
    feedback: f64,
) -> Vec<f64> {
    apply_subtractive_synth_delay(&samples, sample_rate, delay_time, feedback)
}

#[pyfunction]
#[pyo3(signature = (
    frequency=440.0,
    duration=1.0,
    sample_rate=44100,
    vco1_wave="sawtooth",
    vco1_octave=0.0,
    vco1_detune=0.0,
    vco1_vol=0.8,
    vco2_wave="square",
    vco2_octave=0.0,
    vco2_detune=0.0,
    vco2_vol=0.0,
    vco_mix=0.5,
    noise_level=0.0,
    filter_type="lowpass",
    filter_cutoff=2400.0,
    filter_resonance=2.0,
    filter_drive=1.0,
    filter_env_amount=0.5,
    vcf_attack=0.01,
    vcf_decay=0.3,
    vcf_sustain=0.3,
    vcf_release=0.4,
    vca_attack=0.005,
    vca_decay=0.3,
    vca_sustain=0.5,
    vca_release=0.4,
    lfo_rate=4.0,
    lfo_depth=0.0,
    lfo_shape="sine",
    lfo_target="cutoff",
    delay_time=0.0,
    delay_feedback=0.0,
    volume=0.8
))]
pub fn py_synthesize_subtractive(
    frequency: f64,
    duration: f64,
    sample_rate: usize,
    vco1_wave: &str,
    vco1_octave: f64,
    vco1_detune: f64,
    vco1_vol: f64,
    vco2_wave: &str,
    vco2_octave: f64,
    vco2_detune: f64,
    vco2_vol: f64,
    vco_mix: f64,
    noise_level: f64,
    filter_type: &str,
    filter_cutoff: f64,
    filter_resonance: f64,
    filter_drive: f64,
    filter_env_amount: f64,
    vcf_attack: f64,
    vcf_decay: f64,
    vcf_sustain: f64,
    vcf_release: f64,
    vca_attack: f64,
    vca_decay: f64,
    vca_sustain: f64,
    vca_release: f64,
    lfo_rate: f64,
    lfo_depth: f64,
    lfo_shape: &str,
    lfo_target: &str,
    delay_time: f64,
    delay_feedback: f64,
    volume: f64,
) -> Vec<f64> {
    synthesize_subtractive(
        frequency,
        duration,
        sample_rate,
        vco1_wave,
        vco1_octave,
        vco1_detune,
        vco1_vol,
        vco2_wave,
        vco2_octave,
        vco2_detune,
        vco2_vol,
        vco_mix,
        noise_level,
        filter_type,
        filter_cutoff,
        filter_resonance,
        filter_drive,
        filter_env_amount,
        vcf_attack,
        vcf_decay,
        vcf_sustain,
        vcf_release,
        vca_attack,
        vca_decay,
        vca_sustain,
        vca_release,
        lfo_rate,
        lfo_depth,
        lfo_shape,
        lfo_target,
        delay_time,
        delay_feedback,
        volume,
    )
}

#[pyfunction]
#[pyo3(signature = (
    frequency=440.0,
    duration=1.0,
    sample_rate=44100,
    vco1_wave="sawtooth",
    vco1_octave=0.0,
    vco1_detune=0.0,
    vco1_vol=0.8,
    vco2_wave="square",
    vco2_octave=0.0,
    vco2_detune=0.0,
    vco2_vol=0.0,
    vco_mix=0.5,
    noise_level=0.0,
    filter_type="lowpass",
    filter_cutoff=2400.0,
    filter_resonance=2.0,
    filter_drive=1.0,
    filter_env_amount=0.5,
    vcf_attack=0.01,
    vcf_decay=0.3,
    vcf_sustain=0.3,
    vcf_release=0.4,
    vca_attack=0.005,
    vca_decay=0.3,
    vca_sustain=0.5,
    vca_release=0.4,
    lfo_rate=4.0,
    lfo_depth=0.0,
    lfo_shape="sine",
    lfo_target="cutoff",
    delay_time=0.0,
    delay_feedback=0.0,
    volume=0.8
))]
pub fn py_synthesize_subtractive_pcm<'py>(
    py: Python<'py>,
    frequency: f64,
    duration: f64,
    sample_rate: usize,
    vco1_wave: &str,
    vco1_octave: f64,
    vco1_detune: f64,
    vco1_vol: f64,
    vco2_wave: &str,
    vco2_octave: f64,
    vco2_detune: f64,
    vco2_vol: f64,
    vco_mix: f64,
    noise_level: f64,
    filter_type: &str,
    filter_cutoff: f64,
    filter_resonance: f64,
    filter_drive: f64,
    filter_env_amount: f64,
    vcf_attack: f64,
    vcf_decay: f64,
    vcf_sustain: f64,
    vcf_release: f64,
    vca_attack: f64,
    vca_decay: f64,
    vca_sustain: f64,
    vca_release: f64,
    lfo_rate: f64,
    lfo_depth: f64,
    lfo_shape: &str,
    lfo_target: &str,
    delay_time: f64,
    delay_feedback: f64,
    volume: f64,
) -> &'py pyo3::types::PyBytes {
    let samples = synthesize_subtractive(
        frequency,
        duration,
        sample_rate,
        vco1_wave,
        vco1_octave,
        vco1_detune,
        vco1_vol,
        vco2_wave,
        vco2_octave,
        vco2_detune,
        vco2_vol,
        vco_mix,
        noise_level,
        filter_type,
        filter_cutoff,
        filter_resonance,
        filter_drive,
        filter_env_amount,
        vcf_attack,
        vcf_decay,
        vcf_sustain,
        vcf_release,
        vca_attack,
        vca_decay,
        vca_sustain,
        vca_release,
        lfo_rate,
        lfo_depth,
        lfo_shape,
        lfo_target,
        delay_time,
        delay_feedback,
        volume,
    );

    let mut pcm = Vec::with_capacity(samples.len() * 2);
    for s in samples {
        let clamped = s.clamp(-1.0, 1.0);
        let sample_i16 = (clamped * 32767.0) as i16;
        pcm.extend_from_slice(&sample_i16.to_le_bytes());
    }
    pyo3::types::PyBytes::new(py, &pcm)
}

/// Szybka analiza klatki audio czasu rzeczywistego (FFT, pasma, oscyloskop)
#[pyfunction]
#[pyo3(signature = (audio_buffer, sample_rate=44100))]
pub fn py_analyze_audio_frame<'py>(
    py: Python<'py>,
    audio_buffer: Vec<f64>,
    sample_rate: usize,
) -> PyResult<&'py PyDict> {
    let dict = PyDict::new(py);
    let n = audio_buffer.len();
    if n < 64 {
        dict.set_item("bass", 0.0)?;
        dict.set_item("mid", 0.0)?;
        dict.set_item("treble", 0.0)?;
        dict.set_item("beat", 0.0)?;
        dict.set_item("waveform", vec![0.0f32; 64])?;
        dict.set_item("spectrum", vec![0.0f32; 32])?;
        return Ok(dict);
    }

    // 1. Wykrywanie ciszy
    let mut raw_peak = 0.0f64;
    for &s in &audio_buffer {
        let a = s.abs();
        if a > raw_peak {
            raw_peak = a;
        }
    }

    if raw_peak < 1e-4 {
        dict.set_item("bass", 0.0)?;
        dict.set_item("mid", 0.0)?;
        dict.set_item("treble", 0.0)?;
        dict.set_item("beat", 0.0)?;
        dict.set_item("waveform", vec![0.0f32; 64])?;
        dict.set_item("spectrum", vec![0.0f32; 32])?;
        return Ok(dict);
    }

    // 2. Normalizacja wzmocnienia
    let gain = 1.0 / (raw_peak * 1.05).max(0.005);
    let norm_factor = gain.min(8.0);
    let normalized: Vec<f64> = audio_buffer.iter().map(|&s| (s * norm_factor).clamp(-1.0, 1.0)).collect();

    // 3. Ekstrakcja 64 próbek oscyloskopu z triggerem przejścia przez zero
    let recent_start = normalized.len().saturating_sub(128);
    let recent = &normalized[recent_start..];
    let mut start_idx = 0;
    for i in 0..recent.len().saturating_sub(1) {
        if recent[i] < 0.0 && recent[i + 1] >= 0.0 && i < 64 {
            start_idx = i;
            break;
        }
    }

    let mut waveform_64 = Vec::with_capacity(64);
    let avail = recent.len().saturating_sub(start_idx);
    if avail >= 64 {
        for i in 0..64 {
            waveform_64.push(recent[start_idx + i] as f32);
        }
    } else {
        for i in 0..64 {
            let t = i as f64 / 63.0;
            let src_idx = (t * (recent.len() - 1) as f64) as usize;
            waveform_64.push(recent[src_idx.min(recent.len() - 1)] as f32);
        }
    }

    // 4. Okienkowanie Hann
    let mut windowed: Vec<f64> = normalized.iter().enumerate().map(|(i, &s)| {
        let w = 0.5 * (1.0 - (2.0 * PI * i as f64 / (n - 1) as f64).cos());
        s * w
    }).collect();

    // 5. Transformata FFT (real-to-complex)
    let mut real_planner = RealFftPlanner::<f64>::new();
    let r2c = real_planner.plan_fft_forward(n);
    let mut spectrum_complex = r2c.make_output_vec();
    let _ = r2c.process(&mut windowed, &mut spectrum_complex);

    let num_bins = spectrum_complex.len();
    let mut fft_mag = Vec::with_capacity(num_bins);
    for c in spectrum_complex {
        let mag = (c.re * c.re + c.im * c.im).sqrt() / 256.0;
        fft_mag.push(mag);
    }

    // 6. Energie pasm: bass (20-250 Hz), mid (250-4000 Hz), treble (4000-16000 Hz)
    let freq_step = sample_rate as f64 / n as f64;
    let mut bass_sum = 0.0;
    let mut bass_count = 0usize;
    let mut mid_sum = 0.0;
    let mut mid_count = 0usize;
    let mut treble_sum = 0.0;
    let mut treble_count = 0usize;

    for (i, &mag) in fft_mag.iter().enumerate() {
        let f = i as f64 * freq_step;
        if f >= 20.0 && f < 250.0 {
            bass_sum += mag;
            bass_count += 1;
        } else if f >= 250.0 && f < 4000.0 {
            mid_sum += mag;
            mid_count += 1;
        } else if f >= 4000.0 && f < 16000.0 {
            treble_sum += mag;
            treble_count += 1;
        }
    }

    let bass_energy = if bass_count > 0 { bass_sum / bass_count as f64 } else { 0.0 };
    let mid_energy = if mid_count > 0 { mid_sum / mid_count as f64 } else { 0.0 };
    let treble_energy = if treble_count > 0 { treble_sum / treble_count as f64 } else { 0.0 };

    let bass_val = (bass_energy * 3.5).clamp(0.0, 1.0);
    let mid_val = (mid_energy * 4.0).clamp(0.0, 1.0);
    let treble_val = (treble_energy * 4.5).clamp(0.0, 1.0);
    let beat_val = if bass_val > 0.55 { 1.0 } else { 0.0 };

    // 7. 32 pasma spektrogramu w skali logarytmicznej (20 Hz - 18 kHz)
    let min_log = 20.0f64.ln();
    let max_log = 18000.0f64.ln();
    let log_step = (max_log - min_log) / 32.0;
    let mut spectrum_32 = Vec::with_capacity(32);

    for k in 0..32 {
        let f_low = (min_log + k as f64 * log_step).exp();
        let f_high = (min_log + (k + 1) as f64 * log_step).exp();
        let mut band_sum = 0.0;
        let mut band_count = 0usize;
        for (i, &mag) in fft_mag.iter().enumerate() {
            let f = i as f64 * freq_step;
            if f >= f_low && f < f_high {
                band_sum += mag;
                band_count += 1;
            }
        }
        let band_pwr = if band_count > 0 { band_sum / band_count as f64 } else { 1e-5 };
        let db = 20.0 * (band_pwr.max(1e-5)).log10();
        let normalized_db = ((db + 50.0) / 45.0).clamp(0.0, 1.0) as f32;
        spectrum_32.push(normalized_db);
    }

    dict.set_item("bass", bass_val)?;
    dict.set_item("mid", mid_val)?;
    dict.set_item("treble", treble_val)?;
    dict.set_item("beat", beat_val)?;
    dict.set_item("waveform", waveform_64)?;
    dict.set_item("spectrum", spectrum_32)?;

    Ok(dict)
}
