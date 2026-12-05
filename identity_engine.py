# -*- coding: utf-8 -*-
"""
Veritas Protocol — Sovereign Multimodal Identity Engine (v1.0)
==============================================================
Implementacja Architektury Wielomodowej Tożsamości Veritas:
  1. BIP47 PayNym Identity (m/47'/0'/0') — Reusable Payment Code (PM8TJ...), 
     ECDH Shared Secret (P2P Encrypted Channel), PayNym Visual Avatar SVG.
  2. Nostr Identity (m/44'/1237'/0'/0/0) — npub1... / nsec1..., NIP-01 Schnorr Event Signatures.
  3. Taproot Fidelity Bond Identity (m/86'/0'/0'/0/0) — bc1p... P2TR, Schnorr Signatures (BIP-340), 
     VoicePower Bond Weighting.
"""

import os
import sys
import json
import time
import hashlib
import hmac
import base64
import logging
import re

try:
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    HAS_AESGCM = True
except ImportError:
    HAS_AESGCM = False
    logging.warning("Brak biblioteki 'cryptography' — AES-256-GCM niedostępny. Fallback na SHA256-CTR (niestandardowy).")

try:
    from embit import bip39, bip32, ec, base58, bech32
    from embit.script import p2tr
    from embit.hashes import tagged_hash
except ImportError:
    raise ImportError("Brak biblioteki embit! Zainstaluj ją używając: pip install embit")

from derivation_paths import BIP47_PATH_STR, NOSTR_STR, NOSTR_PATH_STR, BIP86_RECEIVE_STR, to_embit

try:
    import veritas_core as _vc
    _RUST_CORE_AVAILABLE = True
except ImportError:
    try:
        import os, sys
        _rust_target = os.path.join(os.path.dirname(__file__), "crates", "veritas_core", "target", "release")
        if os.path.exists(_rust_target) and _rust_target not in sys.path:
            sys.path.insert(0, _rust_target)
        import veritas_core as _vc
        _RUST_CORE_AVAILABLE = True
    except Exception:
        _vc = None
        _RUST_CORE_AVAILABLE = False

BACKUP_MAGIC_HEADER = b"VERITAS_BACKUP_V1"
BACKUP_MAGIC_HEADER_V2 = b"VERITAS_BACKUP_V2"  # Nowy nagłówek dla AES-256-GCM

def _secure_file_permissions(filepath: str) -> None:
    """Ustawia restrykcyjne uprawnienia (POSIX 0o600 / Windows ACL icacls)."""
    if sys.platform == "win32":
        try:
            import subprocess
            subprocess.run(["icacls", filepath, "/inheritance:r"], capture_output=True, check=False)
            username = os.getenv('USERNAME')
            if username:
                subprocess.run(["icacls", filepath, "/grant:r", f"{username}:(F)"], capture_output=True, check=False)
        except Exception as e:
            logging.debug(f"Nie udało się ustawić Windows ACL dla {filepath}: {e}")
    else:
        try:
            os.chmod(filepath, 0o600)
        except OSError:
            pass

def _derive_pbkdf2_key(passphrase: str, salt: bytes, iterations: int = 600_000) -> bytes:
    """Wyprowadza 32-bajtowy klucz AES-256 z hasła i soli przy użyciu PBKDF2-HMAC-SHA256 (Rust Native / hashlib fallback)."""
    if _RUST_CORE_AVAILABLE and _vc is not None and hasattr(_vc, "py_pbkdf2_hmac_sha256"):
        try:
            return bytes(_vc.py_pbkdf2_hmac_sha256(str(passphrase), bytes(salt), int(iterations), 32))
        except Exception:
            pass
    return hashlib.pbkdf2_hmac(
        'sha256',
        passphrase.encode('utf-8'),
        salt,
        iterations,
        dklen=32
    )

# Zachowana dla kompatybilności wstecznej z istniejącymi backupami V1
def _derive_pbkdf2_keys(passphrase: str, salt: bytes, iterations: int = 600_000):
    """LEGACY: Wyprowadza klucz szyfrowania (32 bajty) oraz klucz HMAC (32 bajty). Używane do deszyfrowania starych backupów V1."""
    derived = hashlib.pbkdf2_hmac(
        'sha256',
        passphrase.encode('utf-8'),
        salt,
        iterations,
        dklen=64
    )
    return derived[:32], derived[32:]

def encrypt_backup_payload(data_dict: dict, passphrase: str) -> bytes:
    """Szyfruje strukturalny obiekt backupu za pomocą PBKDF2 (600k iteracji NIST) + AES-256-GCM.
    Format V2: MAGIC_V2 (17b) | SALT (16b) | NONCE (12b) | CIPHERTEXT+TAG
    GCM tag (16b) jest dołączany automatycznie przez AESGCM do ciphertextu."""
    if not passphrase:
        raise ValueError("Hasło szyfrowania kopii zapasowej nie może być puste!")
    
    if not HAS_AESGCM:
        raise ImportError("Biblioteka 'cryptography' jest wymagana do szyfrowania (AES-256-GCM). Zainstaluj: pip install cryptography")
    
    salt = os.urandom(16)
    nonce = os.urandom(12)  # 12-byte nonce wymagany przez AES-256-GCM
    enc_key = _derive_pbkdf2_key(passphrase, salt, iterations=600_000)
    
    json_bytes = json.dumps(data_dict, ensure_ascii=False, indent=2).encode('utf-8')
    aesgcm = AESGCM(enc_key)
    # AAD (Associated Authenticated Data) = nagłówek + salt, chroni integralność metadanych
    aad = BACKUP_MAGIC_HEADER_V2 + salt
    ciphertext_with_tag = aesgcm.encrypt(nonce, json_bytes, aad)
    
    # Format: MAGIC_V2 (17b) | SALT (16b) | NONCE (12b) | CIPHERTEXT+TAG
    return BACKUP_MAGIC_HEADER_V2 + salt + nonce + ciphertext_with_tag

def _decrypt_backup_v1_legacy(payload_bytes: bytes, passphrase: str) -> dict:
    """Deszyfrowanie starych backupów V1 (SHA256-CTR + HMAC). Zachowane dla kompatybilności wstecznej."""
    header_len = len(BACKUP_MAGIC_HEADER)
    salt = payload_bytes[header_len:header_len+16]
    iv = payload_bytes[header_len+16:header_len+32]
    mac = payload_bytes[header_len+32:header_len+64]
    ciphertext = payload_bytes[header_len+64:]
    
    enc_key, mac_key = _derive_pbkdf2_keys(passphrase, salt, iterations=600_000)
    expected_mac = hmac.new(mac_key, salt + iv + ciphertext, hashlib.sha256).digest()
    
    if not hmac.compare_digest(mac, expected_mac):
        raise ValueError("Niepoprawne hasło odszyfrowania lub plik kopii zapasowej został zmodyfikowany/naruszony!")
    
    decrypted_bytes = _xor_cipher_legacy(ciphertext, enc_key, iv)
    return json.loads(decrypted_bytes.decode('utf-8'))

