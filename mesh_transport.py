# -*- coding: utf-8 -*-
"""
Veritas Protocol — Mesh Transport (v2.0)
========================================
Szyfrowany transport P2P inspirowany BIP-324 (V2 P2P) dla Veritas Mesh.

Handshake: Noise NK-style (X25519), ramki handshake: [4B len LE][8B nonce LE][msg][16B Blake2b MAC]
Transport: [4B len LE][1B MESH_FRAME_VERSION][8B counter LE][ChaCha20-Poly1305(ciphertext||tag)]
           AAD = version || counter; nonce AEAD = 4B zero || 8B counter LE (ścisły licznik per kierunek)
Keys:      X25519 ECDH + HKDF (SHA-512) per-session ephemeral keys

Architektura spersonalizowanych węzłów:
  - Każdy węzół Veritas ma unikalny ephemeral X25519 keypair na sesję
  - Handshake NK: initiator może przypiąć statyczny klucz respondenta (remote_pub) — niezgodność = zerwanie
  - Po handshake: każda ramka szyfrowana AEAD, licznik chroni przed replay/reorder
  - Połączenia przychodzące tylko z adresów znanych PeerRegistry (+ loopback)

BIP-110 compat: Zero on-chain danych w warstwie transportu.
Wszystkie wiadomości to czysty P2P gossip.
"""

from collections import deque
import hashlib
import hmac
import logging
import os
import socket
import struct
import threading
import time
from typing import Any, Deque, Dict, List, Optional, Tuple

from wire_format import (
    encode_message, decode_message, decode_stream,
    MSG_HANDSHAKE_INIT, MSG_HANDSHAKE_ACK, MSG_PING, MSG_PONG, MSG_SEAL_ATTEST,
    WIRE_VERSION,
)

# ── Constants ────────────────────────────────────────────────────────

MESH_VERSION = "3.0"
MESH_FRAME_VERSION = 3
MESH_PORT = VERITAS_DEFAULT_PORT = 18333
MESH_DH_CURVE = "X25519"
MESH_TIMEOUT_S = 10
MESH_MAX_FRAME_BYTES = 65536
MESH_KEEPALIVE_S = 30
MESH_AEAD_TAG_BYTES = 16
MESH_SEAL_INBOX_MAXLEN = 1000
_MESH_COUNTER_MAX = (1 << 64) - 1
_LOOPBACK_HOSTS = frozenset({"127.0.0.1", "::1", "localhost"})


class MeshCurveError(Exception):
    """Błąd operacji kryptograficznych na krzywej X25519 w warstwie Mesh."""
    pass


# Noise NK pattern (X25519 ECDH + HKDF):
# -> e
# <- e, ee, s, es
# -> s, se
# This provides: forward secrecy, authentication, confidentiality

# v3: transport AEAD (ChaCha20-Poly1305). Zmiana prologu celowo zrywa handshake z peerami v2 (plaintext).
NOISE_PROLOGUE = b"VeritasMeshNoiseNKv3_X25519_ChaChaPoly\x00"


# ── Key Helpers ──────────────────────────────────────────────────────

def _x25519_generate_keypair() -> Tuple[bytes, bytes]:
    """Generuje parę kluczy X25519 (32B private, 32B public)."""
    try:
        from cryptography.hazmat.primitives.asymmetric.x25519 import (
            X25519PrivateKey, X25519PublicKey
        )
        from cryptography.hazmat.primitives import serialization
        priv = X25519PrivateKey.generate()
        pub = priv.public_key()
        if hasattr(priv, "private_bytes_raw"):
            priv_raw = priv.private_bytes_raw()
        else:
            priv_raw = priv.private_bytes(
                encoding=serialization.Encoding.Raw,
                format=serialization.PrivateFormat.Raw,
                encryption_algorithm=serialization.NoEncryption()
            )
        if hasattr(pub, "public_bytes_raw"):
            pub_raw = pub.public_bytes_raw()
        else:
            pub_raw = pub.public_bytes(
                encoding=serialization.Encoding.Raw,
                format=serialization.PublicFormat.Raw
            )
        return (priv_raw, pub_raw)
    except Exception as e:
        raise MeshCurveError(f"X25519 key generation failed: {e}") from e


