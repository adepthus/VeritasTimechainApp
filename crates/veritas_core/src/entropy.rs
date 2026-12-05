use pyo3::prelude::*;
use sha2::{Sha512, Digest};
use hmac::{Hmac, Mac};
use std::time::Instant;

type HmacSha512 = Hmac<Sha512>;

pub fn hkdf_extract(salt: &[u8], ikm: &[u8]) -> Vec<u8> {
    let effective_salt = if salt.is_empty() {
        vec![0u8; 64]
    } else {
        salt.to_vec()
    };
    let mut mac = <HmacSha512 as Mac>::new_from_slice(&effective_salt).expect("HMAC can take key of any size");
    mac.update(ikm);
    mac.finalize().into_bytes().to_vec()
}

pub fn hkdf_expand(prk: &[u8], info: &[u8], length: usize) -> Vec<u8> {
    let mut okm = Vec::with_capacity(length);
    let mut t: Vec<u8> = Vec::new();
    let mut i: u8 = 1;

    while okm.len() < length {
        let mut mac = <HmacSha512 as Mac>::new_from_slice(prk).expect("HMAC can take key of any size");
        if !t.is_empty() {
            mac.update(&t);
        }
        mac.update(info);
        mac.update(&[i]);
        t = mac.finalize().into_bytes().to_vec();
        okm.extend_from_slice(&t);
        i += 1;
    }
    okm.truncate(length);
    okm
}

pub fn hkdf_sha512(ikm: &[u8], length: usize, salt: &[u8], info: &[u8]) -> Vec<u8> {
    let prk = hkdf_extract(salt, ikm);
    hkdf_expand(&prk, info, length)
}

#[pyclass]
pub struct RustEntropyHarvester {
    raw_pool: Vec<u8>,
    pub mouse_event_count: u32,
    pub keystroke_event_count: u32,
    pub dice_rolls: Vec<u8>,
    last_mouse_pos: Option<(i32, i32)>,
    start_time: Instant,
    last_mouse_time_ns: Option<u128>,
    last_key_time_ns: Option<u128>,
}

#[pymethods]
impl RustEntropyHarvester {
    #[new]
    pub fn new() -> Self {
        Self {
            raw_pool: Vec::new(),
            mouse_event_count: 0,
            keystroke_event_count: 0,
            dice_rolls: Vec::new(),
            last_mouse_pos: None,
            start_time: Instant::now(),
            last_mouse_time_ns: None,
            last_key_time_ns: None,
        }
    }

    pub fn reset(&mut self) {
        self.raw_pool.clear();
        self.mouse_event_count = 0;
        self.keystroke_event_count = 0;
        self.dice_rolls.clear();
        self.last_mouse_pos = None;
        self.last_mouse_time_ns = None;
        self.last_key_time_ns = None;
    }

    pub fn add_mouse_movement(&mut self, x: i32, y: i32) {
        let now_ns = self.start_time.elapsed().as_nanos();
        self.mouse_event_count += 1;

        let mut packet = Vec::with_capacity(32);
        packet.extend_from_slice(&x.to_be_bytes());
        packet.extend_from_slice(&y.to_be_bytes());
        packet.extend_from_slice(&now_ns.to_be_bytes());

        if let (Some((lx, ly)), Some(lt)) = (self.last_mouse_pos, self.last_mouse_time_ns) {
            let dx = x - lx;
            let dy = y - ly;
            let dt_ns = now_ns.saturating_sub(lt);
            let dist_sq = (dx as i64 * dx as i64) + (dy as i64 * dy as i64);
            packet.extend_from_slice(&dx.to_be_bytes());
            packet.extend_from_slice(&dy.to_be_bytes());
            packet.extend_from_slice(&dt_ns.to_be_bytes());
            packet.extend_from_slice(&dist_sq.to_be_bytes());
        }

        self.last_mouse_pos = Some((x, y));
        self.last_mouse_time_ns = Some(now_ns);
        self.raw_pool.extend_from_slice(&packet);
    }

    pub fn add_keystroke(&mut self, key_code: i32) {
        let now_ns = self.start_time.elapsed().as_nanos();
        self.keystroke_event_count += 1;

        let mut packet = Vec::with_capacity(32);
        packet.extend_from_slice(&key_code.to_be_bytes());
        packet.extend_from_slice(&now_ns.to_be_bytes());

        if let Some(lt) = self.last_key_time_ns {
            let dt_ns = now_ns.saturating_sub(lt);
            packet.extend_from_slice(&dt_ns.to_be_bytes());
        }

        self.last_key_time_ns = Some(now_ns);
        self.raw_pool.extend_from_slice(&packet);
    }

    pub fn add_dice_roll(&mut self, value: u8) {
        if (1..=6).contains(&value) {
            self.dice_rolls.push(value);
            let now_ns = self.start_time.elapsed().as_nanos();
            self.raw_pool.push(value);
            self.raw_pool.extend_from_slice(&now_ns.to_be_bytes());
        }
    }

    pub fn add_system_entropy(&mut self, data: &[u8]) {
        self.raw_pool.extend_from_slice(data);
    }

    pub fn estimate_entropy_bits(&self) -> f64 {
        // Shannon / heuristic estimation
        let mut bits = 0.0;
        // Mouse movement: ~1.8 bits per event
        bits += (self.mouse_event_count as f64) * 1.8;
        // Keystroke: ~2.5 bits per event
        bits += (self.keystroke_event_count as f64) * 2.5;
        // Dice roll: log2(6) = ~2.585 bits per roll
        bits += (self.dice_rolls.len() as f64) * 2.5849625;
        // If raw pool has system entropy
        if self.raw_pool.len() > 64 {
            bits += 128.0;
        }
        bits.min(512.0)
    }

    pub fn is_pool_ready(&self) -> bool {
        self.estimate_entropy_bits() >= 256.0
    }

    pub fn condition_entropy(&self, length: usize, salt: Option<&[u8]>, info: Option<&[u8]>) -> Vec<u8> {
        let salt_bytes = salt.unwrap_or(&[]);
        let info_bytes = info.unwrap_or(b"VeritasEntropyV1");
        hkdf_sha512(&self.raw_pool, length, salt_bytes, info_bytes)
    }
}

#[pyfunction]
#[pyo3(signature = (ikm, length, salt=None, info=None))]
pub fn py_hkdf_sha512<'py>(
    py: Python<'py>,
    ikm: &[u8],
    length: usize,
    salt: Option<&[u8]>,
    info: Option<&[u8]>,
) -> &'py pyo3::types::PyBytes {
    let s = salt.unwrap_or(b"");
    let inf = info.unwrap_or(b"VeritasEntropyV1");
    let res = hkdf_sha512(ikm, length, s, inf);
    pyo3::types::PyBytes::new(py, &res)
}
