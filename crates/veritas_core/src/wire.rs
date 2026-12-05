use pyo3::prelude::*;
use pyo3::exceptions::PyValueError;
use blake2b_simd::Params;

const WIRE_MAGIC: &[u8] = b"veritas-msg-v1";
const WIRE_HEADER_BYTE_LEN: usize = 1; // 1B (ver:4 | type:4)
const WIRE_PREFIX_LEN: usize = 4;      // 4B LE length
const WIRE_CHECKSUM_LEN: usize = 4;
const WIRE_MAX_LEN: usize = 65536;

/// Oblicza 4-bajtową sumę kontrolną Blake2b-256 dla ramki Veritas
pub fn compute_wire_checksum(version: u8, msg_type: u8, payload: &[u8]) -> [u8; 4] {
    let header_byte = ((version & 0x0F) << 4) | (msg_type & 0x0F);
    let hash = Params::new()
        .hash_length(32)
        .personal(WIRE_MAGIC)
        .to_state()
        .update(&[header_byte])
        .update(payload)
        .finalize();
    let mut checksum = [0u8; 4];
    checksum.copy_from_slice(&hash.as_bytes()[..4]);
    checksum
}

/// Pakuje ramkę binarną protokołu P2P Veritas
pub fn pack_wire_frame(version: u8, msg_type: u8, payload: &[u8]) -> Result<Vec<u8>, String> {
    let payload_len = payload.len();
    let body_len = WIRE_HEADER_BYTE_LEN + payload_len + WIRE_CHECKSUM_LEN;
    let total_len = WIRE_PREFIX_LEN + body_len;
    if body_len > WIRE_MAX_LEN {
        return Err(format!("Rozmiar wiadomości ({} B) przekracza limit 64 KB", body_len));
    }

    let checksum = compute_wire_checksum(version, msg_type, payload);
    let mut frame = Vec::with_capacity(total_len);

    // 1. [4B LE length]: długość body (1B header + payload + 4B checksum)
    frame.extend_from_slice(&(body_len as u32).to_le_bytes());

    // 2. [1B nibble version:4 | type:4]
    let ver_type_byte = ((version & 0x0F) << 4) | (msg_type & 0x0F);
    frame.push(ver_type_byte);

    // 3. [Payload]
    frame.extend_from_slice(payload);

    // 4. [4B Checksum]
    frame.extend_from_slice(&checksum);

    Ok(frame)
}

/// Rozpakowuje ramkę binarną protokołu P2P Veritas z weryfikacją sumy kontrolnej
pub fn unpack_wire_frame(frame: &[u8]) -> Result<(u8, u8, Vec<u8>), String> {
    let total_len = frame.len();
    if total_len < WIRE_PREFIX_LEN + WIRE_HEADER_BYTE_LEN + WIRE_CHECKSUM_LEN {
        return Err("Ramka jest za krótka".into());
    }

    let declared_body_len = u32::from_le_bytes([frame[0], frame[1], frame[2], frame[3]]) as usize;
    if declared_body_len + WIRE_PREFIX_LEN != total_len {
        return Err(format!("Niezgodność deklarowanej długości: {} + 4 != {}", declared_body_len, total_len));
    }

    let ver_type_byte = frame[4];
    let version = (ver_type_byte >> 4) & 0x0F;
    let msg_type = ver_type_byte & 0x0F;

    let payload_end = total_len - WIRE_CHECKSUM_LEN;
    let payload = &frame[WIRE_PREFIX_LEN + WIRE_HEADER_BYTE_LEN..payload_end];
    let expected_checksum = &frame[payload_end..total_len];

    let computed_checksum = compute_wire_checksum(version, msg_type, payload);
    if computed_checksum != expected_checksum {
        return Err("Błędna suma kontrolna Blake2b-256 ramki P2P".into());
    }

    Ok((version, msg_type, payload.to_vec()))
}

use pyo3::types::PyBytes;

// ─── Eksport PyO3 ───────────────────────────────────────────────────────────

#[pyfunction]
pub fn py_pack_wire_frame<'py>(py: Python<'py>, version: u8, msg_type: u8, payload: &[u8]) -> PyResult<&'py PyBytes> {
    let frame = pack_wire_frame(version, msg_type, payload).map_err(|e| PyValueError::new_err(e))?;
    Ok(PyBytes::new(py, &frame))
}

#[pyfunction]
pub fn py_unpack_wire_frame<'py>(py: Python<'py>, frame: &[u8]) -> PyResult<(u8, u8, &'py PyBytes)> {
    let (version, msg_type, payload) = unpack_wire_frame(frame).map_err(|e| PyValueError::new_err(e))?;
    Ok((version, msg_type, PyBytes::new(py, &payload)))
}

#[pyfunction]
pub fn py_compute_wire_checksum<'py>(py: Python<'py>, version: u8, msg_type: u8, payload: &[u8]) -> &'py PyBytes {
    let checksum = compute_wire_checksum(version, msg_type, payload);
    PyBytes::new(py, &checksum)
}
