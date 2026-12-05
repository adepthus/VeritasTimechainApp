use pyo3::prelude::*;
use pyo3::exceptions::PyValueError;
use pyo3::types::{PyAny, PyByteArray, PyBytes};
use unicode_normalization::UnicodeNormalization;
use zeroize::{Zeroize, ZeroizeOnDrop, Zeroizing};
use sha2::{Sha256, Sha512};
use k256::schnorr::{Signature as SchnorrSignature, VerifyingKey as SchnorrVerifyingKey, SigningKey as SchnorrSigningKey};
use k256::{AffinePoint, ProjectivePoint, Scalar};
use k256::elliptic_curve::sec1::{ToEncodedPoint, FromEncodedPoint};
use k256::elliptic_curve::PrimeField;
use bip39::{Mnemonic, Language};

/// Bezpieczny bufor pamięci chroniony przed wyciekiem w RAM (zerowany przy usunięciu)
#[derive(Zeroize, ZeroizeOnDrop)]
pub struct SecureBytes {
    data: Vec<u8>,
}

impl SecureBytes {
    pub fn new(data: Vec<u8>) -> Self {
        Self { data }
    }

    pub fn as_slice(&self) -> &[u8] {
        &self.data
    }
}

/// Derywacja nasiona BIP-39 (2048 rund PBKDF2-HMAC-SHA512) z normalizacją NFKD
/// i zerowaniem buforów pośrednich (Zeroizing).
pub fn bip39_mnemonic_to_seed(mnemonic: &str, passphrase: &str) -> Zeroizing<Vec<u8>> {
    let collapsed = Zeroizing::new(
        mnemonic
            .split_whitespace()
            .collect::<Vec<_>>()
            .join(" ")
            .to_lowercase(),
    );
    let norm_mnemonic = Zeroizing::new(collapsed.nfkd().collect::<String>());
    let salt = Zeroizing::new(format!("mnemonic{}", passphrase).nfkd().collect::<String>());
    let mut seed = Zeroizing::new(vec![0u8; 64]);
    pbkdf2::pbkdf2_hmac::<Sha512>(norm_mnemonic.as_bytes(), salt.as_bytes(), 2048, &mut seed);
    seed
}

/// Natywne PBKDF2-HMAC-SHA256 (np. 600,000 iteracji NIST dla backupów)
pub fn pbkdf2_hmac_sha256(password: &[u8], salt: &[u8], iterations: u32, length: usize) -> Zeroizing<Vec<u8>> {
    let mut out = Zeroizing::new(vec![0u8; length]);
    pbkdf2::pbkdf2_hmac::<Sha256>(password, salt, iterations, &mut out);
    out
}

/// Walidacja mnemonika BIP-39 (sprawdza słowa i sumę kontrolną)
pub fn bip39_validate_mnemonic(mnemonic: &str) -> bool {
    Mnemonic::parse_in_normalized(Language::English, mnemonic).is_ok()
}

/// Generowanie nowego losowego mnemonika BIP-39 (12 lub 24 słowa) za pomocą kryptograficznego OsRng
pub fn bip39_generate_mnemonic(word_count: usize) -> Result<String, String> {
    let entropy_bytes = match word_count {
        12 => 16,
        15 => 20,
        18 => 24,
        21 => 28,
        24 => 32,
        _ => return Err(format!("Nieobsługiwana liczba słów BIP-39: {}", word_count)),
    };

    let mut entropy = Zeroizing::new(vec![0u8; entropy_bytes]);
    rand::RngCore::fill_bytes(&mut rand::rngs::OsRng, &mut entropy);

    let mnemonic = Mnemonic::from_entropy_in(Language::English, &entropy)
        .map_err(|e| format!("Błąd generowania mnemonika: {}", e))?;

    Ok(mnemonic.to_string())
}

