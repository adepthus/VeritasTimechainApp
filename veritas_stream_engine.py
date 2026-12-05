# -*- coding: utf-8 -*-
"""
Veritas Protocol — Cryptographic Streaming & Rolling Timechain Engine (VSAF v1.0)
==================================================================================
Zapewnia bezpieczne, szyfrowane i uwierzytelnione strumieniowanie danych (audio,
wideo, fale mózgowe BCI, logi NPU) ze stałym narzutem pamięci RAM (O(1)).
"""

import os
import json
import struct
import hashlib
import time
from typing import Generator, Optional, Tuple, Dict, Any

# Nowe sesje: HKDF-SHA512 (RFC 5869), scheme "hkdf-sha512-v1".
# Salt (stały, publiczny, ten sam co dotychczasowa ścieżka HKDF): b"veritas-stream-v1".
# info: b"veritas/stream/" || context. IKM: master_key || stream_id. Długość: 32.
# Jedna implementacja: entropy_engine.hkdf_sha512 — bez drugiego HKDF.
# Legacy, nie KDF: "sha512-concat" oraz jawny alias "sha512-concat-v1"
# = SHA-512(master ‖ stream_id ‖ context)[:32]. Tylko odczyt starych strumieni.
KDF_CONCAT = "sha512-concat"        # historyczny identyfikator zapisany w nagłówkach
KDF_CONCAT_V1 = "sha512-concat-v1"  # jawna nazwa tej samej ścieżki legacy
KDF_HKDF = "hkdf-sha512-v1"         # domyślny scheme nowych sesji
_LEGACY_CONCAT_KDFS = frozenset({KDF_CONCAT, KDF_CONCAT_V1})

try:
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    HAS_AESGCM = True
except ImportError:
    HAS_AESGCM = False
    raise ImportError("Wymagana jest biblioteka 'cryptography' (pip install cryptography).")


# ── Stałe Protokołu VSAF v1.0 ──────────────────────────────────────────────────
VSAF_MAGIC = b"VSAF_L3\x01"       # 8 bajtów: Magiczny nagłówek Veritas Streaming Format v1
CHUNK_SIZE_DEFAULT = 64 * 1024   # 64 KB na ramkę (optymalne pod I/O i cache CPU)
GENESIS_STREAM_HASH = b"\x00" * 32


def _parse_manifest_bytes(manifest_bytes: bytes) -> Dict[str, Any]:
    text = manifest_bytes.decode("utf-8")
    try:
        parsed = json.loads(text)
        if isinstance(parsed, dict):
            return parsed
    except Exception:
        pass
    # Stare nagłówki: str(dict). Nowe zapisy idą przez json.dumps.
    try:
        import ast
        parsed = ast.literal_eval(text)
        if isinstance(parsed, dict):
            return parsed
    except Exception:
        pass
    return {"raw": text}


def derive_stream_session_key(master_key: bytes, stream_id: bytes, context: str, kdf: str = KDF_HKDF) -> bytes:
    """32 bajty klucza AES-256 sesji strumienia.

    Domyślnie, wyłącznie dla nowych sesji: ``hkdf-sha512-v1``.
    To HKDF-SHA512 (RFC 5869) przez :func:`entropy_engine.hkdf_sha512`
    — ta sama funkcja co dotychczasowa jawna ścieżka HKDF, bez drugiej
    implementacji. Salt: ``b"veritas-stream-v1"``. info:
    ``b"veritas/stream/" || context`` (UTF-8). IKM: ``master_key || stream_id``.
    Długość: 32 bajty.

    ``sha512-concat`` i alias ``sha512-concat-v1`` są przestarzałe.
    To nie jest KDF, tylko ``SHA-512(master ‖ stream_id ‖ context)[:32]``.
    Wybierane wyłącznie, gdy nagłówek niesie ten scheme albo gdy stary
    nagłówek nie ma pola ``kdf``. Nie przeliczaj takich strumieni przez HKDF.
    """
    ctx = str(context).encode("utf-8")
    scheme = KDF_HKDF if kdf is None else str(kdf)
    # sha512-concat / sha512-concat-v1 oraz każdy inny nie-HKDF (stare nagłówki).
    # Ciche przejście na HKDF złamałoby odczyt takiego strumienia.
    if scheme in _LEGACY_CONCAT_KDFS or scheme != KDF_HKDF:
        return hashlib.sha512(master_key + stream_id + ctx).digest()[:32]
    from entropy_engine import hkdf_sha512
    return hkdf_sha512(
        master_key + stream_id,
        32,
        salt=b"veritas-stream-v1",
        info=b"veritas/stream/" + ctx,
    )