def decrypt_backup_payload(payload_bytes: bytes, passphrase: str) -> dict:
    """Odszyfrowuje i weryfikuje integralność bezpiecznego pliku kopii zapasowej.
    Automatycznie rozpoznaje format V1 (legacy SHA256-CTR) i V2 (AES-256-GCM)."""
    if not passphrase:
        raise ValueError("Wymagane jest hasło do odszyfrowania kopii zapasowej!")
    
    header_v2_len = len(BACKUP_MAGIC_HEADER_V2)
    header_v1_len = len(BACKUP_MAGIC_HEADER)
    
    # Próba formatu V2 (AES-256-GCM)
    if payload_bytes[:header_v2_len] == BACKUP_MAGIC_HEADER_V2:
        if not HAS_AESGCM:
            raise ImportError("Biblioteka 'cryptography' jest wymagana do odszyfrowania (AES-256-GCM).")
        if len(payload_bytes) < header_v2_len + 16 + 12 + 16:  # header + salt + nonce + min tag
            raise ValueError("Plik kopii zapasowej V2 jest uszkodzony lub zbyt krótki!")
        
        salt = payload_bytes[header_v2_len:header_v2_len+16]
        nonce = payload_bytes[header_v2_len+16:header_v2_len+28]
        ciphertext_with_tag = payload_bytes[header_v2_len+28:]
        
        enc_key = _derive_pbkdf2_key(passphrase, salt, iterations=600_000)
        aesgcm = AESGCM(enc_key)
        aad = BACKUP_MAGIC_HEADER_V2 + salt
        
        try:
            decrypted_bytes = aesgcm.decrypt(nonce, ciphertext_with_tag, aad)
        except Exception:
            raise ValueError("Niepoprawne hasło odszyfrowania lub plik kopii zapasowej został zmodyfikowany/naruszony!")
        
        return json.loads(decrypted_bytes.decode('utf-8'))
    
    # Fallback: format V1 (legacy SHA256-CTR + HMAC)
    if payload_bytes[:header_v1_len] == BACKUP_MAGIC_HEADER:
        if len(payload_bytes) < header_v1_len + 16 + 16 + 32:
            raise ValueError("Plik kopii zapasowej jest uszkodzony lub zbyt krótki!")
        logging.info("Wykryto starszy format backupu V1 (SHA256-CTR). Deszyfrowanie w trybie legacy.")
        return _decrypt_backup_v1_legacy(payload_bytes, passphrase)
    
    raise ValueError("Nieprawidłowy nagłówek pliku! Nie jest to bezpieczna kopia zapasowa Veritas.")


# ── Signature & File Verification Engine ──────────────────────────────────────

def decode_pubkey_input(pubkey_str: str) -> bytes:
    """Dekoduje klucz publiczny podany jako HEX, npub1..., bc1p... lub BIP47 Payment Code (PM8TJ...). Zwraca 32 bajty (x-only pubkey)."""
    pubkey_str = pubkey_str.strip()
    if not pubkey_str:
        raise ValueError("Klucz publiczny jest pusty!")
    
    # 1. Nostr npub1...
    if pubkey_str.startswith("npub1"):
        res = bech32.bech32_decode(pubkey_str)
        if not res or len(res) < 3:
            raise ValueError("Nieprawidłowa struktura adresu Nostr npub1...")
        enc, hrp, data = res[0], res[1], res[2]
        if hrp != "npub" or not data:
            raise ValueError("Nieprawidłowy prefiks HRP w Nostr npub1...")
        decoded = bytes(bech32.convertbits(data, 5, 8, False))
        if len(decoded) != 32:
            raise ValueError(f"Nieprawidłowa długość zdekodowanego npub ({len(decoded)} bajtów, oczekiwano 32)")
        return decoded
        
    # 2. Taproot bc1p... lub tb1p...
    if pubkey_str.startswith("bc1p") or pubkey_str.startswith("tb1p"):
        res = bech32.bech32_decode(pubkey_str)
        if not res or len(res) < 3:
            raise ValueError("Nieprawidłowy skrót adresu Taproot P2TR")
        enc, hrp, data = res[0], res[1], res[2]
        if not data or data[0] != 1:
            raise ValueError("Nieprawidłowy adres Taproot P2TR (oczekiwano witness version 1)")
        decoded = bytes(bech32.convertbits(data[1:], 5, 8, False))
        if len(decoded) != 32:
            raise ValueError(f"Nieprawidłowa długość zdekodowanego adresu Taproot ({len(decoded)} bajtów)")
        return decoded

        
    # 3. BIP47 Payment Code (PM8… albo kod z tego drzewa, bajt 0x47)
    try:
        from bip47_taproot_payment import is_paynym_payment_code, parse_payment_code
        if is_paynym_payment_code(pubkey_str):
            pub_sec, _chain = parse_payment_code(pubkey_str)
            return pub_sec[1:]
    except Exception:
        pass
        
    # 4. HEX (64-znakowy x-only pubkey lub 66-znakowy sec compressed pubkey)
    try:
        raw_hex = bytes.fromhex(pubkey_str)
        if len(raw_hex) == 32:
            return raw_hex
        elif len(raw_hex) == 33 and raw_hex[0] in (2, 3):
            return raw_hex[1:]
        else:
            raise ValueError(f"Nieprawidłowa długość klucza HEX ({len(raw_hex)} bajtów, oczekiwano 32 lub 33 bajty)")
    except Exception as e:
        raise ValueError(f"Nie udało się odczytać klucza publicznego z '{pubkey_str[:16]}...': {e}")


_V1_SCHEME = re.compile(r"^veritas/([a-z0-9-]{1,32})/v1$")


class SchnorrVerifyResult(tuple):
    """(is_valid, details). .scheme i .legacy_scheme opisują konwencję.

    legacy_scheme jest ustawione, gdy wpis nie miał pola scheme i przeszedł
    starą konwencję. Rozpakowanie dwuelementowe zostaje.
    """

    def __new__(cls, is_valid: bool, details: str, scheme: str = "", legacy_scheme: str = ""):
        obj = super().__new__(cls, (bool(is_valid), str(details)))
        obj.scheme = scheme or ""
        obj.legacy_scheme = legacy_scheme or ""
        return obj


def sign_veritas_v1(taproot_profile, message: bytes, context: str) -> str:
    """Nowy podpis: tagged hash Veritas/<kontekst>/v1, klucz po taproot_tweak(b\"\")."""
    if not _V1_SCHEME.match(f"veritas/{context}/v1"):
        raise ValueError(f"Niedozwolony kontekst podpisu: {context!r}")
    digest = tagged_hash(f"Veritas/{context}/v1", bytes(message))
    tweaked = taproot_profile.privkey.taproot_tweak(b"")
    sig_bytes = ec.secp256k1.schnorrsig_sign(digest, tweaked.secret)
    return sig_bytes.hex()