/// Obliczenie klucza wyjściowego Taproot (BIP-341 Key Tweak): Q = P + tweak * G
pub fn taproot_tweak_pubkey(internal_pubkey_hex: &str, tweak_hex: &str) -> Result<(String, bool), String> {
    let p_bytes = hex::decode(internal_pubkey_hex).map_err(|e| format!("Błędny hex klucza publicznego: {}", e))?;
    let t_bytes = hex::decode(tweak_hex).map_err(|e| format!("Błędny hex tweaka: {}", e))?;

    if t_bytes.len() != 32 {
        return Err("Tweak musi mieć dokładnie 32 bajty".into());
    }

    // Jeśli klucz ma 32 bajty (x-only BIP-340), dodajemy prefix 0x02
    let full_p_bytes = if p_bytes.len() == 32 {
        let mut v = Vec::with_capacity(33);
        v.push(0x02);
        v.extend_from_slice(&p_bytes);
        v
    } else if p_bytes.len() == 33 {
        p_bytes
    } else {
        return Err("Klucz publiczny musi mieć 32 lub 33 bajty".into());
    };

    let encoded_p = k256::EncodedPoint::from_bytes(&full_p_bytes)
        .map_err(|e| format!("Błędny punkt krzywej secp256k1: {}", e))?;
    
    let affine_p = Option::<AffinePoint>::from(AffinePoint::from_encoded_point(&encoded_p))
        .ok_or_else(|| "Punkt nie leży na krzywej secp256k1".to_string())?;

    let scalar_t = Option::<Scalar>::from(Scalar::from_repr(*k256::FieldBytes::from_slice(&t_bytes)))
        .ok_or_else(|| "Tweak poza ciałem krzywej secp256k1".to_string())?;

    // Q = P + t * G
    let proj_q = ProjectivePoint::from(affine_p) + (ProjectivePoint::GENERATOR * scalar_t);
    let affine_q = proj_q.to_affine();
    let enc_q = affine_q.to_encoded_point(false);
    let q_x = enc_q.x().ok_or_else(|| "Brak współrzędnej X punktu Q".to_string())?;
    let q_y = enc_q.y().ok_or_else(|| "Brak współrzędnej Y punktu Q".to_string())?;

    let is_odd = (q_y[31] & 1) == 1;
    let x_only_hex = hex::encode(q_x);

    Ok((x_only_hex, is_odd))
}

/// BIP-340 Schnorr nad `msg_bytes` dokładnie tak, jak podano (bez dodatkowego SHA-256),
/// zgodnie z libsecp256k1 / embit `schnorr_sign(msg_hash)`. Wywołujący (signature_utils.py)
/// przekazuje 32-bajtowy SHA-256(message).
pub fn schnorr_sign_with_aux(privkey_bytes: &[u8], msg_bytes: &[u8], aux_rand: &[u8; 32]) -> Result<Vec<u8>, String> {
    if privkey_bytes.len() != 32 {
        return Err(format!("Klucz prywatny musi mieć 32 bajty, otrzymano {}", privkey_bytes.len()));
    }
    let signing_key = SchnorrSigningKey::from_bytes(privkey_bytes)
        .map_err(|e| format!("Błąd klucza prywatnego Schnorr: {}", e))?;
    let sig: SchnorrSignature = signing_key
        .sign_raw(msg_bytes, aux_rand)
        .map_err(|e| format!("Błąd podpisu Schnorr: {}", e))?;
    Ok(sig.to_bytes().to_vec())
}

/// Podpisanie wiadomości za pomocą BIP-340 Schnorr (32B klucz prywatny, 64B sygnatura).
/// aux_rand losowany z OS RNG (zalecenie BIP-340).
pub fn schnorr_sign(privkey_bytes: &[u8], msg_bytes: &[u8]) -> Result<Vec<u8>, String> {
    let mut aux_rand = [0u8; 32];
    rand::RngCore::fill_bytes(&mut rand::rngs::OsRng, &mut aux_rand);
    let out = schnorr_sign_with_aux(privkey_bytes, msg_bytes, &aux_rand);
    aux_rand.zeroize();
    out
}

