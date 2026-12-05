use pyo3::prelude::*;
use sha2::{Sha256, Digest};

pub fn compute_sha256(data: &[u8]) -> Vec<u8> {
    let mut hasher = Sha256::new();
    hasher.update(data);
    hasher.finalize().to_vec()
}

pub fn compute_merkle_root(leaf: &[u8], branch: &[(&str, &[u8])]) -> Vec<u8> {
    let mut current = leaf.to_vec();
    for &(direction, sibling) in branch {
        let mut hasher = Sha256::new();
        if direction == "left" {
            hasher.update(sibling);
            hasher.update(&current);
        } else {
            hasher.update(&current);
            hasher.update(sibling);
        }
        current = hasher.finalize().to_vec();
    }
    current
}

/// Minimalne kodowanie DER INTEGER (X.690 §8.3) dla wartości nieujemnej:
/// bez wiodących 0x00, z dopisanym 0x00 gdy najstarszy bit jest ustawiony.
pub fn der_unsigned_integer_content(n: u64) -> Vec<u8> {
    let be = n.to_be_bytes();
    let first = be.iter().position(|&b| b != 0).unwrap_or(be.len() - 1);
    let mut out = Vec::with_capacity(9);
    if be[first] & 0x80 != 0 {
        out.push(0x00);
    }
    out.extend_from_slice(&be[first..]);
    out
}

pub fn create_rfc3161_request(imprint: &[u8], nonce: Option<u64>) -> Vec<u8> {
    // Basic ASN.1 DER TimeStampReq sequence
    let mut req = Vec::new();
    // Sequence tag
    req.push(0x30); // SEQUENCE

    let mut body = Vec::new();
    // Version = 1 (INTEGER 1)
    body.extend_from_slice(&[0x02, 0x01, 0x01]);

    // MessageImprint SEQUENCE
    let mut msg_imprint = Vec::new();
    // AlgorithmIdentifier SHA-256 (2.16.840.1.101.3.4.2.1)
    msg_imprint.extend_from_slice(&[
        0x30, 0x0d,
        0x06, 0x09, 0x60, 0x86, 0x48, 0x01, 0x65, 0x03, 0x04, 0x02, 0x01,
        0x05, 0x00,
    ]);
    // Hashed message OCTET STRING
    msg_imprint.push(0x04);
    msg_imprint.push(imprint.len() as u8);
    msg_imprint.extend_from_slice(imprint);

    body.push(0x30);
    body.push(msg_imprint.len() as u8);
    body.extend_from_slice(&msg_imprint);

    // Nonce if present
    if let Some(n) = nonce {
        let nonce_bytes = der_unsigned_integer_content(n);
        body.push(0x02); // INTEGER
        body.push(nonce_bytes.len() as u8);
        body.extend_from_slice(&nonce_bytes);
    }

    // CertReq = TRUE
    body.extend_from_slice(&[0x01, 0x01, 0xff]);

    req.push(body.len() as u8);
    req.extend_from_slice(&body);
    req
}

#[pyfunction]
#[pyo3(name = "compute_sha256")]
pub fn py_compute_sha256(data: Vec<u8>) -> String {
    let hash = compute_sha256(&data);
    hex::encode(hash)
}

#[pyfunction]
#[pyo3(name = "create_rfc3161_request")]
pub fn py_create_rfc3161_request(imprint: Vec<u8>, nonce: Option<u64>) -> Vec<u8> {
    create_rfc3161_request(&imprint, nonce)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn der_integer_is_minimal_and_positive() {
        assert_eq!(der_unsigned_integer_content(0), vec![0x00]);
        assert_eq!(der_unsigned_integer_content(1), vec![0x01]);
        assert_eq!(der_unsigned_integer_content(0x7f), vec![0x7f]);
        assert_eq!(der_unsigned_integer_content(0x80), vec![0x00, 0x80]);
        assert_eq!(der_unsigned_integer_content(0x0100), vec![0x01, 0x00]);
        assert_eq!(
            der_unsigned_integer_content(u64::MAX),
            vec![0x00, 0xff, 0xff, 0xff, 0xff, 0xff, 0xff, 0xff, 0xff]
        );
    }

    #[test]
    fn rfc3161_request_nonce_encoding() {
        let req = create_rfc3161_request(&[0u8; 32], Some(0x8000_0000_0000_0000));
        let tail = &req[req.len() - 3 - 11..req.len() - 3];
        assert_eq!(tail, &[0x02, 0x09, 0x00, 0x80, 0, 0, 0, 0, 0, 0, 0]);
        assert_eq!(req[1] as usize, req.len() - 2);
    }
}