def _x25519_shared_secret(priv_bytes: bytes, peer_pub_bytes: bytes) -> bytes:
    """Oblicza shared secret X25519 (32B)."""
    if not isinstance(priv_bytes, (bytes, bytearray)) or len(priv_bytes) != 32:
        raise MeshCurveError(f"Invalid private key length for X25519 ({len(priv_bytes) if hasattr(priv_bytes, '__len__') else 0} B, expected 32 B)")
    if not isinstance(peer_pub_bytes, (bytes, bytearray)) or len(peer_pub_bytes) != 32:
        raise MeshCurveError(f"Invalid public key length for X25519 ({len(peer_pub_bytes) if hasattr(peer_pub_bytes, '__len__') else 0} B, expected 32 B)")
    try:
        from cryptography.hazmat.primitives.asymmetric.x25519 import (
            X25519PrivateKey, X25519PublicKey
        )
        priv = X25519PrivateKey.from_private_bytes(bytes(priv_bytes))
        pub = X25519PublicKey.from_public_bytes(bytes(peer_pub_bytes))
        return priv.exchange(pub)
    except Exception as e:
        raise MeshCurveError(f"X25519 ECDH exchange failed: {e}") from e


def _hkdf_sha512(ikm: bytes, salt: bytes, info: bytes, length: int = 32) -> bytes:
    """HKDF-SHA-512 (RFC 5869) — single-shot mode."""
    if not salt:
        salt = b"\x00" * 64
    prk = hmac.new(salt, ikm, hashlib.sha512).digest()
    t = b""
    okm = b""
    counter = 1
    while len(okm) < length:
        t = hmac.new(prk, t + info + bytes([counter]), hashlib.sha512).digest()
        okm += t
        counter += 1
    return okm[:length]


def _blake2b_mac(key: bytes, data: bytes) -> bytes:
    """Blake2b-256 keyed MAC (16B truncated)."""
    return hashlib.blake2b(data, digest_size=16, key=key).digest()


def _verify_blake2b_mac(key: bytes, data: bytes, expected_mac: bytes) -> bool:
    """Constant-time Blake2b MAC verification."""
    computed = _blake2b_mac(key, data)
    return hmac.compare_digest(computed, expected_mac[:16])


# ── Noise NK Handshake ──────────────────────────────────────────────