/// Weryfikacja sygnatury BIP-340 Schnorr nad `msg_bytes` bez dodatkowego haszowania.
pub fn schnorr_verify(pubkey_bytes: &[u8], msg_bytes: &[u8], sig_bytes: &[u8]) -> bool {
    if (pubkey_bytes.len() != 32 && pubkey_bytes.len() != 33) || sig_bytes.len() != 64 {
        return false;
    }
    let xonly_bytes = if pubkey_bytes.len() == 33 {
        if pubkey_bytes[0] != 0x02 && pubkey_bytes[0] != 0x03 {
            return false;
        }
        &pubkey_bytes[1..]
    } else {
        pubkey_bytes
    };
    let vk = match SchnorrVerifyingKey::from_bytes(xonly_bytes) {
        Ok(k) => k,
        Err(_) => return false,
    };
    let sig = match SchnorrSignature::try_from(sig_bytes) {
        Ok(s) => s,
        Err(_) => return false,
    };
    vk.verify_raw(msg_bytes, &sig).is_ok()
}

/// Wsadowa weryfikacja podpisów BIP-340 Schnorr
pub fn batch_verify_schnorr(messages_hex: &[String], pubkeys_hex: &[String], signatures_hex: &[String]) -> bool {
    if messages_hex.len() != pubkeys_hex.len() || messages_hex.len() != signatures_hex.len() {
        return false;
    }

    for i in 0..messages_hex.len() {
        let msg_bytes = match hex::decode(&messages_hex[i]) {
            Ok(b) => b,
            Err(_) => return false,
        };
        let pk_bytes = match hex::decode(&pubkeys_hex[i]) {
            Ok(b) => b,
            Err(_) => return false,
        };
        let sig_bytes = match hex::decode(&signatures_hex[i]) {
            Ok(b) => b,
            Err(_) => return false,
        };

        if !schnorr_verify(&pk_bytes, &msg_bytes, &sig_bytes) {
            return false;
        }
    }
    true
}

// ─── Eksport PyO3 ───────────────────────────────────────────────────────────

#[pyfunction]
#[pyo3(signature = (mnemonic, passphrase=""))]
pub fn py_bip39_mnemonic_to_seed<'py>(py: Python<'py>, mnemonic: &str, passphrase: &str) -> &'py PyBytes {
    let seed = bip39_mnemonic_to_seed(mnemonic, passphrase);
    PyBytes::new(py, &seed)
}

#[pyfunction]
#[pyo3(signature = (password, salt, iterations=600_000, length=32))]
pub fn py_pbkdf2_hmac_sha256<'py>(
    py: Python<'py>,
    password: &str,
    salt: &[u8],
    iterations: u32,
    length: usize,
) -> &'py PyBytes {
    let key = pbkdf2_hmac_sha256(password.as_bytes(), salt, iterations, length);
    PyBytes::new(py, &key)
}

#[pyfunction]
pub fn py_bip39_validate_mnemonic(mnemonic: &str) -> bool {
    bip39_validate_mnemonic(mnemonic)
}

#[pyfunction]
#[pyo3(signature = (word_count=12))]
pub fn py_bip39_generate_mnemonic(word_count: usize) -> PyResult<String> {
    bip39_generate_mnemonic(word_count).map_err(|e| PyValueError::new_err(e))
}

#[pyfunction]
pub fn py_taproot_tweak_pubkey(internal_pubkey_hex: &str, tweak_hex: &str) -> PyResult<(String, bool)> {
    taproot_tweak_pubkey(internal_pubkey_hex, tweak_hex).map_err(|e| PyValueError::new_err(e))
}

#[pyfunction]
pub fn py_sign_schnorr<'py>(
    py: Python<'py>,
    privkey_bytes: &[u8],
    msg_bytes: &[u8],
) -> PyResult<&'py pyo3::types::PyBytes> {
    let sig = schnorr_sign(privkey_bytes, msg_bytes)
        .map_err(|e| PyValueError::new_err(e))?;
    Ok(pyo3::types::PyBytes::new(py, &sig))
}