class VeritasStreamEncryptor:
    """
    Koder strumienia kryptograficznego z ciągłym uwierzytelnianiem i rolling hashem.
    """

    def __init__(self, master_key: bytes, stream_context_name: str = "VeritasLiveStream"):
        if len(master_key) != 32:
            raise ValueError("Klucz główny musi mieć dokładnie 32 bajty (AES-256).")
        
        self.master_key = master_key
        self.stream_context = stream_context_name
        self.stream_id = os.urandom(16)        # Unikalny ID sesji strumieniowej
        self.base_nonce = os.urandom(8)        # 8 bajtów bazy dla 12-bajtowego nonce
        self.chunk_seq = 0
        self.rolling_hash = GENESIS_STREAM_HASH
        self.is_closed = False
        
        # Nowe sesje: hkdf-sha512-v1. write_header nadpisuje, gdy manifest
        # poda inny kdf (w tym legacy sha512-concat / sha512-concat-v1).
        self.session_key = derive_stream_session_key(
            self.master_key, self.stream_id, self.stream_context, KDF_HKDF
        )
        self.aesgcm = AESGCM(self.session_key)

    def write_header(self, telemetry_manifest: Dict[str, Any]) -> bytes:
        """
        Generuje nagłówek strumienia zawierający manifest i unikalne parametry sesji.
        """
        manifest_copy = dict(telemetry_manifest)
        if "context" not in manifest_copy:
            manifest_copy["context"] = self.stream_context
        manifest_copy.setdefault("kdf", KDF_HKDF)
        kdf = str(manifest_copy.get("kdf") or KDF_HKDF)
        self.stream_context = str(manifest_copy.get("context") or self.stream_context)
        self.session_key = derive_stream_session_key(
            self.master_key, self.stream_id, self.stream_context, kdf
        )
        self.aesgcm = AESGCM(self.session_key)
        manifest_json = json.dumps(
            manifest_copy, sort_keys=True, ensure_ascii=False, separators=(",", ":")
        ).encode("utf-8")
        # Format: MAGIC(8B) | STREAM_ID(16B) | BASE_NONCE(8B) | MANIFEST_LEN(2B) | MANIFEST_DATA
        header = bytearray(VSAF_MAGIC)
        header.extend(self.stream_id)
        header.extend(self.base_nonce)
        header.extend(struct.pack(">H", len(manifest_json)))
        header.extend(manifest_json)
        
        # Aktualizacja rolling hasha o nagłówek
        self.rolling_hash = hashlib.sha256(self.rolling_hash + header).digest()
        return bytes(header)

    def process_chunk(self, raw_data: bytes, is_final: bool = False,
                      live_blockheight: int = 0, swatch_beat: str = "@000",
                      bci_attention: float = 1.0) -> bytes:
        """
        Szyfruje i pieczętuje pojedynczy fragment danych z wstrzyknięciem telemetrii do AAD.
        """
        if self.is_closed:
            raise RuntimeError("Strumień został już zamknięty flagą IS_FINAL!")
        
        if is_final:
            self.is_closed = True

        # 1. Konstrukcja unikalnego 12-bajtowego Nonce: BASE_NONCE(8B) || CHUNK_SEQ(4B)
        nonce = self.base_nonce + struct.pack(">I", self.chunk_seq)
        
        # 2. Konstrukcja Danych Uwierzytelnionych (AAD)
        # Chroni metadane, kolejność i stan końcowy przed manipulacją
        swatch_clean = swatch_beat.replace("@", "").strip()[:4]
        aad = bytearray()
        aad.extend(self.stream_id)
        aad.extend(struct.pack(">I", self.chunk_seq))
        aad.append(0x01 if is_final else 0x00)
        aad.extend(struct.pack(">I", live_blockheight))
        aad.extend(swatch_clean.encode('ascii').ljust(4, b"\x00"))
        aad.extend(struct.pack(">f", float(bci_attention)))
        aad_bytes = bytes(aad)

        # 3. Szyfrowanie AEAD z uwierzytelnieniem AAD
        ciphertext_with_tag = self.aesgcm.encrypt(nonce, raw_data, aad_bytes)
        
        # 4. Aktualizacja kroczącego skrótu Timechain
        chunk_digest = hashlib.sha256(ciphertext_with_tag + aad_bytes).digest()
        self.rolling_hash = hashlib.sha256(self.rolling_hash + chunk_digest).digest()

        # 5. Budowa ramki wyjściowej:
        # SEQ(4B) | FLAGS(1B) | BLOCK(4B) | AAD_EXTRA(8B) | DATA_LEN(4B) | CIPHERTEXT+TAG
        frame = bytearray()
        frame.extend(struct.pack(">I", self.chunk_seq))
        frame.append(0x01 if is_final else 0x00)
        frame.extend(struct.pack(">I", live_blockheight))
        frame.extend(swatch_clean.encode('ascii').ljust(4, b"\x00"))
        frame.extend(struct.pack(">f", float(bci_attention)))
        frame.extend(struct.pack(">I", len(ciphertext_with_tag)))
        frame.extend(ciphertext_with_tag)

        self.chunk_seq += 1
        return bytes(frame)

    def get_current_rolling_hash_hex(self) -> str:
        """Zwraca bieżący skrót stanu strumienia do zakotwiczenia na Bitcoinie / Nostr."""
        return self.rolling_hash.hex()


