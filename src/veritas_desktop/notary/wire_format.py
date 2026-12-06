# -*- coding: utf-8 -*-
"""
Veritas Protocol — P2P Wire Format (msgpack + Blake2b-256)
==========================================================
Kanoniczna serializacja wiadomości P2P protokołu Veritas.
Wszystkie moduły P2P (gossip, peer_discovery, mesh_transport) używają
tego formatu jako jedynej warstwy wire.

Format wiadomości:
  [4B LE length] [NIBBLE version:4 | type:4] [payload msgpack] [4B Blake2b-256 checksum]

Checksum = Blake2b-256("veritas-msg-v1" || version || type || payload)[:4]
"""

import hashlib
import hmac
import json
import struct
import time
from typing import Any, Dict, Optional, Tuple

try:
    import msgpack
    HAS_MSGPACK = True
except ImportError:
    HAS_MSGPACK = False

try:
    import veritas_core as _vc
    HAS_RUST_CORE = True
except ImportError:
    try:
        import sys
        from veritas_desktop._paths import rust_core_dir
        for _p in (str(rust_core_dir()),):
            if _p not in sys.path:
                sys.path.insert(0, _p)
        import veritas_core as _vc
        HAS_RUST_CORE = True
    except Exception:
        _vc = None
        HAS_RUST_CORE = False

# ── Protocol Constants ──────────────────────────────────────────────

WIRE_VERSION = 1
WIRE_MAGIC = b"veritas-msg-v1"
WIRE_MAX_MESSAGE_BYTES = 65536  # 64 KB hard ceiling per message

# Message types (4-bit nibble, max 15)
MSG_COMPACT_TIP = 0x01
MSG_SEAL_ATTEST = 0x02
MSG_PEER_ANNOUNCE = 0x03
MSG_PEER_QUERY = 0x04
MSG_PEER_REPLY = 0x05
MSG_HANDSHAKE_INIT = 0x06
MSG_HANDSHAKE_ACK = 0x07
MSG_PING = 0x08
MSG_PONG = 0x09
MSG_ERROR = 0x0F

MSG_TYPE_NAMES = {
    MSG_COMPACT_TIP: "COMPACT_TIP",
    MSG_SEAL_ATTEST: "SEAL_ATTEST",
    MSG_PEER_ANNOUNCE: "PEER_ANNOUNCE",
    MSG_PEER_QUERY: "PEER_QUERY",
    MSG_PEER_REPLY: "PEER_REPLY",
    MSG_HANDSHAKE_INIT: "HANDSHAKE_INIT",
    MSG_HANDSHAKE_ACK: "HANDSHAKE_ACK",
    MSG_PING: "PING",
    MSG_PONG: "PONG",
    MSG_ERROR: "ERROR",
}


# ── Blake2b-256 Checksum ────────────────────────────────────────────

def blake2b_checksum(version: int, msg_type: int, payload_bytes: bytes) -> bytes:
    """
    Oblicza 4-bajtowy checksum wiadomości P2P.
    checksum = Blake2b-256(WIRE_MAGIC || version_nibble || type_nibble || payload)[:4]
    """
    if HAS_RUST_CORE and hasattr(_vc, "py_compute_wire_checksum"):
        try:
            return bytes(_vc.py_compute_wire_checksum(version, msg_type, payload_bytes))
        except Exception:
            pass

    h = hashlib.blake2b(digest_size=32, person=WIRE_MAGIC)
    h.update(bytes([((version & 0x0F) << 4) | (msg_type & 0x0F)]))
    h.update(payload_bytes)
    return h.digest()[:4]


# ── Encode / Decode ─────────────────────────────────────────────────