#[pyfunction]
pub fn py_verify_schnorr(
    pubkey_bytes: &[u8],
    msg_bytes: &[u8],
    sig_bytes: &[u8],
) -> bool {
    schnorr_verify(pubkey_bytes, msg_bytes, sig_bytes)
}

#[pyfunction]
pub fn py_batch_verify_schnorr(messages_hex: Vec<String>, pubkeys_hex: Vec<String>, signatures_hex: Vec<String>) -> bool {
    batch_verify_schnorr(&messages_hex, &pubkeys_hex, &signatures_hex)
}

#[pyfunction]
pub fn py_secure_wipe_memory(_py: Python<'_>, py_obj: &PyAny) -> PyResult<bool> {
    // Bezpieczne zerowanie w pamięci RAM bezpośrednio na buforze PyByteArray
    if let Ok(bytearray) = py_obj.downcast::<PyByteArray>() {
        let slice = unsafe { bytearray.as_bytes_mut() };
        slice.zeroize();
        Ok(true)
    } else {
        Ok(false)
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn h(s: &str) -> Vec<u8> {
        hex::decode(s).unwrap()
    }

    // Oficjalne wektory BIP-340 (bip-0340/test-vectors.csv, indeksy 0-3): sk, pk, aux, msg, sig
    const SIGN_VECTORS: [(&str, &str, &str, &str, &str); 4] = [
        (
            "0000000000000000000000000000000000000000000000000000000000000003",
            "F9308A019258C31049344F85F89D5229B531C845836F99B08601F113BCE036F9",
            "0000000000000000000000000000000000000000000000000000000000000000",
            "0000000000000000000000000000000000000000000000000000000000000000",
            "E907831F80848D1069A5371B402410364BDF1C5F8307B0084C55F1CE2DCA821525F66A4A85EA8B71E482A74F382D2CE5EBEEE8FDB2172F477DF4900D310536C0",
        ),
        (
            "B7E151628AED2A6ABF7158809CF4F3C762E7160F38B4DA56A784D9045190CFEF",
            "DFF1D77F2A671C5F36183726DB2341BE58FEAE1DA2DECED843240F7B502BA659",
            "0000000000000000000000000000000000000000000000000000000000000001",
            "243F6A8885A308D313198A2E03707344A4093822299F31D0082EFA98EC4E6C89",
            "6896BD60EEAE296DB48A229FF71DFE071BDE413E6D43F917DC8DCF8C78DE33418906D11AC976ABCCB20B091292BFF4EA897EFCB639EA871CFA95F6DE339E4B0A",
        ),
        (
            "C90FDAA22168C234C4C6628B80DC1CD129024E088A67CC74020BBEA63B14E5C9",
            "DD308AFEC5777E13121FA72B9CC1B7CC0139715309B086C960E18FD969774EB8",
            "C87AA53824B4D7AE2EB035A2B5BBBCCC080E76CDC6D1692C4B0B62D798E6D906",
            "7E2D58D8B3BCDF1ABADEC7829054F90DDA9805AAB56C77333024B9D0A508B75C",
            "5831AAEED7B44BB74E5EAB94BA9D4294C49BCF2A60728D8B4C200F50DD313C1BAB745879A5AD954A72C45A91C3A51D3C7ADEA98D82F8481E0E1E03674A6F3FB7",
        ),
        (
            "0B432B2677937381AEF05BB02A66ECD012773062CF3FA2549E44F58ED2401710",
            "25D1DFF95105F5253C4022F628A996AD3A0D95FBF21D468A1B33F8C160D8F517",
            "FFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFF",
            "FFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFF",
            "7EB0509757E246F19449885651611CB965ECC1A187DD51B64FDA1EDC9637D5EC97582B9CB13DB3933705B32BA982AF5AF25FD78881EBB32771FC5922EFC66EA3",
        ),
    ];

    #[test]
    fn bip340_official_sign_vectors() {
        for (sk, pk, aux, msg, sig) in SIGN_VECTORS.iter() {
            let aux: [u8; 32] = h(aux).try_into().unwrap();
            let got = schnorr_sign_with_aux(&h(sk), &h(msg), &aux).unwrap();
            assert_eq!(hex::encode_upper(&got), *sig);
            assert!(schnorr_verify(&h(pk), &h(msg), &got));
        }
    }

    #[test]
    fn bip340_official_verify_only_vectors() {
        // wektor 4: poprawny podpis (r z wiodącymi zerami)
        assert!(schnorr_verify(
            &h("D69C3509BB99E412E68B0FE8544E72837DFA30746D8BE2AA65975F29D22DC7B9"),
            &h("4DF3C3F68FCC83B27E9D42C90431A72499F17875C81A599B566C9889B9696703"),
            &h("00000000000000000000003B78CE563F89A0ED9414F5AA28AD0D96D6795F9C6376AFB1548AF603B3EB45C9F8207DEE1060CB71C04E80F593060B07D28308D7F4"),
        ));
        // wektor 5: klucz publiczny spoza krzywej
        assert!(!schnorr_verify(
            &h("EEFDEA4CDB677750A420FEE807EACF21EB9898AE79B9768766E4FAA04A2D4A34"),
            &h("243F6A8885A308D313198A2E03707344A4093822299F31D0082EFA98EC4E6C89"),
            &h("6CFF5C3BA86C69EA4B7376F31A9BCB4F74C1976089B2D9963DA2E5543E17776969E89B4C5564D00349106B8497785DD7D1D713A8AE82B32FA79D5F7FC407D39B"),
        ));
    }

    #[test]
    fn schnorr_does_not_rehash_digest() {
        let (sk, pk, _aux, msg, sig) = SIGN_VECTORS[1];
        let random_aux_sig = schnorr_sign(&h(sk), &h(msg)).unwrap();
        assert!(schnorr_verify(&h(pk), &h(msg), &random_aux_sig));
        let mut tampered = h(msg);
        tampered[0] ^= 1;
        assert!(!schnorr_verify(&h(pk), &tampered, &h(sig)));
    }

    #[test]
    fn schnorr_verify_checks_compressed_prefix_33b() {
        let (_sk, pk, _aux, msg, sig) = SIGN_VECTORS[1];
        let pk32 = h(pk);
        let mut valid_02 = vec![0x02];
        valid_02.extend_from_slice(&pk32);
        let mut valid_03 = vec![0x03];
        valid_03.extend_from_slice(&pk32);
        let mut bad_04 = vec![0x04];
        bad_04.extend_from_slice(&pk32);
        let mut bad_00 = vec![0x00];
        bad_00.extend_from_slice(&pk32);

        assert!(schnorr_verify(&valid_02, &h(msg), &h(sig)));
        assert!(schnorr_verify(&valid_03, &h(msg), &h(sig)));
        assert!(!schnorr_verify(&bad_04, &h(msg), &h(sig)));
        assert!(!schnorr_verify(&bad_00, &h(msg), &h(sig)));
    }

    #[test]
    fn bip39_nfkd_and_whitespace_normalization_parity() {
        let canonical = "abandon abandon abandon abandon abandon abandon abandon abandon abandon abandon abandon about";
        let messy = "  ABANDON   Abandon\tabandon abandon abandon abandon abandon abandon abandon abandon abandon about  ";
        // Precomposed 'é' (U+00E9) vs decomposed 'e' + U+0301 in passphrase
        let s1 = bip39_mnemonic_to_seed(canonical, "caf\u{00E9}");
        let s2 = bip39_mnemonic_to_seed(messy, "cafe\u{0301}");
        assert_eq!(*s1, *s2);
    }
}