def verify_schnorr_signature(pubkey_input: str, message_or_bytes, signature_hex: str, *, scheme: str = None, context: str = None) -> SchnorrVerifyResult:
    """
    Weryfikuje sygnaturę Schnorra (128 znaków HEX / 64 bajty) dla podanego klucza publicznego i wiadomości/pliku.
    Zwraca tuple (is_valid: bool, details_msg: str).
    """
    try:
        xonly_pubkey_bytes = decode_pubkey_input(pubkey_input)
        clean_sig = signature_hex.strip().replace(" ", "").replace("\n", "")
        sig_bytes = bytes.fromhex(clean_sig)
        if len(sig_bytes) != 64:
            return SchnorrVerifyResult(False, f"Nieprawidłowy rozmiar sygnatury ({len(sig_bytes)} bajtów, oczekiwano 64 bajtów / 128 znaków HEX)")

        if isinstance(message_or_bytes, str):
            msg_bytes = message_or_bytes.encode('utf-8')
        else:
            msg_bytes = bytes(message_or_bytes)

        asked = (scheme or "").strip()
        if context and not asked:
            asked = f"veritas/{context}/v1"
        v1_match = _V1_SCHEME.match(asked) if asked else None
        if asked and v1_match is None:
            return SchnorrVerifyResult(False, f"Nieznany scheme podpisu: {asked}", scheme=asked)
        if v1_match and context and v1_match.group(1) != context:
            return SchnorrVerifyResult(
                False,
                f"Podpis kontekstu {v1_match.group(1)} nie należy do kontekstu {context}.",
                scheme=asked,
            )
        if v1_match:
            ctx_name = v1_match.group(1)
            digest = tagged_hash(f"Veritas/{ctx_name}/v1", msg_bytes)
            pubkey = ec.PublicKey.from_xonly(xonly_pubkey_bytes)
            sig = ec.SchnorrSig.parse(sig_bytes)
            tweaked_pubkey = pubkey.taproot_tweak(b"")
            if tweaked_pubkey.schnorr_verify(sig, digest):
                return SchnorrVerifyResult(
                    True,
                    f"✅ SYGNATURA PRAWIDŁOWA (veritas/{ctx_name}/v1).",
                    scheme=asked,
                )
            return SchnorrVerifyResult(
                False,
                f"❌ Podpis veritas/{ctx_name}/v1 nie pasuje do tej wiadomości.",
                scheme=asked,
            )

        candidate_hashes = [
            ("SHA-256", hashlib.sha256(msg_bytes).digest()),
            ("VeritasProof Tagged Hash", tagged_hash("VeritasProof", msg_bytes))
        ]
        if len(msg_bytes) == 32:
            candidate_hashes.insert(0, ("Direct Hash 32-bytes", msg_bytes))

        pubkey = ec.PublicKey.from_xonly(xonly_pubkey_bytes)
        sig = ec.SchnorrSig.parse(sig_bytes)

        # Wpisy bez pola scheme: stare konwencje zostają na stałe.
        tweaked_pubkey = pubkey.taproot_tweak(b"")
        for mode_label, sighash in candidate_hashes:
            try:
                if tweaked_pubkey.schnorr_verify(sig, sighash):
                    return SchnorrVerifyResult(
                        True,
                        f"✅ SYGNATURA PRAWIDŁOWA!\nWeryfikacja Taproot Tweaked Schnorr powiodła się dla wariantu skrótu: {mode_label}.\nKlucz X-Only: {xonly_pubkey_bytes.hex()}",
                        scheme=mode_label,
                        legacy_scheme=mode_label,
                    )
            except Exception:
                pass

        raw_sec = ec.secp256k1.ec_pubkey_parse(b"\x02" + xonly_pubkey_bytes)
        for mode_label, sighash in candidate_hashes:
            try:
                if ec.secp256k1.schnorrsig_verify(sig_bytes, sighash, raw_sec):
                    return SchnorrVerifyResult(
                        True,
                        f"✅ SYGNATURA PRAWIDŁOWA!\nWeryfikacja BIP-340 / Nostr Direct Schnorr powiodła się dla wariantu skrótu: {mode_label}.\nKlucz X-Only: {xonly_pubkey_bytes.hex()}",
                        scheme=mode_label,
                        legacy_scheme=mode_label,
                    )
            except Exception:
                pass

        return SchnorrVerifyResult(False, "❌ BŁĄD WERYFIKACJI: Podpis Schnorra nie zgadza się z kluczem publicznym i zawartością wiadomości/pliku.")

    except Exception as e:
        return SchnorrVerifyResult(False, f"❌ BŁĄD WERYFIKACJI KRYPTOGRAFICZNEJ: {e}")




# ── LEGACY: Szyfr strumieniowy SHA256-CTR (zachowany TYLKO do deszyfrowania starych danych) ──

def _xor_cipher_legacy(data: bytes, key: bytes, iv: bytes) -> bytes:
    """LEGACY: Szyfr strumieniowy SHA256-CTR. Zachowany wyłącznie do deszyfrowania
    starych backupów V1 i starych wiadomości P2P. NIE UŻYWAĆ do nowych danych."""
    out = bytearray()
    block_cnt = 0
    while len(out) < len(data):
        block_cnt += 1
        counter_bytes = block_cnt.to_bytes(4, 'big')
        keystream_block = hashlib.sha256(key + iv + counter_bytes).digest()
        chunk = data[len(out):len(out) + 32]
        for b, k in zip(chunk, keystream_block):
            out.append(b ^ k)
    return bytes(out)

def _derive_stream_cipher_keys_legacy(shared_secret_bytes: bytes):
    """LEGACY: Derywacja kluczy dla starego szyfru SHA256-CTR + HMAC."""
    h = hashlib.sha512(b"VERITAS_P2P_IDENTITY_V1" + shared_secret_bytes).digest()
    return h[:32], h[32:]


# ── AES-256-GCM P2P Encryption Engine ──────────────────────────────────────────

def _derive_aesgcm_key(shared_secret_bytes: bytes) -> bytes:
    """32 bajty AES: SHA-512(b'VERITAS_P2P_AESGCM_V2' ‖ shared)[:32]. To nie jest HKDF."""
    h = hashlib.sha512(b"VERITAS_P2P_AESGCM_V2" + shared_secret_bytes).digest()
    return h[:32]

def encrypt_p2p_payload(plaintext_bytes: bytes, shared_secret_bytes: bytes) -> str:
    """Szyfruje wiadomość P2P za pomocą AES-256-GCM (12-byte nonce, 16-byte auth tag).
    Format: nonce(12) || ciphertext+tag (hex-encoded string)."""
    if not HAS_AESGCM:
        raise ImportError("Biblioteka 'cryptography' jest wymagana do szyfrowania P2P (AES-256-GCM).")
    
    key = _derive_aesgcm_key(shared_secret_bytes)
    nonce = os.urandom(12)  # 12-byte nonce (96-bit) wymagany przez GCM
    aesgcm = AESGCM(key)
    ciphertext_with_tag = aesgcm.encrypt(nonce, plaintext_bytes, None)
    payload = nonce + ciphertext_with_tag
    return payload.hex()