class NoiseHandshake:
    """
    Noise NK handshake implementation for Veritas Mesh.

    Simplified NK pattern for secp256k1 / X25519:
      -> e                     (initiator ephemeral)
      <- e, ee, s, es          (responder ephemeral + shared secrets)
      -> s, se                  (initiator static + shared secret)

    After handshake:
      - session_keys derived from HKDF-SHA512
      - bidirectional encrypted channel with counter nonces
    """

    def __init__(self, is_initiator: bool = True,
                 static_priv: Optional[bytes] = None,
                 static_pub: Optional[bytes] = None,
                 remote_pub: Optional[bytes] = None):
        self.is_initiator = is_initiator

        # Static keypair (long-term identity)
        if static_priv and static_pub:
            self.static_priv = static_priv
            self.static_pub = static_pub
        elif static_priv:
            from cryptography.hazmat.primitives.asymmetric.x25519 import X25519PrivateKey
            priv = X25519PrivateKey.from_private_bytes(static_priv)
            self.static_priv = static_priv
            self.static_pub = priv.public_key().public_bytes_raw()
        else:
            self.static_priv, self.static_pub = _x25519_generate_keypair()

        self.remote_pub = remote_pub  # Known remote static pub (NK: initiator knows this)
        self.expected_remote_static = bytes(remote_pub) if (is_initiator and remote_pub) else None

        # Ephemeral keypair (per-handshake)
        self.ephemeral_priv, self.ephemeral_pub = _x25519_generate_keypair()

        # Remote ephemeral pubkey (set during handshake, separate from remote static)
        self.remote_eph_pub: Optional[bytes] = None

        # Handshake transcript hash (accumulates all messages)
        self._h = hashlib.blake2b(NOISE_PROLOGUE, digest_size=32).digest()

        # Chaining key for key derivation
        self._ck = hashlib.blake2b(NOISE_PROLOGUE, digest_size=32).digest()

        # Fixed handshake MAC key (same for both sides, used for all handshake frames)
        self._hs_mac_key = hashlib.blake2b(
            NOISE_PROLOGUE + b"handshake-mac", digest_size=32
        ).digest()

        # Session keys (after handshake)
        self.send_key: Optional[bytes] = None
        self.recv_key: Optional[bytes] = None
        self.send_nonce = 0
        self.recv_nonce = 0

    def _mix_hash(self, data: bytes):
        """Mix data into transcript hash: h = Blake2b(h || data)."""
        self._h = hashlib.blake2b(self._h + data, digest_size=32).digest()

    def _mix_key(self, dh_result: bytes):
        """Mix key: ck = Blake2b(ck || dh_result), then derive temp key."""
        self._ck = hashlib.blake2b(self._ck + dh_result, digest_size=32).digest()

    def _derive_key(self, label: bytes) -> bytes:
        """Derive a 32-byte symmetric key from current chaining key."""
        return _hkdf_sha512(self._ck, b"", label + self._h, 32)

    def step1_initiator_e(self) -> bytes:
        """Initiator -> Responder: e (ephemeral pubkey)"""
        self._mix_hash(self.ephemeral_pub)
        return self.ephemeral_pub

    def step2_responder(self, initiator_eph_pub: bytes) -> Tuple[bytes, bytes]:
        """
        Responder -> Initiator: e, ee, s, es
        Returns: (responder_eph_pub, encrypted_static_pub)
        """
        self.remote_pub = initiator_eph_pub
        self.remote_eph_pub = initiator_eph_pub  # save for se DH
        # e: mix initiator ephemeral (received), then responder ephemeral (sent)
        self._mix_hash(initiator_eph_pub)
        self._mix_hash(self.ephemeral_pub)

        # ee: DH(responder_eph, initiator_eph)
        ee = _x25519_shared_secret(self.ephemeral_priv, initiator_eph_pub)
        self._mix_key(ee)

        # s: encrypt responder static pubkey
        enc_key = self._derive_key(b"enc_s")
        enc_static = self._encrypt_with_key(enc_key, self.static_pub)
        self._mix_hash(enc_static)

        # es: DH(responder_static, initiator_eph)
        es = _x25519_shared_secret(self.static_priv, initiator_eph_pub)
        self._mix_key(es)

        return self.ephemeral_pub, enc_static

    def step3_initiator(self, responder_eph_pub: bytes,
                        responder_enc_static: bytes) -> bytes:
        """
        Initiator processes step2 and -> Responder: s, se
        Returns: initiator_encrypted_static

        Initiator's view after receiving (e, ee, s, es):
        - Already mixed: e_init (step1)
        - Now mix: e_resp, ee, decrypt(s_resp), es
        - Then send: encrypt(s_init), se
        """
        # e: mix responder ephemeral
        self.remote_eph_pub = responder_eph_pub  # save for later se DH
        self._mix_hash(responder_eph_pub)

        # ee: DH(initiator_eph, responder_eph)
        ee = _x25519_shared_secret(self.ephemeral_priv, responder_eph_pub)
        self._mix_key(ee)

        # Decrypt responder's static pubkey
        enc_key = self._derive_key(b"enc_s")
        remote_static = self._decrypt_with_key(enc_key, responder_enc_static)
        if self.expected_remote_static is not None and not hmac.compare_digest(
            bytes(remote_static), self.expected_remote_static
        ):
            raise MeshCurveError("Responder static key does not match pinned remote_pub")
        self.remote_pub = remote_static
        self._mix_hash(responder_enc_static)

        # es: DH(initiator_eph, responder_static)
        es = _x25519_shared_secret(self.ephemeral_priv, remote_static)
        self._mix_key(es)

        # s: encrypt initiator static pubkey
        enc_key2 = self._derive_key(b"enc_s")
        enc_static = self._encrypt_with_key(enc_key2, self.static_pub)
        self._mix_hash(enc_static)

        # se: DH(initiator_static, responder_eph)
        se = _x25519_shared_secret(self.static_priv, responder_eph_pub)
        self._mix_key(se)

        return enc_static

    def _split(self):
        """Derive final send/recv keys from chaining key and handshake transcript hash."""
        split = _hkdf_sha512(self._ck, b"", b"veritas-noise-split" + self._h, 64)
        if self.is_initiator:
            self.send_key = split[:32]
            self.recv_key = split[32:]
        else:
            self.send_key = split[32:]
            self.recv_key = split[:32]
        logging.debug("[Noise] Handshake finalized. Session keys derived.")

    def _encrypt_with_key(self, key: bytes, plaintext: bytes) -> bytes:
        """Szyfruje pole handshake (AES-GCM)."""
        try:
            from cryptography.hazmat.primitives.ciphers.aead import AESGCM
            nonce = os.urandom(12)
            ct = AESGCM(key).encrypt(nonce, plaintext, None)
            return nonce + ct
        except Exception as e:
            raise MeshCurveError(f"Handshake encryption failed: {e}") from e

    def _decrypt_with_key(self, key: bytes, ciphertext: bytes) -> bytes:
        """Deszyfruje pole handshake (AES-GCM)."""
        if len(ciphertext) < 28:
            raise MeshCurveError("Handshake ciphertext too short for AES-GCM")
        try:
            from cryptography.hazmat.primitives.ciphers.aead import AESGCM
            nonce = ciphertext[:12]
            ct = ciphertext[12:]
            return AESGCM(key).decrypt(nonce, ct, None)
        except Exception as e:
            raise MeshCurveError(f"Handshake decryption failed: {e}") from e


