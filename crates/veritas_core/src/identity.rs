use pyo3::prelude::*;
use aes_gcm::{
    aead::{Aead, KeyInit, Payload},
    Aes256Gcm, Nonce,
};
use rand::rngs::OsRng;
use rand::RngCore;
use sha2::{Sha256, Sha512, Digest};
use pbkdf2::pbkdf2_hmac;
use zeroize::{Zeroize, ZeroizeOnDrop, Zeroizing};

#[derive(Zeroize, ZeroizeOnDrop)]
pub struct SafeKey([u8; 32]);

impl SafeKey {
    pub fn new(key: [u8; 32]) -> Self {
        Self(key)
    }
    pub fn as_slice(&self) -> &[u8; 32] {
        &self.0
    }
}

/// Kanoniczna derywacja klucza P2P AES-256-GCM (parytet z `identity_engine.py`):
/// SHA-512(b"VERITAS_P2P_AESGCM_V2" || shared_secret)[:32].
pub fn derive_p2p_key(shared_secret: &[u8]) -> [u8; 32] {
    let mut hasher = Sha512::new();
    hasher.update(b"VERITAS_P2P_AESGCM_V2");
    hasher.update(shared_secret);
    let mut res = hasher.finalize();
    let mut key = [0u8; 32];
    key.copy_from_slice(&res[..32]);
    res.zeroize();
    key
}

/// LEGACY (tylko odczyt): wcześniejszy KDF P2P z Rust v21.1 (`SHA-256("Veritas-P2P-Channel-V1" || shared)`).
fn derive_p2p_key_v1_legacy(shared_secret: &[u8]) -> [u8; 32] {
    let mut hasher = Sha256::new();
    hasher.update(b"Veritas-P2P-Channel-V1");
    hasher.update(shared_secret);
    let mut res = hasher.finalize();
    let mut key = [0u8; 32];
    key.copy_from_slice(&res);
    res.zeroize();
    key
}

pub const BACKUP_KDF_ITERATIONS_V1_LEGACY: u32 = 100_000;
pub const BACKUP_KDF_ITERATIONS_V2: u32 = 600_000;
pub const BACKUP_V2_PREFIX: &str = "v2:";
pub const BACKUP_MAGIC_HEADER_V2: &[u8] = b"VERITAS_BACKUP_V2";

pub fn encrypt_p2p(payload: &[u8], shared_secret: &[u8]) -> Result<String, String> {
    let mut key_bytes = derive_p2p_key(shared_secret);
    let key = SafeKey::new(key_bytes);
    key_bytes.zeroize();

    let cipher = Aes256Gcm::new_from_slice(key.as_slice())
        .map_err(|e| format!("Cipher init error: {}", e))?;

    let mut nonce_bytes = [0u8; 12];
    OsRng.fill_bytes(&mut nonce_bytes);
    let nonce = Nonce::from_slice(&nonce_bytes);

    let ciphertext = cipher
        .encrypt(nonce, payload)
        .map_err(|e| format!("Encryption error: {}", e))?;

    let mut combined = Vec::with_capacity(12 + ciphertext.len());
    combined.extend_from_slice(&nonce_bytes);
    combined.extend_from_slice(&ciphertext);

    Ok(hex::encode(combined))
}

pub fn decrypt_p2p(hex_data: &str, shared_secret: &[u8]) -> Result<Zeroizing<Vec<u8>>, String> {
    let raw = hex::decode(hex_data).map_err(|e| format!("Hex decode error: {}", e))?;
    if raw.len() < 12 + 16 {
        return Err("Payload too short".to_string());
    }

    let nonce_bytes = &raw[..12];
    let ciphertext = &raw[12..];
    let nonce = Nonce::from_slice(nonce_bytes);

    // 1. Kanoniczny klucz V2 (parytet z Python identity_engine.py)
    let mut key_bytes = derive_p2p_key(shared_secret);
    let key = SafeKey::new(key_bytes);
    key_bytes.zeroize();

    let cipher = Aes256Gcm::new_from_slice(key.as_slice())
        .map_err(|e| format!("Cipher init error: {}", e))?;
    if let Ok(decrypted) = cipher.decrypt(nonce, ciphertext) {
        return Ok(Zeroizing::new(decrypted));
    }

    // 2. Fallback read-only dla historycznego KDF z Rust v21.1
    let mut legacy_key_bytes = derive_p2p_key_v1_legacy(shared_secret);
    let legacy_key = SafeKey::new(legacy_key_bytes);
    legacy_key_bytes.zeroize();

    let legacy_cipher = Aes256Gcm::new_from_slice(legacy_key.as_slice())
        .map_err(|e| format!("Cipher init error: {}", e))?;
    let decrypted = legacy_cipher
        .decrypt(nonce, ciphertext)
        .map_err(|_| "Decryption failed or invalid authentication tag".to_string())?;

    Ok(Zeroizing::new(decrypted))
}