def decrypt_p2p_payload(cipher_hex: str, shared_secret_bytes: bytes) -> bytes:
    """Odszyfrowuje wiadomość P2P. Automatycznie wykrywa format V2 (AES-256-GCM) i legacy (SHA256-CTR+HMAC)."""
    payload = bytes.fromhex(cipher_hex)
    
    # Heurystyka detekcji formatu:
    # Legacy format: IV(16) + MAC(32) + CIPHERTEXT = minimum 48 bajtów, IV = 16b
    # V2 GCM format: NONCE(12) + CIPHERTEXT+TAG(>=16) = minimum 28 bajtów, nonce = 12b
    # Rozróżnienie: legacy zawsze miał >= 48b z 16b IV; GCM używa 12b nonce.
    # Próbujemy GCM najpierw (nowy domyślny format).
    
    if HAS_AESGCM and len(payload) >= 28:
        try:
            nonce = payload[:12]
            ciphertext_with_tag = payload[12:]
            key = _derive_aesgcm_key(shared_secret_bytes)
            aesgcm = AESGCM(key)
            return aesgcm.decrypt(nonce, ciphertext_with_tag, None)
        except Exception:
            pass  # Fallback do legacy poniżej
    
    # Legacy fallback: SHA256-CTR + HMAC-SHA256
    if len(payload) < 48:
        raise ValueError("Szyfrogram jest za krótki (uszkodzony paket P2P)!")
    iv = payload[:16]
    mac = payload[16:48]
    ciphertext = payload[48:]
    
    enc_key, mac_key = _derive_stream_cipher_keys_legacy(shared_secret_bytes)
    expected_mac = hmac.new(mac_key, iv + ciphertext, hashlib.sha256).digest()
    if not hmac.compare_digest(mac, expected_mac):
        raise ValueError("Błąd weryfikacji MAC! Wiadomość została naruszona lub nieprawidłowy klucz ECDH.")
    
    logging.info("Odszyfrowano wiadomość P2P w starszym formacie (SHA256-CTR). Zalecana re-enkrypcja.")
    return _xor_cipher_legacy(ciphertext, enc_key, iv)


# ── 1. BIP47 PayNym Identity Profile ──────────────────────────────────────────

class BIP47IdentityProfile:
    """Profil Tożsamości BIP47 PayNym (m/47'/0'/0')."""

    def __init__(self, hd_key_root: bip32.HDKey):
        self.bip47_hd_key = hd_key_root.derive(to_embit(BIP47_PATH_STR))
        self.privkey = self.bip47_hd_key.key
        self.pubkey = self.privkey.get_public_key()
        self.chain_code = self.bip47_hd_key.chain_code
        
        # Klucz do podpisywania m/47'/0'/0'/0/0
        self.signing_hd_key = self.bip47_hd_key.derive("m/0/0")
        # FIX (audyt): eksponujemy tu x-only pubkey policzony z TEGO SAMEGO klucza,
        # którym faktycznie podpisuje sign_data() (m/47'/0'/0'/0/0) — wcześniej
        # to_dict() eksportował self.pubkey (poziom m/47'/0'/0', bez subderywacji
        # /0/0), więc weryfikacja podpisu tym opublikowanym kluczem zawsze by padła.
        self.signing_pubkey = self.signing_hd_key.key.get_public_key()
        self.signing_xonly_pubkey_bytes = self.signing_pubkey.sec()[1:]
        
        # Konstrukcja 80-bajtowego BIP47 Payment Code:
        # Byte 0: 0x47 (BIP47 version)
        # Byte 1: 0x01 (Bitfield flags: bit 0 = bitcode support)
        # Bytes 2..34: 33-byte compressed public key
        # Bytes 35..66: 32-byte chain code
        # Bytes 67..79: 13 bytes zero padding
        raw_pcode = bytes([0x47, 0x01]) + self.pubkey.sec() + self.chain_code + bytes(13)
        self.payment_code = base58.encode_check(raw_pcode)

    def get_paynym_id(self) -> str:
        return self.payment_code

    def generate_avatar_svg(self, size: int = 80) -> str:
        """Generuje deterministyczny awatar wizualny SVG (PayNym Visual Matrix) z SHA256 Payment Code."""
        h = hashlib.sha256(self.payment_code.encode('utf-8')).hexdigest()
        
        hue1 = int(h[0:4], 16) % 360
        hue2 = (hue1 + 140) % 360
        bg_color = f"hsl({hue1}, 80%, 12%)"
        fg_color1 = f"hsl({hue1}, 100%, 55%)"
        fg_color2 = f"hsl({hue2}, 100%, 65%)"
        
        grid_cells = []
        for i in range(16):
            val = int(h[i*2:(i+1)*2], 16)
            if val % 2 == 0:
                row = i // 4
                col = i % 4
                x = 10 + col * 15
                y = 10 + row * 15
                color = fg_color1 if val % 4 == 0 else fg_color2
                grid_cells.append(f'<rect x="{x}" y="{y}" width="12" height="12" rx="3" fill="{color}" opacity="0.9" />')
                
        grid_svg = "\n    ".join(grid_cells)
        
        svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" viewBox="0 0 80 80">
    <rect width="80" height="80" rx="16" fill="{bg_color}" stroke="{fg_color1}" stroke-width="2"/>
    {grid_svg}
    <circle cx="40" cy="40" r="6" fill="#ffffff" />
