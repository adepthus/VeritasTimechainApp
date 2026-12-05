use pyo3::prelude::*;

pub mod entropy;
pub mod sound;
pub mod consensus;
pub mod identity;
pub mod ots;
pub mod dsp;
pub mod keystore;
pub mod wire;
pub mod imaging;

#[pymodule]
fn veritas_core(_py: Python<'_>, m: &PyModule) -> PyResult<()> {
    // Version info
    m.add("__version__", "21.6.0-rust")?;
    m.add("BACKEND", "Rust Native SIMD / Zeroize / Multi-Engine")?;

    // Entropy module
    m.add_class::<entropy::RustEntropyHarvester>()?;
    m.add_function(wrap_pyfunction!(entropy::py_hkdf_sha512, m)?)?;

    // Sound module (bazowy)
    m.add_function(wrap_pyfunction!(sound::py_apply_chime_compressor, m)?)?;
    m.add_function(wrap_pyfunction!(sound::py_apply_chime_envelope, m)?)?;
    m.add_function(wrap_pyfunction!(sound::py_synthesize_tone_pcm, m)?)?;

    // DSP module (synteza subtraktywna, filtry SVF, obwiednie ADSR, LFO, delay, real-time analiza FFT)
    m.add_function(wrap_pyfunction!(dsp::py_synthesize_subtractive, m)?)?;
    m.add_function(wrap_pyfunction!(dsp::py_synthesize_subtractive_pcm, m)?)?;
    m.add_function(wrap_pyfunction!(dsp::py_apply_state_variable_filter, m)?)?;
    m.add_function(wrap_pyfunction!(dsp::py_generate_adsr_envelope, m)?)?;
    m.add_function(wrap_pyfunction!(dsp::py_generate_lfo_signal, m)?)?;
    m.add_function(wrap_pyfunction!(dsp::py_apply_subtractive_synth_delay, m)?)?;
    m.add_function(wrap_pyfunction!(dsp::py_analyze_audio_frame, m)?)?;

    // Keystore & Memory Security (BIP-39, Zeroize, Taproot, Schnorr, PBKDF2)
    m.add_function(wrap_pyfunction!(keystore::py_bip39_mnemonic_to_seed, m)?)?;
    m.add_function(wrap_pyfunction!(keystore::py_bip39_validate_mnemonic, m)?)?;
    m.add_function(wrap_pyfunction!(keystore::py_bip39_generate_mnemonic, m)?)?;
    m.add_function(wrap_pyfunction!(keystore::py_taproot_tweak_pubkey, m)?)?;
    m.add_function(wrap_pyfunction!(keystore::py_sign_schnorr, m)?)?;
    m.add_function(wrap_pyfunction!(keystore::py_verify_schnorr, m)?)?;
    m.add_function(wrap_pyfunction!(keystore::py_batch_verify_schnorr, m)?)?;
    m.add_function(wrap_pyfunction!(keystore::py_secure_wipe_memory, m)?)?;
    m.add_function(wrap_pyfunction!(keystore::py_pbkdf2_hmac_sha256, m)?)?;

    // Wire protocol (P2P zero-copy packet framing + Blake2b checksum)
    m.add_function(wrap_pyfunction!(wire::py_pack_wire_frame, m)?)?;
    m.add_function(wrap_pyfunction!(wire::py_unpack_wire_frame, m)?)?;
    m.add_function(wrap_pyfunction!(wire::py_compute_wire_checksum, m)?)?;

    // Imaging (SIMD alpha-blending for watermarks and capture)
    m.add_function(wrap_pyfunction!(imaging::py_simd_alpha_blend, m)?)?;
    m.add_function(wrap_pyfunction!(imaging::py_simd_alpha_blend_inplace, m)?)?;

    // Consensus module
    m.add_function(wrap_pyfunction!(consensus::py_calculate_voice_power, m)?)?;
    m.add_function(wrap_pyfunction!(consensus::py_calculate_temporal_mass, m)?)?;
    m.add_function(wrap_pyfunction!(consensus::py_calculate_epistemic_mass, m)?)?;
    m.add_function(wrap_pyfunction!(consensus::py_compute_irreversibility_mass, m)?)?;
    m.add_function(wrap_pyfunction!(consensus::py_generate_deterministic_seal_id, m)?)?;
    m.add_function(wrap_pyfunction!(consensus::py_build_op_return_script, m)?)?;

    // Identity & Zeroize crypto module
    m.add_function(wrap_pyfunction!(identity::py_encrypt_p2p_payload, m)?)?;
    m.add_function(wrap_pyfunction!(identity::py_decrypt_p2p_payload, m)?)?;
    m.add_function(wrap_pyfunction!(identity::py_encrypt_backup_payload, m)?)?;
    m.add_function(wrap_pyfunction!(identity::py_decrypt_backup_payload, m)?)?;

    // OTS / RFC 3161
    m.add_function(wrap_pyfunction!(ots::py_compute_sha256, m)?)?;
    m.add_function(wrap_pyfunction!(ots::py_create_rfc3161_request, m)?)?;

    Ok(())
}