/// Kanoniczny KDF backupu V2 (parytet z `identity_engine.py`): PBKDF2-HMAC-SHA256.
pub fn derive_password_key_sha256(password: &str, salt: &[u8], iterations: u32) -> [u8; 32] {
    let mut key = [0u8; 32];
    pbkdf2_hmac::<Sha256>(password.as_bytes(), salt, iterations, &mut key);
    key
}

/// LEGACY KDF backupu (tylko odczyt historycznych backupów Rust SHA-512).
pub fn derive_password_key(password: &str, salt: &[u8], iterations: u32) -> [u8; 32] {
    let mut key = [0u8; 32];
    pbkdf2_hmac::<Sha512>(password.as_bytes(), salt, iterations, &mut key);
    key
}

/// Kanoniczny binarny format backupu V2 (identyczny z `identity_engine.py`):
/// `b"VERITAS_BACKUP_V2" (17 B) || salt (16 B) || nonce (12 B) || AES-256-GCM(pt, aad=MAGIC||salt)`
/// z kluczem PBKDF2-HMAC-SHA256 (600,000 iteracji).
pub fn encrypt_backup_bytes(payload: &[u8], password: &str) -> Result<Vec<u8>, String> {
    let mut salt = [0u8; 16];
    OsRng.fill_bytes(&mut salt);

    let mut key_bytes = derive_password_key_sha256(password, &salt, BACKUP_KDF_ITERATIONS_V2);
    let key = SafeKey::new(key_bytes);
    key_bytes.zeroize();

    let cipher = Aes256Gcm::new_from_slice(key.as_slice())
        .map_err(|e| format!("Cipher error: {}", e))?;

    let mut nonce_bytes = [0u8; 12];
    OsRng.fill_bytes(&mut nonce_bytes);
    let nonce = Nonce::from_slice(&nonce_bytes);

    let mut aad = Vec::with_capacity(BACKUP_MAGIC_HEADER_V2.len() + salt.len());
    aad.extend_from_slice(BACKUP_MAGIC_HEADER_V2);
    aad.extend_from_slice(&salt);

    let ciphertext = cipher
        .encrypt(nonce, Payload { msg: payload, aad: &aad })
        .map_err(|e| format!("Backup encrypt error: {}", e))?;

    let mut combined = Vec::with_capacity(BACKUP_MAGIC_HEADER_V2.len() + 16 + 12 + ciphertext.len());
    combined.extend_from_slice(BACKUP_MAGIC_HEADER_V2);
    combined.extend_from_slice(&salt);
    combined.extend_from_slice(&nonce_bytes);
    combined.extend_from_slice(&ciphertext);

    Ok(combined)
}

/// Deszyfruje kanoniczny binarny backup V2 (`VERITAS_BACKUP_V2 || salt || nonce || ct+tag`).
pub fn decrypt_backup_bytes(raw: &[u8], password: &str) -> Result<Zeroizing<Vec<u8>>, String> {
    let hlen = BACKUP_MAGIC_HEADER_V2.len();
    if !raw.starts_with(BACKUP_MAGIC_HEADER_V2) {
        return Err("Missing VERITAS_BACKUP_V2 magic header".to_string());
    }
    if raw.len() < hlen + 16 + 12 + 16 {
        return Err("Backup payload too short".to_string());
    }

    let salt = &raw[hlen..hlen + 16];
    let nonce_bytes = &raw[hlen + 16..hlen + 28];
    let ciphertext = &raw[hlen + 28..];

    let mut key_bytes = derive_password_key_sha256(password, salt, BACKUP_KDF_ITERATIONS_V2);
    let key = SafeKey::new(key_bytes);
    key_bytes.zeroize();

    let cipher = Aes256Gcm::new_from_slice(key.as_slice())
        .map_err(|e| format!("Cipher error: {}", e))?;
    let nonce = Nonce::from_slice(nonce_bytes);

    let mut aad = Vec::with_capacity(hlen + salt.len());
    aad.extend_from_slice(BACKUP_MAGIC_HEADER_V2);
    aad.extend_from_slice(salt);

    let decrypted = cipher
        .decrypt(nonce, Payload { msg: ciphertext, aad: &aad })
        .map_err(|_| "Backup decryption failed (wrong password or corrupt data)".to_string())?;

    Ok(Zeroizing::new(decrypted))
}