class VeritasStreamDecryptor:
    """
    Odszyfrowuje i weryfikuje strumień w locie z natychmiastowym przerwaniem przy błędzie (Fail-Closed).
    """

    def __init__(self, master_key: bytes, stream_context_name: str = "VeritasLiveStream"):
        self.master_key = master_key
        self.stream_context = stream_context_name
        self.stream_id = None
        self.base_nonce = None
        self.expected_seq = 0
        self.rolling_hash = GENESIS_STREAM_HASH
        self.aesgcm = None
        self.header_parsed = False
        self.is_stream_finished = False

    def parse_header(self, stream_bytes_prefix: bytes) -> Tuple[int, Dict[str, Any]]:
        """
        Parsuje nagłówek i inicjalizuje sesję. Zwraca liczbę zużytych bajtów i manifest.
        """
        magic_len = len(VSAF_MAGIC)
        if stream_bytes_prefix[:magic_len] != VSAF_MAGIC:
            raise ValueError("Nieprawidłowy nagłówek! To nie jest strumień Veritas VSAF.")

        offset = magic_len
        self.stream_id = stream_bytes_prefix[offset:offset+16]
        offset += 16
        self.base_nonce = stream_bytes_prefix[offset:offset+8]
        offset += 8
        
        manifest_len = struct.unpack(">H", stream_bytes_prefix[offset:offset+2])[0]
        offset += 2
        manifest_bytes = stream_bytes_prefix[offset:offset+manifest_len]
        offset += manifest_len

        manifest = _parse_manifest_bytes(manifest_bytes)

        ctx_str = manifest.get("context", self.stream_context) if isinstance(manifest, dict) else self.stream_context
        self.stream_context = ctx_str
        # Brak pola kdf = stary strumień: sha512-concat, nigdy ciche HKDF.
        kdf = manifest.get("kdf", KDF_CONCAT) if isinstance(manifest, dict) else KDF_CONCAT
        if not kdf:
            kdf = KDF_CONCAT

        self.session_key = derive_stream_session_key(
            self.master_key, self.stream_id, str(ctx_str), str(kdf)
        )
        self.aesgcm = AESGCM(self.session_key)

        # Aktualizacja rolling hasha
        header_raw = stream_bytes_prefix[:offset]
        self.rolling_hash = hashlib.sha256(self.rolling_hash + header_raw).digest()
        self.header_parsed = True

        return offset, manifest

    def process_frame(self, frame_bytes: bytes) -> Tuple[bytes, Dict[str, Any]]:
        """
        Weryfikuje kryptograficznie i odszyfrowuje pojedynczą ramkę strumienia.
        """
        if not self.header_parsed:
            raise RuntimeError("Należy najpierw sparsować nagłówek strumienia!")

        if self.is_stream_finished:
            raise RuntimeError("Odebrano dane po ramce końcowej IS_FINAL!")

        offset = 0
        seq = struct.unpack(">I", frame_bytes[offset:offset+4])[0]
        offset += 4
        is_final_byte = frame_bytes[offset]
        is_final = (is_final_byte == 0x01)
        offset += 1
        blockheight = struct.unpack(">I", frame_bytes[offset:offset+4])[0]
        offset += 4
        swatch_raw = frame_bytes[offset:offset+4].decode('ascii', errors='replace').rstrip("\x00")
        offset += 4
        bci_attention = struct.unpack(">f", frame_bytes[offset:offset+4])[0]
        offset += 4
        data_len = struct.unpack(">I", frame_bytes[offset:offset+4])[0]
        offset += 4
        ciphertext_with_tag = frame_bytes[offset:offset+data_len]

        # 1. Rygorystyczna kontrola sekwencji (Anty-Reordering)
        if seq != self.expected_seq:
            raise ValueError(f"Naruszenie integralności strumienia! Oczekiwano ramki #{self.expected_seq}, otrzymano #{seq}.")

        # 2. Rekonstrukcja Nonce i AAD
        nonce = self.base_nonce + struct.pack(">I", seq)
        aad = bytearray()
        aad.extend(self.stream_id)
        aad.extend(struct.pack(">I", seq))
        aad.append(0x01 if is_final else 0x00)
        aad.extend(struct.pack(">I", blockheight))
        aad.extend(swatch_raw.encode('ascii').ljust(4, b"\x00"))
        aad.extend(struct.pack(">f", float(bci_attention)))
        aad_bytes = bytes(aad)

        # 3. Deszyfrowanie i weryfikacja uwierzytelnienia (Auth Tag)
        try:
            plaintext = self.aesgcm.decrypt(nonce, ciphertext_with_tag, aad_bytes)
        except Exception as auth_err:
            raise ValueError(f"BŁĄD UWIEŻYTELNIENIA RAMKI #{seq}! Szyfrogram został zmodyfikowany lub podrobiony: {auth_err}")

        # 4. Aktualizacja rolling hasha
        chunk_digest = hashlib.sha256(ciphertext_with_tag + aad_bytes).digest()
        self.rolling_hash = hashlib.sha256(self.rolling_hash + chunk_digest).digest()

        if is_final:
            self.is_stream_finished = True

        self.expected_seq += 1
        
        telemetry = {
            "seq": seq,
            "is_final": is_final,
            "blockheight": blockheight,
            "swatch_beat": f"@{swatch_raw}",
            "bci_attention": round(bci_attention, 2),
            "rolling_hash": self.rolling_hash.hex()
        }
        return plaintext, telemetry