def encode_message(msg_type: int, payload: Dict[str, Any],
                   version: int = WIRE_VERSION) -> bytes:
    """
    Koduje wiadomość P2P do formatu binarnego.
    Zwraca: [4B length LE] [1B header] [payload msgpack] [4B checksum]
    """
    if not HAS_MSGPACK:
        raise ImportError("Brak biblioteki 'msgpack'. Zainstaluj: pip install msgpack")

    payload_bytes = msgpack.packb(payload, use_bin_type=True, strict_types=True)

    if HAS_RUST_CORE and hasattr(_vc, "py_pack_wire_frame"):
        try:
            return bytes(_vc.py_pack_wire_frame(version, msg_type, payload_bytes))
        except Exception:
            pass

    checksum = blake2b_checksum(version, msg_type, payload_bytes)

    header_byte = ((version & 0x0F) << 4) | (msg_type & 0x0F)
    body = bytes([header_byte]) + payload_bytes + checksum
    length_prefix = struct.pack('<I', len(body))

    return length_prefix + body


def decode_message(raw: bytes) -> Optional[Tuple[int, int, Dict[str, Any], bool]]:
    """
    Dekoduje wiadomość P2P z bufora.
    Zwraca (version, msg_type, payload, checksum_valid) lub None jeśli za krótki.
    """
    if not HAS_MSGPACK:
        raise ImportError("Brak biblioteki 'msgpack'.")

    if len(raw) < 9:  # 4B length + 1B header + min 0B payload + 4B checksum
        return None

    length = struct.unpack('<I', raw[:4])[0]
    if length > WIRE_MAX_MESSAGE_BYTES:
        return None

    body = raw[4:4 + length]
    if len(body) < 5:  # header + 4B checksum minimum
        return None

    header_byte = body[0]
    version = (header_byte >> 4) & 0x0F
    msg_type = header_byte & 0x0F

    payload_bytes = body[1:-4]
    received_checksum = body[-4:]

    expected_checksum = blake2b_checksum(version, msg_type, payload_bytes)
    checksum_valid = hmac.compare_digest(received_checksum, expected_checksum)
    if not checksum_valid:
        return None

    try:
        payload = msgpack.unpackb(payload_bytes, raw=False)
    except Exception:
        return None
    if not isinstance(payload, dict):
        return None

    return (version, msg_type, payload, True)


def decode_stream(buf: bytes) -> Tuple[bytes, list]:
    """
    Dekoduje wiele wiadomości z bufora strumieniowego.
    Zwraca (remaining_bytes, list_of_decoded_messages).
    Każdy element listy to (version, msg_type, payload, checksum_valid).
    """
    messages = []
    offset = 0

    while offset + 4 <= len(buf):
        length = struct.unpack('<I', buf[offset:offset + 4])[0]
        if length > WIRE_MAX_MESSAGE_BYTES:
            break

        total = 4 + length
        if offset + total > len(buf):
            break

        chunk = buf[offset:offset + total]
        decoded = decode_message(chunk)
        if decoded is not None:
            messages.append(decoded)
        offset += total

    return buf[offset:], messages


# ── Convenience: common payloads ────────────────────────────────────

def make_compact_tip(chain: str, height: int, block_hash: str,
                     short_txids: list, timestamp: float = 0) -> Dict[str, Any]:
    """Tworzy payload MSG_COMPACT_TIP (BIP-152-inspired)."""
    return {
        "chain": chain,          # "A" lub "B"
        "height": height,
        "hash": block_hash,      # 64-znakowy hex (little-endian)
        "short_txids": short_txids,  # lista 6-bajtowych short IDs
        "ts": timestamp or time.time(),
    }


def make_seal_attest(seal_id: str, chain: str, height: int,
                     block_hash: str, signer_pubkey: str,
                     voice_power: float = 0.0,
                     glyph: str = "") -> Dict[str, Any]:
    """Ramka v1: bez podpisu. Odbiorca przyjmuje ją tylko jako „bez autora”."""
    return {
        "v": 1,
        "seal_id": seal_id,
        "chain": chain,
        "height": height,
        "hash": block_hash,
        "signer": signer_pubkey,
        "vp": voice_power,
        "glyph": glyph,
        "ts": time.time(),
    }