# ── Encrypted Frame I/O ─────────────────────────────────────────────

def send_frame(sock: socket.socket, key: bytes, nonce: int,
               payload: bytes) -> int:
    """
    Wysyła zaszyfrowaną ramkę:
      [4B length LE] [8B nonce LE] [payload] [16B Blake2b MAC]

    Returns: number of bytes sent.
    """
    mac = _blake2b_mac(key, struct.pack('<Q', nonce) + payload)
    frame = struct.pack('<Q', nonce) + payload + mac
    length_prefix = struct.pack('<I', len(frame))
    return sock.sendall(length_prefix + frame)


def recv_frame(sock: socket.socket, key: bytes,
               expected_nonce: int, timeout: float = MESH_TIMEOUT_S) -> Optional[bytes]:
    """
    Odbiera i deszyfruje ramkę.
    Zwraca payload lub None przy błędzie.
    """
    sock.settimeout(timeout)

    # Read length prefix
    length_buf = _recv_exact(sock, 4)
    if not length_buf:
        return None

    length = struct.unpack('<I', length_buf)[0]
    if length > MESH_MAX_FRAME_BYTES:
        return None

    # Read frame body
    frame_buf = _recv_exact(sock, length)
    if not frame_buf or len(frame_buf) < 24:  # 8B nonce + 16B MAC minimum
        return None

    nonce = struct.unpack('<Q', frame_buf[:8])[0]
    payload = frame_buf[8:-16]
    received_mac = frame_buf[-16:]

    # Verify nonce (replay protection)
    if nonce != expected_nonce:
        logging.warning(f"[Mesh] Nonce mismatch: expected {expected_nonce}, got {nonce}")
        return None

    # Verify MAC
    if not _verify_blake2b_mac(key, frame_buf[:8] + payload, received_mac):
        logging.warning("[Mesh] MAC verification failed — tampered frame")
        return None

    return payload