#[cfg(test)]
fn encrypt_backup_legacy_sha512_with_iterations(payload: &[u8], password: &str, iterations: u32) -> Result<String, String> {
    let mut salt = [0u8; 16];
    OsRng.fill_bytes(&mut salt);

    let mut key_bytes = derive_password_key(password, &salt, iterations);
    let key = SafeKey::new(key_bytes);
    key_bytes.zeroize();

    let cipher = Aes256Gcm::new_from_slice(key.as_slice())
        .map_err(|e| format!("Cipher error: {}", e))?;

    let mut nonce_bytes = [0u8; 12];
    OsRng.fill_bytes(&mut nonce_bytes);
    let nonce = Nonce::from_slice(&nonce_bytes);

    let ciphertext = cipher
        .encrypt(nonce, payload)
        .map_err(|e| format!("Backup encrypt error: {}", e))?;

    let mut combined = Vec::with_capacity(16 + 12 + ciphertext.len());
    combined.extend_from_slice(&salt);
    combined.extend_from_slice(&nonce_bytes);
    combined.extend_from_slice(&ciphertext);

    Ok(hex::encode(combined))
}

/// Encrypt backup using canonical V2 format (`v2:<hex(VERITAS_BACKUP_V2 || salt || nonce || ct+tag)>`)
/// with 600,000 PBKDF2-HMAC-SHA256 iterations and AAD `b"VERITAS_BACKUP_V2" || salt`.
pub fn encrypt_backup(payload: &[u8], password: &str) -> Result<String, String> {
    let raw = encrypt_backup_bytes(payload, password)?;
    Ok(format!("{}{}", BACKUP_V2_PREFIX, hex::encode(raw)))
}

/// Decrypt backup supporting:
/// 1. Canonical V2 (`VERITAS_BACKUP_V2` magic + 600k PBKDF2-HMAC-SHA256 + AAD, with or without `v2:` prefix)
/// 2. Legacy Rust `v2:` (600k PBKDF2-HMAC-SHA512, no AAD)
/// 3. Legacy Rust unprefixed v1 (100k PBKDF2-HMAC-SHA512, no AAD)
pub fn decrypt_backup(encoded: &str, password: &str) -> Result<Zeroizing<Vec<u8>>, String> {
    let (hex_data, has_v2_prefix) = if let Some(rest) = encoded.strip_prefix(BACKUP_V2_PREFIX) {
        (rest, true)
    } else {
        (encoded, false)
    };

    let raw = hex::decode(hex_data).map_err(|e| format!("Hex decode error: {}", e))?;

    // 1. Kanoniczny format V2 (z nagłówkiem VERITAS_BACKUP_V2 — 100% parytet z Python identity_engine.py)
    if raw.starts_with(BACKUP_MAGIC_HEADER_V2) {
        return decrypt_backup_bytes(&raw, password);
    }

    // 2/3. Legacy Rust SHA-512 (v2: 600k lub nieprefiksowane v1: 100k)
    let iterations = if has_v2_prefix {
        BACKUP_KDF_ITERATIONS_V2
    } else {
        BACKUP_KDF_ITERATIONS_V1_LEGACY
    };
    if raw.len() < 16 + 12 + 16 {
        return Err("Backup payload too short".to_string());
    }

    let salt = &raw[..16];
    let nonce_bytes = &raw[16..28];
    let ciphertext = &raw[28..];

    let mut key_bytes = derive_password_key(password, salt, iterations);
    let key = SafeKey::new(key_bytes);
    key_bytes.zeroize();

    let cipher = Aes256Gcm::new_from_slice(key.as_slice())
        .map_err(|e| format!("Cipher error: {}", e))?;
    let nonce = Nonce::from_slice(nonce_bytes);

    let decrypted = cipher
        .decrypt(nonce, ciphertext)
        .map_err(|_| "Backup decryption failed (wrong password or corrupt data)".to_string())?;

    Ok(Zeroizing::new(decrypted))
}

