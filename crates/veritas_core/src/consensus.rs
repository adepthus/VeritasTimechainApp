use pyo3::prelude::*;
use sha2::{Sha256, Digest};

/// Standard Bitcoin Core (policy) dla wyjścia OP_RETURN: max 80 B danych.
pub const OP_RETURN_MAX_DATA_BYTES: usize = 80;
/// OP_RETURN (1) + OP_PUSHDATA1 (1) + długość (1) + 80 B danych = 83 B scriptPubKey.
pub const OP_RETURN_MAX_SCRIPT_BYTES: usize = 83;

const OP_RETURN: u8 = 0x6a;
const OP_PUSHDATA1: u8 = 0x4c;
const MAX_DIRECT_PUSH: usize = 75;

/// Parytet z identity_engine.TaprootFidelityBondProfile.calculate_voice_power (referencja Python):
/// log2(1 + sats) * (1 + age_blocks / 144), bez górnego limitu mnożnika.
pub fn calculate_voice_power(satoshis: i64, locktime_blocks: i64) -> f64 {
    if satoshis <= 0 {
        return 0.0;
    }
    let sat_f = satoshis as f64;
    let age_f = locktime_blocks.max(0) as f64;
    (1.0 + sat_f).log2() * (1.0 + age_f / 144.0)
}

/// Parytet z veritas_engine.compute_temporal_mass: tanh(ln(1 + Δt_days) / scale), scale = 10.
pub fn calculate_temporal_mass(age_days: f64, scale: Option<f64>) -> f64 {
    if !(age_days > 0.0) {
        return 0.0;
    }
    let s = match scale {
        Some(v) if v > 0.0 => v,
        _ => 10.0,
    };
    (age_days.ln_1p() / s).tanh()
}

/// LEGACY NON-CANONICAL scalar exponential decay (kept only for ABI backward compatibility).
/// Do NOT use as a truth score; use `compute_irreversibility_mass` paired with external `VerifiabilityState`.
#[deprecated(note = "Legacy scalar formula; use compute_irreversibility_mass paired with external VerifiabilityState")]
pub fn calculate_epistemic_mass(base_mass: f64, days_elapsed: f64, decay_lambda: Option<f64>) -> f64 {
    if base_mass <= 0.0 {
        return 0.0;
    }
    let lambda = decay_lambda.unwrap_or(0.001);
    base_mass * (-lambda * days_elapsed.max(0.0)).exp()
}

/// Canonical M_irreversibility (IRREVERSIBILITY_PARAMS_V1 parity with veritas-lite).
/// Ordering index of public commitment revision cost ONLY; zero information on semantic truth.
pub fn compute_irreversibility_mass(
    confirmations_btc: u64,
    confirmations_xtb: u64,
    dual_rail_final: bool,
    fee_sats: u64,
    fidelity_bond_sats: u64,
) -> f64 {
    let w_depth_b = (confirmations_btc as f64).ln_1p();
    let w_depth_a = if dual_rail_final || confirmations_btc == 0 {
        (confirmations_xtb as f64).ln_1p()
    } else {
        0.0
    };
    let w_depth = w_depth_b + w_depth_a;
    let w_fee = 0.25 * ((fee_sats as f64) / 1000.0).ln_1p();
    let w_bond = 1.50 * ((fidelity_bond_sats as f64) / 100_000.0).ln_1p();
    let gamma = if dual_rail_final { 1.50 } else { 1.00 };
    gamma * (w_depth + w_fee + w_bond)
}

/// Parytet z veritas_engine.generate_deterministic_seal_id: "0x" + SHA256(h:hash:glyph:tag)[:16].
pub fn generate_deterministic_seal_id(
    block_height: u64,
    block_hash: &str,
    glyph_seed: &str,
    layer_tag: &str,
) -> String {
    let raw = format!("{}:{}:{}:{}", block_height, block_hash, glyph_seed, layer_tag);
    let mut hasher = Sha256::new();
    hasher.update(raw.as_bytes());
    let result = hasher.finalize();
    let hex_full = hex::encode(result);
    format!("0x{}", &hex_full[..16])
}

/// scriptPubKey OP_RETURN zgodny ze standardem 83 B:
/// 1..=75 → 6a <len> <data>; 76..=80 → 6a 4c <len> <data>; 0 lub > 80 → błąd (bez pustego 6a00 i bez obcinania).
pub fn build_op_return_script(payload: &[u8]) -> Result<Vec<u8>, String> {
    let len = payload.len();
    if len == 0 {
        return Err(
            "OP_RETURN payload cannot be empty (requires 1..80 bytes).".to_string()
        );
    }
    if len > OP_RETURN_MAX_DATA_BYTES {
        return Err(format!(
            "OP_RETURN payload too large: {} bytes (max {}; scriptPubKey max {} B)",
            len, OP_RETURN_MAX_DATA_BYTES, OP_RETURN_MAX_SCRIPT_BYTES
        ));
    }
    let mut script = Vec::with_capacity(len + 3);
    script.push(OP_RETURN);
    if len > MAX_DIRECT_PUSH {
        script.push(OP_PUSHDATA1);
    }
    script.push(len as u8);
    script.extend_from_slice(payload);
    if script.len() > OP_RETURN_MAX_SCRIPT_BYTES {
        return Err(format!(
            "OP_RETURN scriptPubKey too large: {} bytes (max {})",
            script.len(), OP_RETURN_MAX_SCRIPT_BYTES
        ));
    }
    Ok(script)
}