def seal_canonical_bytes(payload: Dict[str, Any]) -> bytes:
    """Bajty podpisu. vp, sig i signer nie wchodzą — vp liczy odbiorca."""
    body = {
        "seal_id": str(payload.get("seal_id", "")),
        "chain": str(payload.get("chain", "")),
        "height": int(payload.get("height") or 0),
        "hash": str(payload.get("hash", "")),
        "glyph": str(payload.get("glyph", "")),
        "ts": payload.get("ts"),
    }
    return json.dumps(body, sort_keys=True, separators=(",", ":")).encode("utf-8")


def sign_seal_attest(payload: Dict[str, Any], taproot_profile) -> Dict[str, Any]:
    """Ramka v2: signer = x-only, sig nad kanonicznymi bajtami."""
    from identity_engine import sign_veritas_v1

    signed = dict(payload)
    signed["v"] = 2
    signed["signer"] = taproot_profile.xonly_pubkey_bytes.hex()
    signed["sig"] = sign_veritas_v1(taproot_profile, seal_canonical_bytes(signed), "mesh-seal")
    return signed


def accept_seal_attest(payload: Dict[str, Any]) -> Dict[str, Any]:
    """v2 bez poprawnego podpisu odpada. v1 bez sig wchodzi jako brak autora.

    Wartość vp z sieci jest odrzucana. Odbiorca nie podstawia jej jako własnej.
    """
    if not isinstance(payload, dict):
        return {"accepted": False, "auth": "rejected", "reason": "payload nie jest mapą", "vp": None}
    sig = str(payload.get("sig") or "").strip()
    version = int(payload.get("v") or (2 if sig else 1))
    if version >= 2 or sig:
        signer = str(payload.get("signer") or "").strip()
        if not sig or len(signer) != 64:
            return {"accepted": False, "auth": "rejected", "reason": "ramka v2 bez podpisu albo signer nie jest x-only", "vp": None}
        from identity_engine import verify_schnorr_signature
        checked = verify_schnorr_signature(
            signer,
            seal_canonical_bytes(payload),
            sig,
            scheme="veritas/mesh-seal/v1",
            context="mesh-seal",
        )
        if not checked[0]:
            return {"accepted": False, "auth": "rejected", "reason": checked[1], "vp": None, "signer": signer}
        return {
            "accepted": True,
            "auth": "author",
            "signer": signer,
            "vp": None,
            "seal_id": payload.get("seal_id"),
            "reason": "",
        }
    return {
        "accepted": True,
        "auth": "no-author",
        "signer": "",
        "vp": None,
        "seal_id": payload.get("seal_id"),
        "reason": "ramka v1 bez podpisu — nie jest uwierzytelnioną pieczęcią",
    }


def make_peer_announce(node_id: str, npub: str,
                       chain_a_height: int, chain_b_height: int,
                       chain_a_hash: str, chain_b_hash: str,
                       capabilities: list = None,
                       address: str = "") -> Dict[str, Any]:
    """Tworzy payload MSG_PEER_ANNOUNCE."""
    return {
        "node_id": node_id,
        "npub": npub,
        "h_a": chain_a_height,
        "h_b": chain_b_height,
        "hash_a": chain_a_hash,
        "hash_b": chain_b_hash,
        "caps": capabilities or ["seal", "tip"],
        "addr": address,
        "ts": time.time(),
    }


def make_peer_query(query_type: str = "peers", chain: str = "",
                    max_results: int = 25) -> Dict[str, Any]:
    """Tworzy payload MSG_PEER_QUERY."""
    return {
        "q": query_type,  # "peers" | "seals" | "tips"
        "chain": chain,
        "limit": max_results,
        "ts": time.time(),
    }


def make_error(code: int, message: str) -> Dict[str, Any]:
    """Tworzy payload MSG_ERROR."""
    return {"code": code, "msg": message, "ts": time.time()}