</svg>"""
        return svg

    def compute_ecdh_shared_secret(self, recipient_payment_code: str) -> bytes:
        """Oblicza współdzielony sekret ECDH między naszym kluczem prywatnym a kluczem publicznym odbiorcy."""
        raw = base58.decode_check(recipient_payment_code)
        if len(raw) != 80 or raw[0] != 0x47:
            raise ValueError("Nieprawidłowy format BIP47 Payment Code (oczekiwano 80 bajtów z prefiksem 0x47)!")
            
        recipient_pubkey_bytes = raw[2:35]
        recipient_pubkey = ec.PublicKey.parse(recipient_pubkey_bytes)
        
        # Wykonujemy mnożenie punktu na krzywej eliptycznej: S = privkey * recipient_pubkey
        raw_rec_pub = ec.secp256k1.ec_pubkey_parse(recipient_pubkey.sec())
        ec.secp256k1.ec_pubkey_tweak_mul(raw_rec_pub, self.privkey.secret)
        shared_point_bytes = ec.secp256k1.ec_pubkey_serialize(raw_rec_pub)
        
        # Wyprowadzamy hash sekretu
        return hashlib.sha256(shared_point_bytes).digest()

    def encrypt_message(self, recipient_payment_code: str, plaintext: str) -> str:
        shared_secret = self.compute_ecdh_shared_secret(recipient_payment_code)
        return encrypt_p2p_payload(plaintext.encode('utf-8'), shared_secret)

    def decrypt_message(self, sender_payment_code: str, cipher_hex: str) -> str:
        shared_secret = self.compute_ecdh_shared_secret(sender_payment_code)
        plaintext_bytes = decrypt_p2p_payload(cipher_hex, shared_secret)
        return plaintext_bytes.decode('utf-8')

    def sign_data(self, data_bytes: bytes) -> str:
        """Składa podpis Schnorr (BIP-340) na kluczu tożsamości BIP47."""
        # FIX (audyt): .key.sign() w embit to ECDSA (DER, ~70-72 bajty zmiennej
        # długości) — cała reszta ekosystemu Veritas (Nostr, Taproot,
        # verify_schnorr_signature) operuje na 64-bajtowych sygnaturach Schnorra
        # BIP-340. Ten podpis nigdzie indziej by się nie zweryfikował.
        msg_hash = hashlib.sha256(data_bytes).digest()
        sig_bytes = ec.secp256k1.schnorrsig_sign(msg_hash, self.signing_hd_key.key.secret)
        return sig_bytes.hex()


# ── 2. Nostr Identity Profile ─────────────────────────────────────────────────

class NostrIdentityProfile:
    """Profil Tożsamości Nostr (NIP-19 npub/nsec & NIP-01)."""

    def __init__(self, hd_key_root: bip32.HDKey):
        # Ścieżka m/44'/1237'/0'/0/0 (Nostr NIP-06/HD path)
        self.nostr_hd_key = hd_key_root.derive(to_embit(NOSTR_STR))
        self.privkey = self.nostr_hd_key.key
        self.pubkey = self.privkey.get_public_key()
        
        # X-only public key (32 bajty)
        self.xonly_pubkey_bytes = self.pubkey.sec()[1:]
        
        # Bech32 npub (public). nsec is derived on demand — never stored as a standing field.
        bits_pub = bech32.convertbits(self.xonly_pubkey_bytes, 8, 5, True)
        self.npub = bech32.bech32_encode(bech32.Encoding.BECH32, 'npub', bits_pub)

    @property
    def nsec(self) -> str:
        """Bech32 nsec derived on demand from the HD private key (not cached as a field)."""
        bits_priv = bech32.convertbits(self.privkey.secret, 8, 5, True)
        return bech32.bech32_encode(bech32.Encoding.BECH32, 'nsec', bits_priv)

    @property
    def pubkey_hex(self) -> str:
        """Zwraca 32-bajtowy x-only klucz publiczny w formacie hex."""
        return self.xonly_pubkey_bytes.hex()

    def sign_event_hash(self, event_hash: bytes) -> str:
        """Podpisuje 32-bajtowy skrót zdarzenia Nostr sygnaturą Schnorra (BIP-340)."""
        sig_bytes = ec.secp256k1.schnorrsig_sign(event_hash, self.privkey.secret)
        return sig_bytes.hex()

    def sign_nostr_event(self, kind: int, content: str, tags: list = None) -> dict:
        """Tworzy i podpisuje zdarzenie Nostr NIP-01 sygnaturą Schnorr (64-bajtową)."""
        if tags is None:
            tags = []
        created_at = int(time.time())
        
        event_struct = [
            0,
            self.xonly_pubkey_bytes.hex(),
            created_at,
            kind,
            tags,
            content
        ]
        
        canonical_json = json.dumps(event_struct, separators=(',', ':'), ensure_ascii=False)
        event_id = hashlib.sha256(canonical_json.encode('utf-8')).digest()
        
        # Sygnatura Schnorr (BIP-340 / NIP-01) - 64 bajty (128 znaków hex)
        sig_bytes = ec.secp256k1.schnorrsig_sign(event_id, self.privkey.secret)
        
        return {
            "id": event_id.hex(),
            "pubkey": self.xonly_pubkey_bytes.hex(),
            "created_at": created_at,
            "kind": kind,
            "tags": tags,
            "content": content,
            "sig": sig_bytes.hex()
        }


# ── 3. Taproot Fidelity Bond Identity Profile ────────────────────────────────

class TaprootBondIdentityProfile:
    """Profil Kaucji Termodynamicznej Bitcoina (P2TR Taproot BIP-86)."""

    def __init__(self, hd_key_root: bip32.HDKey):
        # Ścieżka m/86'/0'/0'/0/0 (BIP-86 Taproot)
        self.taproot_hd_key = hd_key_root.derive(to_embit(BIP86_RECEIVE_STR))
        self.privkey = self.taproot_hd_key.key
        self.pubkey = self.privkey.get_public_key()
        self.xonly_pubkey_bytes = self.pubkey.sec()[1:]
        
        # P2TR Address (BIP-86 tweaked key-path; fail-closed — nigdy untweaked bc1p!)
        try:
            self.address = p2tr(self.pubkey).address()
        except Exception as e:
            raise RuntimeError(
                f"Nie udało się wyprowadzić tweaked adresu Taproot P2TR (fail-closed, odmowa untweaked bc1p): {e}"
            ) from e


    def sign_payload(self, data_bytes: bytes) -> str:
        """Składa sygnaturę Schnorr (BIP-340 / Taproot) dla danych."""
        msg_hash = hashlib.sha256(data_bytes).digest()
        tweaked_priv = self.privkey.taproot_tweak(b"")
        sig_bytes = ec.secp256k1.schnorrsig_sign(msg_hash, tweaked_priv.secret)
        return sig_bytes.hex()


    def calculate_voice_power(self, satoshis: int, block_age: int) -> float:
        """Oblicza wagę VoicePower w oparciu o kwotę w satoshi i wiek bloku w stałym czasie (Rust / Python fallback)."""
        if _RUST_CORE_AVAILABLE and _vc is not None and hasattr(_vc, "calculate_voice_power"):
            try:
                return float(_vc.calculate_voice_power(int(satoshis), int(block_age)))
            except Exception:
                pass
        import math
        # Stałoczasowa ewaluacja bez rozgałęzień warunkowych (eliminuje wycieki timingowe wartości UTXO)
        safe_sats = float(max(0, satoshis))
        safe_age = float(max(0, block_age))
        time_factor = 1.0 + (safe_age / 144.0)  # 144 bloki/dzień
        return float(math.log2(1.0 + safe_sats) * time_factor)


# ── 4. Veritas Multimodal Identity Aggregator ────────────────────────────────

class VeritasSovereignIdentity:
    """Agregat Wielomodowej Tożsamości Suwerennej Veritas."""

    def __init__(self, identity_name: str, mnemonic_phrase: str = None, passphrase: str = "", entropy_bytes: bytes = None):
        self.identity_name = identity_name
        self.passphrase = passphrase  # BIP39 Passphrase (25. słowo)
        
        if entropy_bytes:
            mnemonic_phrase = bip39.mnemonic_from_bytes(entropy_bytes)
        elif not mnemonic_phrase:
            mnemonic_phrase = bip39.mnemonic_from_bytes(os.urandom(16))  # 12 słów (128 bitów entropii)
            
        import unicodedata
        self.mnemonic = mnemonic_phrase
        m_norm = unicodedata.normalize("NFKD", " ".join((mnemonic_phrase or "").strip().lower().split()))
        p_norm = unicodedata.normalize("NFKD", passphrase or "")
        self.seed = bip39.mnemonic_to_seed(m_norm, password=p_norm)
        self.hd_root = bip32.HDKey.from_seed(self.seed)
        
        # Trzy silniki tożsamości wywodzone z tego samego seedu BIP39
        self.bip47 = BIP47IdentityProfile(self.hd_root)
        self.nostr = NostrIdentityProfile(self.hd_root)
        self.taproot = TaprootBondIdentityProfile(self.hd_root)

    def drop_seed_material(self) -> None:
        """Wymazuje materiał seeda i mnemonika z pamięci RAM po wyprowadzeniu tożsamości."""
        self.mnemonic = ""
        self.seed = b""
        if hasattr(self, "hd_root"):
            try:
                del self.hd_root
            except AttributeError:
                pass

    def to_dict(self, include_private=False) -> dict:
        data = {
            "name": self.identity_name,
            "created_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "has_bip39_passphrase": bool(self.passphrase),
            "bip47_paynym": {
                "payment_code": self.bip47.payment_code,
                "signing_pubkey": self.bip47.signing_xonly_pubkey_bytes.hex()
            },
            "nostr": {
                "npub": self.nostr.npub,
                "pubkey_hex": self.nostr.xonly_pubkey_bytes.hex()
            },
            "taproot_bond": {
                "address": self.taproot.address,
                "xonly_pubkey": self.taproot.xonly_pubkey_bytes.hex()
            }
        }
        if include_private:
            data["mnemonic"] = self.mnemonic
            if self.passphrase:
                data["bip39_passphrase"] = self.passphrase
            data["nostr"]["nsec"] = self.nostr.nsec
        return data


# ── Mnemonic Verification Quiz (B.3) ──────────────────────────────────────────

def generate_mnemonic_quiz(mnemonic_phrase: str, word_count: int = 3) -> dict:
    """
    Generuje quiz weryfikacji kopii zapasowej BIP-39 (np. słowa #3, #7, #11).
    Zwraca słownik: {"indices": [3, 7, 11], "expected": {3: "wordA", 7: "wordB", 11: "wordC"}}
    Indeksy są 1-indeksowane dla czytelności użytkownika.
    """
    words = mnemonic_phrase.strip().split()
    if len(words) < 12:
        raise ValueError(f"Fraza mnemoniczna jest zbyt krótka ({len(words)} słów, oczekiwano min. 12)")
    
    import random
    indices = sorted(random.sample(range(1, len(words) + 1), min(word_count, len(words))))
    expected = {idx: words[idx - 1] for idx in indices}
    return {
        "indices": indices,
        "expected": expected,
        "total_words": len(words)
    }

def verify_mnemonic_quiz_answers(mnemonic_phrase: str, user_answers: dict) -> bool:
    """
    Weryfikuje poprawność wprowadzonych przez użytkownika słów frazy BIP-39.
    user_answers: {3: "wordA", 7: "wordB", 11: "wordC"} (klucze int lub str).
    Porównanie ignoruje wielkość liter i białe znaki.
    """
    words = mnemonic_phrase.strip().split()
    for idx_raw, user_word in user_answers.items():
        try:
            idx = int(idx_raw)
            if idx < 1 or idx > len(words):
                return False
            expected_word = words[idx - 1].strip().lower()
            if user_word.strip().lower() != expected_word:
                return False
        except (ValueError, TypeError, IndexError):
            return False
    return True


# ── 5. Watch-Only Identity Profile (B.1) ──────────────────────────────────────

class WatchOnlyBIP47Profile:
    def __init__(self, payment_code: str, signing_pubkey_hex: str = ""):
        self.payment_code = payment_code
        self.signing_pubkey_hex = signing_pubkey_hex
        self.signing_xonly_pubkey_bytes = bytes.fromhex(signing_pubkey_hex) if signing_pubkey_hex else b""

    def get_paynym_id(self) -> str:
        return self.payment_code

    def generate_avatar_svg(self, size: int = 80) -> str:
        h = hashlib.sha256(self.payment_code.encode('utf-8')).hexdigest()
        hue1 = int(h[0:4], 16) % 360
        hue2 = (hue1 + 140) % 360
        bg_color = f"hsl({hue1}, 80%, 12%)"
        fg_color1 = f"hsl({hue1}, 100%, 55%)"
        fg_color2 = f"hsl({hue2}, 100%, 65%)"
        grid_cells = []
        for i in range(16):
            val = int(h[i*2:(i+1)*2], 16)
            if val % 2 == 0:
                row = i // 4
                col = i % 4
                x = 10 + col * 15
                y = 10 + row * 15
                color = fg_color1 if val % 4 == 0 else fg_color2
                grid_cells.append(f'<rect x="{x}" y="{y}" width="12" height="12" rx="3" fill="{color}" opacity="0.9" />')
        grid_svg = "\n    ".join(grid_cells)
        return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" viewBox="0 0 80 80">
    <rect width="80" height="80" rx="16" fill="{bg_color}" stroke="{fg_color1}" stroke-width="2"/>
    {grid_svg}
    <circle cx="40" cy="40" r="6" fill="#ffffff" />
</svg>"""

    def sign_data(self, data_bytes: bytes) -> str:
        raise PermissionError("Tożsamość jest w trybie Watch-Only (brak klucza prywatnego BIP-47).")

    def encrypt_message(self, recipient_payment_code: str, plaintext: str) -> str:
        raise PermissionError("Szyfrowanie P2P niedostępne w trybie Watch-Only.")

    def decrypt_message(self, sender_payment_code: str, cipher_hex: str) -> str:
        raise PermissionError("Deszyfrowanie P2P niedostępne w trybie Watch-Only.")


class WatchOnlyNostrProfile:
    def __init__(self, npub: str, pubkey_hex: str = ""):
        self.npub = npub
        if not pubkey_hex and npub:
            res = bech32.bech32_decode(npub)
            if res and len(res) >= 3 and res[2]:
                pubkey_hex = bytes(bech32.convertbits(res[2], 5, 8, False)).hex()
        self._pubkey_hex = pubkey_hex
        self.xonly_pubkey_bytes = bytes.fromhex(pubkey_hex) if pubkey_hex else b""

    @property
    def pubkey_hex(self) -> str:
        return self._pubkey_hex

    @property
    def nsec(self) -> str:
        raise PermissionError("Klucz nsec nie istnieje w tożsamości Watch-Only.")

    def sign_event_hash(self, event_hash: bytes) -> str:
        raise PermissionError("Podpisywanie Nostr niedostępne w trybie Watch-Only.")

    def sign_nostr_event(self, kind: int, content: str, tags: list = None) -> dict:
        raise PermissionError("Tworzenie podpisanych zdarzeń Nostr niedostępne w trybie Watch-Only.")


class WatchOnlyTaprootProfile:
    def __init__(self, address: str, xonly_pubkey_hex: str = ""):
        self.address = address
        self.xonly_pubkey_bytes = bytes.fromhex(xonly_pubkey_hex) if xonly_pubkey_hex else b""

    def sign_payload(self, data_bytes: bytes) -> str:
        raise PermissionError("Podpisywanie Taproot Schnorr niedostępne w trybie Watch-Only.")

    def calculate_voice_power(self, satoshis: int, block_age: int) -> float:
        if _RUST_CORE_AVAILABLE and _vc is not None and hasattr(_vc, "calculate_voice_power"):
            try:
                return float(_vc.calculate_voice_power(int(satoshis), int(block_age)))
            except Exception:
                pass
        import math
        safe_sats = float(max(0, satoshis))
        safe_age = float(max(0, block_age))
        time_factor = 1.0 + (safe_age / 144.0)
        return float(math.log2(1.0 + safe_sats) * time_factor)


class VeritasWatchOnlyIdentity:
    """Tożsamość tylko-do-odczytu (Watch-Only) — Zero seed w pamięci RAM."""
    is_watch_only = True

    def __init__(self, identity_name: str, npub: str = "", taproot_address: str = "",
                 payment_code: str = "", nostr_pubkey_hex: str = "", taproot_pubkey_hex: str = "",
                 bip47_pubkey_hex: str = ""):
        self.identity_name = identity_name
        self.mnemonic = None
        self.passphrase = ""
        self.bip47 = WatchOnlyBIP47Profile(payment_code, bip47_pubkey_hex)
        self.nostr = WatchOnlyNostrProfile(npub, nostr_pubkey_hex)
        self.taproot = WatchOnlyTaprootProfile(taproot_address, taproot_pubkey_hex)

    def to_dict(self, include_private=False) -> dict:
        return {
            "name": self.identity_name,
            "created_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "is_watch_only": True,
            "has_bip39_passphrase": False,
            "bip47_paynym": {
                "payment_code": self.bip47.payment_code,
                "signing_pubkey": self.bip47.signing_xonly_pubkey_bytes.hex() if self.bip47.signing_xonly_pubkey_bytes else ""
            },
            "nostr": {
                "npub": self.nostr.npub,
                "pubkey_hex": self.nostr.pubkey_hex
            },
            "taproot_bond": {
                "address": self.taproot.address,
                "xonly_pubkey": self.taproot.xonly_pubkey_bytes.hex() if self.taproot.xonly_pubkey_bytes else ""
            }
        }



class VeritasIdentityManager:
    """Zarządza zapisywaniem, wczytywaniem i aktywną tożsamością suwerenną."""

    IDENTITIES_DIR = os.path.expanduser("~/.TimechainWidget/identities")

    @classmethod
    def ensure_dir(cls):
        os.makedirs(cls.IDENTITIES_DIR, exist_ok=True)
        return cls.IDENTITIES_DIR

    @classmethod
    def _get_auto_passphrase(cls, for_new_encrypt: bool = True) -> str:
        """Hasło szyfrowania z pliku .keyfile. Nowe zapisy: tylko keyfile (fail-closed).
        Odczyt starych plików może spaść na _legacy_auto_passphrase()."""
        base_path = os.getenv('APPDATA') if sys.platform == 'win32' else os.path.expanduser("~")
        if not base_path:
            base_path = os.path.expanduser("~")
        key_dir = os.path.join(base_path, ".TimechainWidget")
        os.makedirs(key_dir, exist_ok=True)
        key_file = os.path.join(key_dir, ".keyfile")
        
        if os.path.exists(key_file):
            try:
                with open(key_file, 'rb') as f:
                    key_data = f.read().strip()
                if key_data:
                    return base64.b64encode(key_data).decode('ascii')
            except OSError as e:
                logging.error(f"Nie można odczytać .keyfile dla auto-szyfrowania tożsamości: {e}")
        
        if not for_new_encrypt:
            return cls._legacy_auto_passphrase()

        # Generuj nowy klucz jeśli nie istnieje (tylko nowe zapisy)
        new_key = os.urandom(32)
        try:
            fd = os.open(key_file, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
            with os.fdopen(fd, 'wb') as f:
                # FIX (audyt): ten sam plik .keyfile jest współdzielony z
                # ConfigManager._get_fernet_key(), który czyta go SUROWO i podaje
                # wynik bezpośrednio do Fernet() — a Fernet wymaga URL-safe base64
                # (bez '+' i '/'). Standardowy base64.b64encode() mógłby zapisać
                # taki znak (~76% szans na 32 losowych bajtach), co crashowałoby
                # ConfigManager przy starcie z ValueError, jeśli ten plik zostanie
                # utworzony najpierw przez identity_engine.py, a nie ConfigManager.
                f.write(base64.urlsafe_b64encode(new_key))
            _secure_file_permissions(key_file)
            return base64.b64encode(base64.urlsafe_b64encode(new_key)).decode('ascii')
        except FileExistsError:
            with open(key_file, 'rb') as f:
                return base64.b64encode(f.read().strip()).decode('ascii')
        except OSError as e:
            logging.critical(f"Nie można utworzyć .keyfile: {e}. Odmowa zapisu nowej tożsamości (fail-closed).")
            raise RuntimeError(
                "Nie można utworzyć pliku klucza (.keyfile) — nowa tożsamość nie zostanie zaszyfrowana ani zapisana."
            ) from e

    @classmethod
    def _legacy_auto_passphrase(cls) -> str:
        """Tylko do odczytu starych plików zaszyfrowanych derywacją user:host. Nie używać do nowych zapisów."""
        import getpass
        import socket
        raw = f"{getpass.getuser()}:{socket.gethostname()}:VeritasIdentityAutoKey2026"
        return base64.b64encode(hashlib.sha256(raw.encode('utf-8')).digest()).decode('ascii')

    @classmethod
    def create_identity(cls, name: str, mnemonic_phrase: str = None, passphrase: str = "", storage_passphrase: str = None) -> VeritasSovereignIdentity:
        cls.ensure_dir()
        identity = VeritasSovereignIdentity(name, mnemonic_phrase, passphrase)
        
        filename = f"identity_{hashlib.sha256(name.encode('utf-8')).hexdigest()[:8]}.tcidentity"
        filepath = os.path.join(cls.IDENTITIES_DIR, filename)
        data_dict = identity.to_dict(include_private=True)

        # BEZPIECZEŃSTWO: pliki .tcidentity są ZAWSZE szyfrowane.
        # Jeśli użytkownik nie podał storage_passphrase, automatycznie używamy klucza
        # z ~/.TimechainWidget/.keyfile (identyczna logika jak ConfigManager._get_fernet_key).
        if not storage_passphrase:
            storage_passphrase = cls._get_auto_passphrase()
            logging.info(
                f"Tożsamość '{name}' zostanie zaszyfrowana automatycznym kluczem z .keyfile. "
                f"Plik: {filepath}"
            )
        
        encrypted = encrypt_backup_payload(data_dict, storage_passphrase)
        with open(filepath, "wb") as f:
            f.write(encrypted)
        _secure_file_permissions(filepath)
            
        return identity

    @classmethod
    def load_all_identities(cls, storage_passphrase: str = None) -> list:
        try:
            from duress_lock import identities_masked
            if identities_masked():
                return []
        except ImportError:
            pass
        cls.ensure_dir()
        identities = []
        for fname in os.listdir(cls.IDENTITIES_DIR):
            if fname.endswith(".tcidentity") or fname.endswith(".json"):
                fpath = os.path.join(cls.IDENTITIES_DIR, fname)
                try:
                    with open(fpath, "rb") as f:
                        raw = f.read()
                    
                    is_encrypted = (
                        raw[:len(BACKUP_MAGIC_HEADER_V2)] == BACKUP_MAGIC_HEADER_V2 or
                        raw[:len(BACKUP_MAGIC_HEADER)] == BACKUP_MAGIC_HEADER
                    )
                    
                    if not is_encrypted:
                        logging.warning(
                            "Pomijam %s — brak nagłówka VERITAS_BACKUP_V1/V2; "
                            "plaintext (w tym surowy mnemonic) jest odrzucany.",
                            fpath,
                        )
                        continue

                    candidates = []
                    if storage_passphrase:
                        candidates.append(storage_passphrase)
                    else:
                        try:
                            candidates.append(cls._get_auto_passphrase(for_new_encrypt=False))
                        except Exception:
                            pass
                        legacy = cls._legacy_auto_passphrase()
                        if legacy not in candidates:
                            candidates.append(legacy)

                    data = None
                    last_err = None
                    for pass_to_try in candidates:
                        try:
                            data = decrypt_backup_payload(raw, pass_to_try)
                            break
                        except Exception as dec_err:
                            last_err = dec_err
                    if data is None:
                        logging.warning(f"Pomijam zaszyfrowany profil {fpath} — błąd deszyfrowania: {last_err}")
                        continue

                    mnemonic = data.get("mnemonic")
                    name = data.get("name", "Tożsamość")
                    bip39_passphrase = data.get("bip39_passphrase", "")
                    is_watch_only = data.get("is_watch_only", False) or not mnemonic

                    if is_watch_only:
                        paynym_dict = data.get("bip47_paynym", {})
                        nostr_dict = data.get("nostr", {})
                        taproot_dict = data.get("taproot_bond", {})
                        ident = VeritasWatchOnlyIdentity(
                            identity_name=name,
                            npub=nostr_dict.get("npub", ""),
                            taproot_address=taproot_dict.get("address", ""),
                            payment_code=paynym_dict.get("payment_code", ""),
                            nostr_pubkey_hex=nostr_dict.get("pubkey_hex", ""),
                            taproot_pubkey_hex=taproot_dict.get("xonly_pubkey", ""),
                            bip47_pubkey_hex=paynym_dict.get("signing_pubkey", "")
                        )
                        identities.append(ident)
                    elif mnemonic:
                        ident = VeritasSovereignIdentity(name, mnemonic, passphrase=bip39_passphrase)
                        identities.append(ident)
                except Exception as e:
                    logging.error(f"Nie udało się wczytać profilu tożsamości z {fpath}: {e}")
        return identities

    @classmethod
    def import_watch_only_identity(cls, name: str, npub: str = "", taproot_address: str = "",
                                   payment_code: str = "", storage_passphrase: str = None) -> VeritasWatchOnlyIdentity:
        """
        Importuje tożsamość w trybie Watch-Only (Zero Seed w RAM).
        Pozwala na bezpieczne monitorowanie tożsamości i weryfikację na maszynie sieciowej.
        """
        cls.ensure_dir()
        identity = VeritasWatchOnlyIdentity(
            identity_name=name,
            npub=npub,
            taproot_address=taproot_address,
            payment_code=payment_code
        )
        filename = f"watchonly_{hashlib.sha256(name.encode('utf-8')).hexdigest()[:8]}.tcidentity"
        filepath = os.path.join(cls.IDENTITIES_DIR, filename)
        data_dict = identity.to_dict(include_private=False)

        if not storage_passphrase:
            storage_passphrase = cls._get_auto_passphrase()
        encrypted = encrypt_backup_payload(data_dict, storage_passphrase)
        with open(filepath, "wb") as f:
            f.write(encrypted)
        _secure_file_permissions(filepath)
        logging.info(f"[Watch-Only] Zaimportowano tożsamość '{name}' -> {filepath}")
        return identity

    @classmethod
    def execute_panic_wipe(cls, wipe_identities: bool = True, wipe_keyfile: bool = True) -> dict:
        """
        KRYTYCZNA PROCEDURA BEZPIECZEŃSTWA (Panic Wipe).
        Kryptograficznie nadpisuje plik .keyfile (3 przebiegi: 0x00, 0xFF, urandom)
        i usuwa zaszyfrowane pliki tożsamości.
        """
        results = {"keyfile_wiped": False, "identities_removed": 0}
        # FIX (audyt V3/R1): na Windows klucz może żyć w katalogu z APPDATA *lub* w
        # katalogu domowym (różne ścieżki uruchomienia / testy monkeypatchujące HOME).
        # Wipe musi objąć WSZYSTKIE znane lokalizacje — fail-closed, bez pozostawiania
        # żywego klucza w żadnej z nich.
        candidates = []
        appdata = os.getenv('APPDATA')
        if sys.platform == 'win32' and appdata:
            candidates.append(os.path.join(appdata, ".TimechainWidget", ".keyfile"))
        candidates.append(os.path.join(os.path.expanduser("~"), ".TimechainWidget", ".keyfile"))
        seen = set()
        key_files = []
        for kf in candidates:
            norm = os.path.normpath(kf)
            if norm not in seen:
                seen.add(norm)
                key_files.append(norm)

        # 1. Bezpieczne zniszczenie .keyfile (3 przebiegi: 0x00, 0xFF, urandom) + USUNIĘCIE
        wiped_any = False
        for key_file in key_files:
            if not (wipe_keyfile and os.path.exists(key_file)):
                continue
            try:
                length = os.path.getsize(key_file)
                with open(key_file, "wb") as f:
                    f.write(b"\x00" * max(length, 64))
                    f.flush()
                    os.fsync(f.fileno())
                with open(key_file, "wb") as f:
                    f.write(b"\xff" * max(length, 64))
                    f.flush()
                    os.fsync(f.fileno())
                with open(key_file, "wb") as f:
                    f.write(os.urandom(max(length, 64)))
                    f.flush()
                    os.fsync(f.fileno())
                os.remove(key_file)
                wiped_any = True
            except Exception as e:
                logging.error(f"[Panic Wipe] Błąd niszczenia .keyfile ({key_file}): {e}")
        if wipe_keyfile:
            results["keyfile_wiped"] = wiped_any

        # 2. Usunięcie tożsamości
        if wipe_identities and os.path.exists(cls.IDENTITIES_DIR):
            for fname in os.listdir(cls.IDENTITIES_DIR):
                if fname.endswith(".tcidentity") or fname.endswith(".json"):
                    fpath = os.path.join(cls.IDENTITIES_DIR, fname)
                    try:
                        size = os.path.getsize(fpath)
                        if size:
                            with open(fpath, "r+b") as f:
                                f.write(os.urandom(size))
                                f.flush()
                                os.fsync(f.fileno())
                        os.remove(fpath)
                        results["identities_removed"] += 1
                    except Exception:
                        pass
        return results

    @classmethod
    def export_identity_card(cls, identity: VeritasSovereignIdentity, target_filepath: str):
        with open(target_filepath, "w", encoding="utf-8") as f:
            json.dump(identity.to_dict(include_private=False), f, indent=2, ensure_ascii=False)
        return target_filepath

    @classmethod
    def create_encrypted_backup(cls, passphrase: str, target_filepath: str, config_data: dict = None) -> str:
        """Tworzy bezpieczny, zaszyfrowany plik kopii zapasowej (.tcbackup) ze wszystkimi tożsamościami suwerennymi i konfiguracją."""
        cls.ensure_dir()
        identities_list = cls.load_all_identities()
        if not identities_list:
            raise ValueError("Brak tożsamości w bazie danych do wyeksportowania!")

        backup_payload = {
            "version": "veritas_backup_v1",
            "created_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "identities_count": len(identities_list),
            "identities": [ident.to_dict(include_private=True) for ident in identities_list],
            "app_config": config_data or {}
        }

        cipher_bytes = encrypt_backup_payload(backup_payload, passphrase)
        with open(target_filepath, "wb") as f:
            f.write(cipher_bytes)
        return target_filepath

    @classmethod
    def restore_encrypted_backup(cls, passphrase: str, source_filepath: str) -> list:
        """Odszyfrowuje i bezpiecznie odzyskuje tożsamości suwerenne z szyfrowanego pliku kopii zapasowej."""
        cls.ensure_dir()
        with open(source_filepath, "rb") as f:
            cipher_bytes = f.read()

        data = decrypt_backup_payload(cipher_bytes, passphrase)
        identities_raw = data.get("identities", [])
        if not identities_raw:
            raise ValueError("Plik kopii zapasowej nie zawiera żadnych profilów tożsamości!")

        restored_identities = []
        for item in identities_raw:
            name = item.get("name", "Zaimportowana Tożsamość")
            mnemonic = item.get("mnemonic")
            bip39_passphrase = item.get("bip39_passphrase", "")
            if mnemonic:
                ident = cls.create_identity(name, mnemonic, passphrase=bip39_passphrase)
                restored_identities.append(ident)

        return restored_identities