def _recv_exact(sock: socket.socket, n: int) -> Optional[bytes]:
    """Odczytuje dokładnie n bajtów z gniazda."""
    buf = b""
    while len(buf) < n:
        chunk = sock.recv(n - len(buf))
        if not chunk:
            return None
        buf += chunk
    return buf


def _aead_nonce(counter: int) -> bytes:
    return b"\x00\x00\x00\x00" + struct.pack('<Q', counter)


def seal_transport_frame(key: bytes, counter: int, plaintext: bytes) -> bytes:
    """Ciało ramki transportowej: version || counter || ChaCha20-Poly1305(plaintext)."""
    from cryptography.hazmat.primitives.ciphers.aead import ChaCha20Poly1305
    if not key or len(key) != 32:
        raise MeshCurveError("Transport key must be 32 bytes")
    if not 0 <= counter < _MESH_COUNTER_MAX:
        raise MeshCurveError("Transport nonce counter exhausted — reconnect required")
    header = bytes([MESH_FRAME_VERSION]) + struct.pack('<Q', counter)
    body = header + ChaCha20Poly1305(key).encrypt(_aead_nonce(counter), bytes(plaintext), header)
    if len(body) > MESH_MAX_FRAME_BYTES:
        raise ValueError(f"Mesh frame too large ({len(body)} B > {MESH_MAX_FRAME_BYTES} B)")
    return body


def open_transport_frame(key: bytes, expected_counter: int, body: bytes) -> Optional[bytes]:
    """Odszyfrowuje ciało ramki; None przy złej wersji, liczniku (replay) lub tagu AEAD."""
    from cryptography.exceptions import InvalidTag
    from cryptography.hazmat.primitives.ciphers.aead import ChaCha20Poly1305
    if not body or len(body) < 9 + MESH_AEAD_TAG_BYTES:
        return None
    if body[0] != MESH_FRAME_VERSION:
        logging.warning(f"[Mesh] Nieobsługiwana wersja ramki: {body[0]} (oczekiwano {MESH_FRAME_VERSION})")
        return None
    counter = struct.unpack('<Q', body[1:9])[0]
    if counter != expected_counter:
        logging.warning(f"[Mesh] Nonce mismatch: expected {expected_counter}, got {counter}")
        return None
    try:
        return ChaCha20Poly1305(key).decrypt(_aead_nonce(counter), body[9:], body[:9])
    except InvalidTag:
        logging.warning("[Mesh] AEAD verification failed — tampered frame")
        return None


def send_encrypted_frame(sock: socket.socket, key: bytes, counter: int, plaintext: bytes) -> None:
    body = seal_transport_frame(key, counter, plaintext)
    sock.sendall(struct.pack('<I', len(body)) + body)


def recv_encrypted_frame(sock: socket.socket, key: bytes, expected_counter: int,
                         timeout: float = MESH_TIMEOUT_S) -> Optional[bytes]:
    sock.settimeout(timeout)
    length_buf = _recv_exact(sock, 4)
    if not length_buf:
        return None
    length = struct.unpack('<I', length_buf)[0]
    if length > MESH_MAX_FRAME_BYTES:
        return None
    body = _recv_exact(sock, length)
    if not body:
        return None
    return open_transport_frame(key, expected_counter, body)


# ── Mesh Connection ─────────────────────────────────────────────────

