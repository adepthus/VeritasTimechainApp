use pyo3::prelude::*;
use std::f64::consts::PI;

pub fn apply_chime_compressor(
    samples: &[f64],
    threshold: f64,
    ratio: f64,
    knee: f64,
    makeup_gain: f64,
    soft_clip: bool,
) -> Vec<f64> {
    let mut out = Vec::with_capacity(samples.len());
    let half_knee = knee / 2.0;

    for &s in samples {
        let abs_s = s.abs();
        let compressed_abs = if abs_s <= (threshold - half_knee) {
            abs_s
        } else if abs_s >= (threshold + half_knee) {
            let over = abs_s - threshold;
            threshold + (over / ratio)
        } else {
            let x = abs_s - threshold + half_knee;
            abs_s + ((1.0 / ratio - 1.0) * (x * x)) / (2.0 * knee)
        };

        let sign = if s < 0.0 { -1.0 } else { 1.0 };
        let mut compressed = sign * compressed_abs * makeup_gain;

        if soft_clip {
            compressed = compressed.tanh();
        }
        out.push(compressed);
    }
    out
}

pub fn apply_chime_envelope(
    samples: &[f64],
    sample_rate: usize,
    attack_time: f64,
    decay_mult: f64,
    sustain_level: f64,
) -> Vec<f64> {
    let n = samples.len();
    if n == 0 {
        return Vec::new();
    }
    let attack_samples = (sample_rate as f64 * attack_time) as usize;
    let mut out = Vec::with_capacity(n);

    for (i, &s) in samples.iter().enumerate() {
        let env = if i < attack_samples && attack_samples > 0 {
            0.5 * (1.0 - (PI * (i as f64) / (attack_samples as f64)).cos())
        } else {
            let t = (i - attack_samples) as f64 / (sample_rate as f64);
            let decay = (-t * decay_mult).exp();
            decay * (1.0 - sustain_level) + sustain_level
        };
        out.push(s * env);
    }
    out
}

pub fn synthesize_tone_pcm(
    freq: f64,
    duration_s: f64,
    sample_rate: usize,
    harmonics: &[(f64, f64)],
    volume: f64,
) -> Vec<u8> {
    let total_samples = (duration_s * sample_rate as f64) as usize;
    let mut raw_samples = vec![0.0; total_samples];

    for (i, sample) in raw_samples.iter_mut().enumerate() {
        let t = i as f64 / sample_rate as f64;
        let mut val = (2.0 * PI * freq * t).sin();
        for &(h_mult, h_amp) in harmonics {
            val += h_amp * (2.0 * PI * freq * h_mult * t).sin();
        }
        *sample = val;
    }

    let shaped = apply_chime_envelope(&raw_samples, sample_rate, 0.008, 1.2, 0.0);
    let compressed = apply_chime_compressor(&shaped, 0.55, 4.5, 0.1, 1.15, true);

    let mut pcm_bytes = Vec::with_capacity(total_samples * 2);
    for s in compressed {
        let clamped = (s * volume * 32767.0).max(-32768.0).min(32767.0) as i16;
        pcm_bytes.extend_from_slice(&clamped.to_le_bytes());
    }
    pcm_bytes
}

#[pyfunction]
#[pyo3(name = "apply_chime_compressor")]
pub fn py_apply_chime_compressor(
    samples: Vec<f64>,
    threshold: Option<f64>,
    ratio: Option<f64>,
    knee: Option<f64>,
    makeup_gain: Option<f64>,
    soft_clip: Option<bool>,
) -> Vec<f64> {
    apply_chime_compressor(
        &samples,
        threshold.unwrap_or(0.55),
        ratio.unwrap_or(4.5),
        knee.unwrap_or(0.1),
        makeup_gain.unwrap_or(1.15),
        soft_clip.unwrap_or(true),
    )
}

#[pyfunction]
#[pyo3(name = "apply_chime_envelope")]
pub fn py_apply_chime_envelope(
    samples: Vec<f64>,
    sample_rate: Option<usize>,
    attack_time: Option<f64>,
    decay_mult: Option<f64>,
    sustain_level: Option<f64>,
) -> Vec<f64> {
    apply_chime_envelope(
        &samples,
        sample_rate.unwrap_or(44100),
        attack_time.unwrap_or(0.008),
        decay_mult.unwrap_or(1.0),
        sustain_level.unwrap_or(0.0),
    )
}

#[pyfunction]
#[pyo3(name = "synthesize_tone_pcm")]
pub fn py_synthesize_tone_pcm(
    freq: f64,
    duration_s: f64,
    sample_rate: Option<usize>,
    harmonics: Option<Vec<(f64, f64)>>,
    volume: Option<f64>,
) -> Vec<u8> {
    let harms = harmonics.unwrap_or_else(|| vec![(2.0, 0.3), (3.0, 0.15), (4.0, 0.08)]);
    synthesize_tone_pcm(freq, duration_s, sample_rate.unwrap_or(44100), &harms, volume.unwrap_or(0.8))
}
