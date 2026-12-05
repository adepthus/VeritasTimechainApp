use pyo3::prelude::*;
use pyo3::exceptions::PyValueError;
use pyo3::types::{PyByteArray, PyBytes};

/// Wektorowy algorytm alpha-blending dla nakładania znaku wodnego i pieczęci
/// Wykorzystuje szybką arytmetykę całkowitoliczbową (auto-wektoryzacja SIMD AVX2/NEON)
pub fn alpha_blend_buffers(base: &mut [u8], overlay: &[u8], opacity: f64) -> Result<(), String> {
    if base.len() != overlay.len() {
        return Err(format!("Niezgodność rozmiarów buforów: {} != {}", base.len(), overlay.len()));
    }

    let global_alpha_256 = (opacity.clamp(0.0, 1.0) * 256.0) as u32;
    if global_alpha_256 == 0 {
        return Ok(());
    }

    let chunks = base.len() / 4;

    for i in 0..chunks {
        let idx = i * 4;
        let ov_a_raw = overlay[idx + 3] as u32;
        if ov_a_raw == 0 {
            continue;
        }

        let ov_a = (ov_a_raw * global_alpha_256) >> 8;
        if ov_a == 0 {
            continue;
        }

        let inv_a = 255 - ov_a;
        for c in 0..3 {
            let b_val = base[idx + c] as u32;
            let o_val = overlay[idx + c] as u32;
            let blended = (b_val * inv_a + o_val * ov_a + 127) / 255;
            base[idx + c] = blended.min(255) as u8;
        }

        // Alpha wyjściowa
        let b_a = base[idx + 3] as u32;
        let out_a = b_a + ov_a - ((b_a * ov_a) / 255);
        base[idx + 3] = out_a.min(255) as u8;
    }
    Ok(())
}

// ─── Eksport PyO3 ───────────────────────────────────────────────────────────

#[pyfunction]
#[pyo3(signature = (base_bytes, overlay_bytes, opacity=1.0))]
pub fn py_simd_alpha_blend<'py>(
    py: Python<'py>,
    mut base_bytes: Vec<u8>,
    overlay_bytes: Vec<u8>,
    opacity: f64,
) -> PyResult<&'py PyBytes> {
    alpha_blend_buffers(&mut base_bytes, &overlay_bytes, opacity)
        .map_err(|e| PyValueError::new_err(e))?;
    Ok(PyBytes::new(py, &base_bytes))
}

#[pyfunction]
#[pyo3(signature = (base_bytearray, overlay_bytes, opacity=1.0))]
pub fn py_simd_alpha_blend_inplace(
    base_bytearray: &PyByteArray,
    overlay_bytes: &[u8],
    opacity: f64,
) -> PyResult<()> {
    let base_slice = unsafe { base_bytearray.as_bytes_mut() };
    alpha_blend_buffers(base_slice, overlay_bytes, opacity)
        .map_err(|e| PyValueError::new_err(e))?;
    Ok(())
}