class MeshConnection:
    """
    Pojedyncze połączenie mesh z jednym peerem.
    Zarządza handshake + encrypted frame I/O.
    """

    def __init__(self, sock: socket.socket, is_initiator: bool = True,
                 remote_pub: Optional[bytes] = None,
                 node_id: str = "",
                 static_priv: Optional[bytes] = None,
                 static_pub: Optional[bytes] = None):
        self.sock = sock
        self.node_id = node_id
        self.handshake = NoiseHandshake(
            is_initiator=is_initiator,
            static_priv=static_priv,
            static_pub=static_pub,
            remote_pub=remote_pub,
        )
        self.connected = False
        self._send_lock = threading.Lock()

    def do_handshake(self) -> bool:
        """
        Wykonuje pełny Noise NK handshake.
        Używa stałego _hs_mac_key dla ramek handshake (oba rodzaje mają
        identyczny klucz MAC niezależnie od ewolucji _ck).
        Zwraca True jeśli się powiodło.
        """
        try:
            hs = self.handshake
            mac_key = hs._hs_mac_key  # shared constant for handshake frames

            if hs.is_initiator:
                # -> e (step 1)
                e_payload = hs.step1_initiator_e()
                send_frame(self.sock, mac_key, 1, e_payload)

                # <- e, ee, s, es (step 2)
                resp = recv_frame(self.sock, mac_key, 2)
                if not resp or len(resp) < 32:
                    return False
                responder_eph = resp[:32]
                responder_enc_s = resp[32:]

                # -> s, se (step 3)
                our_enc_s = hs.step3_initiator(responder_eph, responder_enc_s)
                send_frame(self.sock, mac_key, 3, our_enc_s)
            else:
                # <- e (step 1)
                init_msg = recv_frame(self.sock, mac_key, 1)
                if not init_msg or len(init_msg) < 32:
                    return False

                # -> e, ee, s, es (step 2)
                eph_respond, enc_s = hs.step2_responder(init_msg[:32])
                send_frame(self.sock, mac_key, 2, eph_respond + enc_s)

                # <- s, se (step 3)
                init_resp = recv_frame(self.sock, mac_key, 3)
                if not init_resp:
                    return False

                # s: decrypt initiator's static pubkey
                enc_key = hs._derive_key(b"enc_s")
                remote_static = hs._decrypt_with_key(enc_key, init_resp)
                hs.remote_pub = remote_static
                hs._mix_hash(init_resp)

                # se: DH(responder_eph, initiator_static)
                se = _x25519_shared_secret(hs.ephemeral_priv, remote_static)
                hs._mix_key(se)

            # Finalize: derive session keys
            hs._split()
            self.connected = True
            return True
        except Exception as e:
            logging.error(f"[Mesh] Handshake failed: {e}")
            return False

    def send_message(self, msg_type: int, payload: dict) -> bool:
        """Wysyła zaszyfrowaną wiadomość P2P."""
        if not self.connected:
            return False
        try:
            encoded = encode_message(msg_type, payload)
            with self._send_lock:
                send_encrypted_frame(self.sock, self.handshake.send_key,
                                     self.handshake.send_nonce, encoded)
                self.handshake.send_nonce += 1
            return True
        except Exception as e:
            logging.debug(f"[Mesh] Send error: {e}")
            return False

    def recv_message(self, timeout: float = MESH_TIMEOUT_S) -> Optional[Tuple[int, dict]]:
        """Odbiera i deszyfikuje wiadomość P2P."""
        if not self.connected:
            return None
        try:
            raw = recv_encrypted_frame(self.sock, self.handshake.recv_key,
                                       self.handshake.recv_nonce, timeout)
            if not raw:
                return None
            self.handshake.recv_nonce += 1

            decoded = decode_message(raw)
            if decoded and decoded[3]:  # checksum valid
                return (decoded[1], decoded[2])  # (msg_type, payload)
        except Exception as e:
            logging.debug(f"[Mesh] Recv error: {e}")
        return None

    def close(self):
        """Zamyka połączenie."""
        self.connected = False
        try:
            self.sock.close()
        except Exception:
            pass


# ── Mesh Node (Server + Client) ─────────────────────────────────────