#[pyfunction]
#[pyo3(name = "encrypt_p2p_payload")]
pub fn py_encrypt_p2p_payload(payload: Vec<u8>, shared_secret: Vec<u8>) -> PyResult<String> {
    let payload = Zeroizing::new(payload);
    let shared_secret = Zeroizing::new(shared_secret);
    encrypt_p2p(&payload, &shared_secret)
        .map_err(|e| pyo3::exceptions::PyValueError::new_err(e))
}

#[pyfunction]
#[pyo3(name = "decrypt_p2p_payload")]
pub fn py_decrypt_p2p_payload<'py>(
    py: Python<'py>,
    hex_data: String,
    shared_secret: Vec<u8>,
) -> PyResult<&'py pyo3::types::PyBytes> {
    let shared_secret = Zeroizing::new(shared_secret);
    let pt = decrypt_p2p(&hex_data, &shared_secret)
        .map_err(|e| pyo3::exceptions::PyValueError::new_err(e))?;
    Ok(pyo3::types::PyBytes::new(py, &pt))
}

#[pyfunction]
#[pyo3(name = "encrypt_backup_payload")]
pub fn py_encrypt_backup_payload(payload: Vec<u8>, password: String) -> PyResult<String> {
    let payload = Zeroizing::new(payload);
    let password = Zeroizing::new(password);
    encrypt_backup(&payload, &password)
        .map_err(|e| pyo3::exceptions::PyValueError::new_err(e))
}

#[pyfunction]
#[pyo3(name = "decrypt_backup_payload")]
pub fn py_decrypt_backup_payload<'py>(
    py: Python<'py>,
    hex_data: String,
    password: String,
) -> PyResult<&'py pyo3::types::PyBytes> {
    let password = Zeroizing::new(password);
    let pt = decrypt_backup(&hex_data, &password)
        .map_err(|e| pyo3::exceptions::PyValueError::new_err(e))?;
    Ok(pyo3::types::PyBytes::new(py, &pt))
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn p2p_roundtrip_and_tamper_rejected() {
        let secret = b"shared-secret-32-bytes-demo-0001";
        let ct = encrypt_p2p(b"veritas-payload", secret).unwrap();
        let pt = decrypt_p2p(&ct, secret).unwrap();
        assert_eq!(&*pt, b"veritas-payload");
        assert!(decrypt_p2p(&ct, b"wrong-secret-32-bytes-demo-00002").is_err());

        // Weryfikacja parytetu KDF z Python identity_engine.py: SHA512("VERITAS_P2P_AESGCM_V2" || secret)[:32]
        let mut h = Sha512::new();
        h.update(b"VERITAS_P2P_AESGCM_V2");
        h.update(secret);
        let expected_key = &h.finalize()[..32];
        assert_eq!(&derive_p2p_key(secret)[..], expected_key);
    }

    #[test]
    fn backup_v2_600k_and_legacy_v1_100k_both_decrypt() {
        let msg = b"sovereign-backup-secret";
        let pw = "strong-test-passphrase";

        let v2 = encrypt_backup(msg, pw).unwrap();
        assert!(v2.starts_with(BACKUP_V2_PREFIX));
        let v2_raw = hex::decode(v2.strip_prefix(BACKUP_V2_PREFIX).unwrap()).unwrap();
        assert!(v2_raw.starts_with(BACKUP_MAGIC_HEADER_V2));
        assert_eq!(&*decrypt_backup(&v2, pw).unwrap(), msg);
        // Również bez prefiksu "v2:" (czysty hex z Python encrypt_backup_payload)
        assert_eq!(&*decrypt_backup(&hex::encode(&v2_raw), pw).unwrap(), msg);
        assert!(decrypt_backup(&v2, "wrong").is_err());

        // Legacy v2: SHA-512 (600k, bez AAD) pozostaje czytelny
        let v2_legacy_sha512 = format!(
            "{}{}",
            BACKUP_V2_PREFIX,
            encrypt_backup_legacy_sha512_with_iterations(msg, pw, BACKUP_KDF_ITERATIONS_V2).unwrap()
        );
        assert_eq!(&*decrypt_backup(&v2_legacy_sha512, pw).unwrap(), msg);

        // Legacy unprefixed v1 (100k iterations) remains readable for backward compatibility
        let v1_legacy = encrypt_backup_legacy_sha512_with_iterations(msg, pw, BACKUP_KDF_ITERATIONS_V1_LEGACY).unwrap();
        assert!(!v1_legacy.starts_with(BACKUP_V2_PREFIX));
        assert_eq!(&*decrypt_backup(&v1_legacy, pw).unwrap(), msg);
    }
}