#[pyfunction]
#[pyo3(name = "calculate_voice_power")]
pub fn py_calculate_voice_power(satoshis: i64, locktime_blocks: i64) -> f64 {
    calculate_voice_power(satoshis, locktime_blocks)
}

#[pyfunction]
#[pyo3(name = "calculate_temporal_mass")]
pub fn py_calculate_temporal_mass(age_days: f64, scale: Option<f64>) -> f64 {
    calculate_temporal_mass(age_days, scale)
}

#[pyfunction]
#[pyo3(name = "calculate_epistemic_mass")]
#[allow(deprecated)]
pub fn py_calculate_epistemic_mass(base_mass: f64, days_elapsed: f64, decay_lambda: Option<f64>) -> f64 {
    calculate_epistemic_mass(base_mass, days_elapsed, decay_lambda)
}

#[pyfunction]
#[pyo3(name = "compute_irreversibility_mass")]
pub fn py_compute_irreversibility_mass(
    confirmations_btc: u64,
    confirmations_xtb: u64,
    dual_rail_final: bool,
    fee_sats: u64,
    fidelity_bond_sats: u64,
) -> f64 {
    compute_irreversibility_mass(
        confirmations_btc,
        confirmations_xtb,
        dual_rail_final,
        fee_sats,
        fidelity_bond_sats,
    )
}

#[pyfunction]
#[pyo3(name = "generate_deterministic_seal_id")]
pub fn py_generate_deterministic_seal_id(
    block_height: u64,
    block_hash: &str,
    glyph_seed: &str,
    layer_tag: &str,
) -> String {
    generate_deterministic_seal_id(block_height, block_hash, glyph_seed, layer_tag)
}

#[pyfunction]
#[pyo3(name = "build_op_return_script")]
pub fn py_build_op_return_script(payload: Vec<u8>) -> PyResult<Vec<u8>> {
    build_op_return_script(&payload)
        .map_err(pyo3::exceptions::PyValueError::new_err)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn op_return_len_0() {
        let err = build_op_return_script(&[]).unwrap_err();
        assert!(err.contains("empty"));
        assert_eq!(build_op_return_script(&[0x42]).unwrap(), vec![0x6a, 0x01, 0x42]);
    }

    #[test]
    fn op_return_len_75_direct_push() {
        let s = build_op_return_script(&[0xab; 75]).unwrap();
        assert_eq!(&s[..2], &[0x6a, 75]);
        assert_eq!(s.len(), 77);
    }

    #[test]
    fn op_return_len_76_pushdata1() {
        let s = build_op_return_script(&[0xab; 76]).unwrap();
        assert_eq!(&s[..3], &[0x6a, 0x4c, 76]);
        assert_eq!(s.len(), 79);
    }

    #[test]
    fn op_return_len_80_is_83_bytes() {
        let s = build_op_return_script(&[0xab; 80]).unwrap();
        assert_eq!(&s[..3], &[0x6a, 0x4c, 80]);
        assert_eq!(s.len(), OP_RETURN_MAX_SCRIPT_BYTES);
        assert_eq!(&s[3..], &[0xab; 80][..]);
    }

    #[test]
    fn op_return_len_81_rejected() {
        let err = build_op_return_script(&[0xab; 81]).unwrap_err();
        assert!(err.contains("81"));
    }

    #[test]
    fn seal_id_matches_python_reference() {
        // python: veritas_engine.generate_deterministic_seal_id(850000, "00000000000000000001a2b3c4d5e6f7", "A", "L3")
        let s = generate_deterministic_seal_id(850000, "00000000000000000001a2b3c4d5e6f7", "A", "L3");
        assert!(s.starts_with("0x"));
        assert_eq!(s.len(), 18);
        let mut hasher = Sha256::new();
        hasher.update(b"850000:00000000000000000001a2b3c4d5e6f7:A:L3");
        assert_eq!(&s[2..], &hex::encode(hasher.finalize())[..16]);
    }

    #[test]
    fn voice_power_matches_python_reference() {
        assert_eq!(calculate_voice_power(0, 0), 0.0);
        assert_eq!(calculate_voice_power(-100, -10), 0.0);
        let expected_age0 = (1.0f64 + 100_000_000.0).log2();
        assert!((calculate_voice_power(100_000_000, 0) - expected_age0).abs() < 1e-12);
        assert!((calculate_voice_power(100_000_000, -5) - expected_age0).abs() < 1e-12);
        let expected_10d = expected_age0 * (1.0 + 1440.0 / 144.0);
        assert!((calculate_voice_power(100_000_000, 1440) - expected_10d).abs() < 1e-9);
    }

    #[test]
    fn irreversibility_mass_matches_params_v1() {
        assert_eq!(compute_irreversibility_mass(0, 0, false, 0, 0), 0.0);
        let single = compute_irreversibility_mass(6, 0, false, 1000, 100_000);
        let expected = (6.0f64).ln_1p() + 0.25 * (1.0f64).ln_1p() + 1.50 * (1.0f64).ln_1p();
        assert!((single - expected).abs() < 1e-12);
        let dual = compute_irreversibility_mass(6, 6, true, 1000, 100_000);
        assert!(dual > single);
    }

    #[test]
    fn temporal_mass_matches_python_reference() {
        assert_eq!(calculate_temporal_mass(0.0, None), 0.0);
        let expected = (11.0f64.ln() / 10.0).tanh();
        assert!((calculate_temporal_mass(10.0, None) - expected).abs() < 1e-12);
        assert!((calculate_temporal_mass(10.0, Some(10.0)) - expected).abs() < 1e-12);
    }
}