class MeshNode:
    """
    Węzeł Veritas Mesh — nasłuchuje na porcie i akceptuje połączenia
    incoming + utrzymuje aktywne połączenia wychodzące.

    Wdraża spersonalizowane węzły:
      - Każdy węzół ma unikalny node_id i ephemeral keypair
      - Akceptuje ONLY połączenia od peerów znanych z PeerRegistry
      - Utrzymuje max N aktywnych połączeń mesh
    """

    def __init__(self, node_id: str = "", port: int = MESH_PORT,
                 static_priv: Optional[bytes] = None,
                 static_pub: Optional[bytes] = None,
                 bind_host: str = "127.0.0.1",
                 registry: Any = None,
                 strict_allowlist: bool = True,
                 allow_loopback: bool = True):
        self.node_id = node_id or hashlib.blake2b(
            os.urandom(16), digest_size=8
        ).hexdigest()[:16]
        self.port = port
        self.bind_host = bind_host or "127.0.0.1"
        self.registry = registry  # peer_discovery.PeerRegistry (lub obiekt z get_all_peers)
        self.strict_allowlist = bool(strict_allowlist)
        self.allow_loopback = bool(allow_loopback)
        self.rejected_incoming = 0
        if static_priv and static_pub:
            self.static_priv = static_priv
            self.static_pub = static_pub
        elif static_priv:
            from cryptography.hazmat.primitives.asymmetric.x25519 import X25519PrivateKey
            priv = X25519PrivateKey.from_private_bytes(static_priv)
            self.static_priv = static_priv
            self.static_pub = priv.public_key().public_bytes_raw()
        else:
            self.static_priv, self.static_pub = _x25519_generate_keypair()

        self._connections: Dict[str, MeshConnection] = {}  # node_id -> conn
        self.seal_inbox: Deque[Dict[str, Any]] = deque(maxlen=MESH_SEAL_INBOX_MAXLEN)
        self._lock = threading.Lock()
        self._running = False
        self._server_thread: Optional[threading.Thread] = None
        self._server_sock: Optional[socket.socket] = None

    def start(self):
        """Uruchamia serwer mesh i akceptuje połączenia."""
        if self._running:
            return
        self._running = True

        try:
            self._server_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self._server_sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            self._server_sock.bind((self.bind_host, self.port))
            self._server_sock.listen(16)
            self._server_sock.settimeout(1.0)
        except Exception as e:
            logging.error(f"[Mesh] Nie udało się uruchomić serwera na porcie {self.port}: {e}")
            self._running = False
            return

        self._server_thread = threading.Thread(
            target=self._accept_loop, daemon=True, name="MeshServer"
        )
        self._server_thread.start()
        logging.info(f"[Mesh] Węzeł uruchomiony: {self.node_id} na porcie {self.port}")

    def stop(self):
        self._running = False
        if self._server_sock:
            try:
                self._server_sock.close()
            except Exception:
                pass
        with self._lock:
            for conn in self._connections.values():
                conn.close()
            self._connections.clear()

    def connect_to_peer(self, address: str, port: int,
                        remote_pub: Optional[bytes] = None) -> bool:
        """Nawiązuje połączenie mesh z innym węzłem."""
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(MESH_TIMEOUT_S)
            sock.connect((address, port))

            conn = MeshConnection(
                sock, is_initiator=True,
                remote_pub=remote_pub, node_id=f"{address}:{port}",
                static_priv=self.static_priv, static_pub=self.static_pub,
            )
            if conn.do_handshake():
                peer_id = f"{address}:{port}"
                with self._lock:
                    old = self._connections.get(peer_id)
                    if old:
                        old.close()
                    self._connections[peer_id] = conn
                logging.info(f"[Mesh] Połączono z {address}:{port}")
                return True
            else:
                conn.close()
                return False
        except Exception as e:
            logging.debug(f"[Mesh] Połączenie z {address}:{port} nie powiodło się: {e}")
            return False

    def broadcast(self, msg_type: int, payload: dict) -> Dict[str, bool]:
        """Wysyła wiadomość do wszystkich połączonych peerów."""
        results = {}
        with self._lock:
            peers = dict(self._connections)

        for peer_id, conn in peers.items():
            results[peer_id] = conn.send_message(msg_type, payload)
        return results

    def get_connection_count(self) -> int:
        with self._lock:
            return len(self._connections)

    def get_peer_ids(self) -> List[str]:
        with self._lock:
            return list(self._connections.keys())

    def _known_peer_hosts(self) -> set:
        reg = self.registry
        if reg is None:
            return set()
        try:
            peers = reg.get_all_peers(include_stale=True)
        except TypeError:
            peers = reg.get_all_peers()
        except Exception as e:
            logging.debug(f"[Mesh] PeerRegistry niedostępny: {e}")
            return set()
        return {str(getattr(p, "address", "") or "").strip().lower() for p in peers} - {""}

    def is_incoming_allowed(self, host: str) -> bool:
        """Allowlista: loopback (opcjonalnie) + adresy z PeerRegistry. Bez trybu strict — wszyscy."""
        if not self.strict_allowlist:
            return True
        h = str(host or "").strip().lower()
        if h.startswith("::ffff:"):
            h = h[7:]
        if self.allow_loopback and h in _LOOPBACK_HOSTS:
            return True
        return h in self._known_peer_hosts()

    def _accept_loop(self):
        """Serwer mesh — akceptuje nowe połączenia incoming."""
        while self._running:
            if not self._server_sock:
                break
            try:
                client_sock, addr = self._server_sock.accept()
                logging.debug(f"[Mesh] Nowe połączenie z {addr}")
                if not self.is_incoming_allowed(addr[0]):
                    self.rejected_incoming += 1
                    logging.warning(
                        "[Mesh] Odrzucono połączenie spoza PeerRegistry: %s:%d", addr[0], addr[1]
                    )
                    try:
                        client_sock.close()
                    except Exception:
                        pass
                    continue

                conn = MeshConnection(
                    client_sock, is_initiator=False,
                    node_id=f"{addr[0]}:{addr[1]}",
                    static_priv=self.static_priv, static_pub=self.static_pub,
                )
                # Accept in background thread
                t = threading.Thread(
                    target=self._handle_incoming, args=(conn, addr),
                    daemon=True, name="MeshIncoming"
                )
                t.start()
            except socket.timeout:
                continue
            except Exception as e:
                if self._running:
                    logging.debug(f"[Mesh] Błąd accept: {e}")

    def _handle_incoming(self, conn: MeshConnection, addr: Tuple[str, int]):
        """Obsługuje jedno połączenie incoming."""
        if conn.do_handshake():
            peer_id = f"{addr[0]}:{addr[1]}"
            with self._lock:
                old = self._connections.get(peer_id)
                if old:
                    old.close()
                self._connections[peer_id] = conn

            logging.info(f"[Mesh] Handshake OK z {peer_id}")

            # Keep-alive loop
            while self._running and conn.connected:
                msg = conn.recv_message(timeout=MESH_KEEPALIVE_S)
                if msg is None:
                    break
                msg_type, payload = msg
                if msg_type == MSG_SEAL_ATTEST:
                    from wire_format import accept_seal_attest
                    decision = accept_seal_attest(payload if isinstance(payload, dict) else {})
                    decision["peer"] = peer_id
                    with self._lock:
                        self.seal_inbox.append(decision)
                    if not decision.get("accepted"):
                        logging.warning("[Mesh] odrzucono pieczęć od %s: %s", peer_id, decision.get("reason"))
                    continue
                if msg_type == MSG_PING:
                    conn.send_message(MSG_PONG, {"ts": time.time()})
            conn.close()
            with self._lock:
                if self._connections.get(peer_id) is conn:
                    del self._connections[peer_id]
        else:
            conn.close()

    def get_stats(self) -> Dict[str, Any]:
        with self._lock:
            conns = len(self._connections)
        return {
            "node_id": self.node_id,
            "port": self.port,
            "bind_host": self.bind_host,
            "connections": conns,
            "running": self._running,
            "strict_allowlist": self.strict_allowlist,
            "rejected_incoming": self.rejected_incoming,
            "peers": self.get_peer_ids(),
        }
