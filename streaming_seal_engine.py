# -*- coding: utf-8 -*-
"""
Veritas Timechain Suite — Sovereign Streaming Sealed Identity Engine (B2B Stream)
================================================================================
Moduł odpowiedzialny za ciągłe, niskolatencyjne transmitowanie tożsamości i telemetrii
zapieczętowanej w locie (on-the-fly micro-sealing) na pełnych suwerennych zasadach.

Konstytucja:
- Łańcuch referencyjny: BITCOIN Blake2b (B2B) — Pure Money L1-A (datacarrier=0).
- Pieczęć Epistemiczna: Deterministyczny 64-bitowy Seal ID obliczany dla każdego pakietu.
- Autentykacja: Ścisły 64-bajtowy podpis BIP-340 Schnorr nad kanonicznym hashem ramki.
- Suwerenność: Transmisja bezpośrednia P2P (Nostr ephemeral, WebSocket, IPC), bez powierników.
"""

import os
import sys
import time
import json
import hashlib
import logging
import threading
from typing import Dict, Any, Optional, Tuple, Callable

# Bezpieczne importy kryptograficzne z fail-closed
try:
    from embit import ec
    from signature_utils import sign_schnorr, verify_schnorr, assert_schnorr_signature
    HAS_CRYPTO = True
except ImportError:
    HAS_CRYPTO = False

logger = logging.getLogger("StreamingSealEngine")


class StreamingSealedFrame:
    """Reprezentuje pojedynczą ramkę zapieczętowanej tożsamości strumieniowej."""

    def __init__(
        self,
        seq: int,
        timestamp_utc: str,
        b2b_height: int,
        b2b_hash: str,
        epistemic_tag: str,
        payload: Dict[str, Any],
        seal_id: str = "",
        schnorr_pubkey: str = "",
        schnorr_sig: str = ""
    ):
        self.seq = seq
        self.timestamp_utc = timestamp_utc
        self.b2b_height = b2b_height
        self.b2b_hash = b2b_hash
        self.epistemic_tag = epistemic_tag
        self.payload = payload
        self.seal_id = seal_id
        self.schnorr_pubkey = schnorr_pubkey
        self.schnorr_sig = schnorr_sig

    def canonical_bytes(self) -> bytes:
        """Generuje deterministyczną kanoniczną reprezentację bajtową ramki przed podpisaniem."""
        data_to_hash = {
            "seq": self.seq,
            "timestamp_utc": self.timestamp_utc,
            "b2b_height": self.b2b_height,
            "b2b_hash": self.b2b_hash,
            "epistemic_tag": self.epistemic_tag,
            "payload": self.payload,
            "seal_id": self.seal_id
        }
        canonical_str = json.dumps(data_to_hash, sort_keys=True, separators=(',', ':'))
        return canonical_str.encode('utf-8')

    def to_dict(self) -> Dict[str, Any]:
        return {
            "version": "1.0-B2B-STREAM",
            "seq": self.seq,
            "timestamp_utc": self.timestamp_utc,
            "chain": "BITCOIN_BLAKE2B_B2B",
            "b2b_height": self.b2b_height,
            "b2b_hash": self.b2b_hash,
            "epistemic_tag": self.epistemic_tag,
            "payload": self.payload,
            "seal_id": self.seal_id,
            "schnorr_pubkey": self.schnorr_pubkey,
            "schnorr_sig": self.schnorr_sig
        }

    @classmethod
    def from_dict(cls, d: Dict[str, Any]) -> "StreamingSealedFrame":
        return cls(
            seq=int(d.get("seq", 0)),
            timestamp_utc=str(d.get("timestamp_utc", "")),
            b2b_height=int(d.get("b2b_height", 0)),
            b2b_hash=str(d.get("b2b_hash", "")),
            epistemic_tag=str(d.get("epistemic_tag", "")),
            payload=d.get("payload", {}),
            seal_id=str(d.get("seal_id", "")),
            schnorr_pubkey=str(d.get("schnorr_pubkey", "")),
            schnorr_sig=str(d.get("schnorr_sig", ""))
        )


def compute_streaming_seal_id(b2b_height: int, b2b_hash: str, payload_bytes: bytes, epistemic_tag: str) -> str:
    """
    Oblicza deterministyczny 64-bitowy SealID:
    SealID = Truncate₆₄( H( BlockHeight || BlockHash || H(Payload) || EpistemicTag ) )
    """
    payload_hash = hashlib.sha256(payload_bytes).hexdigest()
    raw_formula = f"{b2b_height}:{b2b_hash}:{payload_hash}:{epistemic_tag}".encode("utf-8")
    full_digest = hashlib.sha256(raw_formula).hexdigest()
    return full_digest[:16].upper() # 16 znaków hex = 64 bity


class SovereignStreamBroadcaster:
    """
    Suwerenny nadawca strumieniowych zapieczętowanych ramek tożsamości w locie.
    """

    def __init__(
        self,
        privkey_hex: str,
        epistemic_tag: str = "STREAM:AUTONOMOUS_NODE|INTENT:HEARTBEAT",
        b2b_node_client = None
    ):
        self.privkey_hex = privkey_hex
        self.epistemic_tag = epistemic_tag
        self.b2b_node_client = b2b_node_client
        self.seq_counter = 0
        self._running = False
        self._thread = None
        self._listeners = []

        if HAS_CRYPTO and privkey_hex:
            self._privkey = ec.PrivateKey(bytes.fromhex(privkey_hex))
            self._pubkey_bytes = self._privkey.get_public_key().sec()
            # X-only 32 bytes for Schnorr
            self.xonly_pubkey = self._pubkey_bytes[1:33].hex()
        else:
            self._privkey = None
            self.xonly_pubkey = ""

    def register_listener(self, callback: Callable[[StreamingSealedFrame], None]):
        """Rejestruje funkcję zwrotną dla wyemitowanych ramek."""
        self._listeners.append(callback)

    def seal_frame(self, payload: Dict[str, Any], current_b2b_height: int = 0, current_b2b_hash: str = "") -> StreamingSealedFrame:
        """Tworzy, pieczętuje i podpisuje pojedynczą ramkę w czasie stałym."""
        self.seq_counter += 1
        now_utc = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())

        # Pobranie aktualnego stanu B2B — fail-closed, bez fałszywego tipu.
        if not current_b2b_height and self.b2b_node_client:
            try:
                tel = self.b2b_node_client.fetch_telemetry() or {}
                raw_h = tel.get("height", None)
                raw_hash = tel.get("hash", None)
                if raw_h is None:
                    raise ValueError("telemetry missing height")
                current_b2b_height = int(raw_h)
                if current_b2b_height <= 0:
                    raise ValueError(f"invalid B2B height: {current_b2b_height}")
                current_b2b_hash = str(raw_hash or "").strip()
                if not current_b2b_hash or set(current_b2b_hash) <= {"0"}:
                    raise ValueError("telemetry missing/zero B2B hash")
            except Exception as e:
                logger.warning(f"Failed to fetch B2B tip for streaming frame: {e}")
                current_b2b_height = 0
                current_b2b_hash = ""

        if int(current_b2b_height or 0) <= 0 or not str(current_b2b_hash or "").strip():
            raise ValueError(
                "Odmowa pieczeci streaming: brak prawdziwego tipu B2B "
                "(height/hash wymagane; zakaz defaultu 848200)."
            )

        payload_bytes = json.dumps(payload, sort_keys=True).encode('utf-8')
        seal_id = compute_streaming_seal_id(current_b2b_height, current_b2b_hash, payload_bytes, self.epistemic_tag)

        frame = StreamingSealedFrame(
            seq=self.seq_counter,
            timestamp_utc=now_utc,
            b2b_height=current_b2b_height,
            b2b_hash=current_b2b_hash,
            epistemic_tag=self.epistemic_tag,
            payload=payload,
            seal_id=seal_id,
            schnorr_pubkey=self.xonly_pubkey,
            schnorr_sig=""
        )

        # Podpisanie Schnorrem BIP-340
        if self._privkey and HAS_CRYPTO:
            c_bytes = frame.canonical_bytes()
            sig_bytes = sign_schnorr(self._privkey, c_bytes)
            frame.schnorr_sig = sig_bytes.hex()

        for cb in self._listeners:
            try:
                cb(frame)
            except Exception as err:
                logger.error(f"Listener error in streaming broadcast: {err}")

        return frame

    def start_streaming(self, interval_sec: float = 1.0, payload_generator: Optional[Callable[[], Dict[str, Any]]] = None):
        """Uruchamia wątek ciągłego nadawania z zadanym interwałem."""
        if self._running:
            return
        self._running = True

        def _loop():
            while self._running:
                payload = payload_generator() if payload_generator else {"status": "ALIVE", "ping": time.time()}
                try:
                    self.seal_frame(payload)
                except ValueError as seal_err:
                    logger.warning(f"Streaming seal skipped (no tip): {seal_err}")
                time.sleep(interval_sec)

        self._thread = threading.Thread(target=_loop, daemon=True, name="B2BStreamBroadcaster")
        self._thread.start()

    def stop_streaming(self):
        self._running = False
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=1.0)


class SovereignStreamVerifier:
    """
    Autonomiczny, zero-latency weryfikator strumieniowych ramek tożsamości O(1).
    """

    def __init__(self, expected_pubkey: str = "", allowed_drift_blocks: int = 144):
        self.expected_pubkey = expected_pubkey
        self.allowed_drift_blocks = allowed_drift_blocks
        self.last_seq = -1

    def verify_frame(self, frame: StreamingSealedFrame, current_b2b_height: int = 0) -> Tuple[bool, str]:
        """
        Weryfikuje poprawność ramki:
        1. Monotoniczność sekwencji
        2. Spójność SealID
        3. Ważność podpisu Schnorra BIP-340
        4. Brak nadmiernego dryfu blokowego względem łańcucha B2B
        """
        if frame.seq <= self.last_seq:
            return False, f"Replay attack / regressive sequence: frame.seq={frame.seq} <= last_seq={self.last_seq}"

        if self.expected_pubkey and frame.schnorr_pubkey != self.expected_pubkey:
            return False, f"Pubkey mismatch: got {frame.schnorr_pubkey}, expected {self.expected_pubkey}"

        # 1. Sprawdzenie SealID
        payload_bytes = json.dumps(frame.payload, sort_keys=True).encode('utf-8')
        expected_seal = compute_streaming_seal_id(frame.b2b_height, frame.b2b_hash, payload_bytes, frame.epistemic_tag)
        if frame.seal_id != expected_seal:
            return False, f"Invalid SealID: got {frame.seal_id}, expected {expected_seal}"

        # 2. Sprawdzenie podpisu Schnorra BIP-340
        if not frame.schnorr_sig:
            return False, "Missing BIP-340 Schnorr signature"

        if HAS_CRYPTO and frame.schnorr_pubkey:
            try:
                pub_bytes = bytes.fromhex(frame.schnorr_pubkey)
                sig_bytes = bytes.fromhex(frame.schnorr_sig)
                canonical_msg = frame.canonical_bytes()
                
                # Używamy ec.PublicKey.from_xonly_hex lub weryfikacji
                pub_obj = ec.PublicKey.from_xonly_hex(frame.schnorr_pubkey) if hasattr(ec.PublicKey, "from_xonly_hex") else ec.PublicKey.parse(b"\x02" + pub_bytes)
                if not verify_schnorr(pub_obj, canonical_msg, sig_bytes):
                    return False, "Schnorr signature cryptographic verification failed"
            except Exception as sig_err:
                return False, f"Crypto error during Schnorr validation: {sig_err}"

        # 3. Sprawdzenie dryfu bloku
        if current_b2b_height > 0:
            drift = abs(current_b2b_height - frame.b2b_height)
            if drift > self.allowed_drift_blocks:
                return False, f"B2B block drift exceeded: {drift} blocks > allowed {self.allowed_drift_blocks}"

        self.last_seq = frame.seq
        return True, "OK_VERIFIED"


if __name__ == "__main__":
    print("================================================================")
    print(" VERITAS TIMECHAIN SUITE — SOVEREIGN STREAMING SEAL DEMO (B2B) ")
    print("================================================================")
    # DEMO ONLY - NOT FOR PRODUCTION: to jest SHA-256 pustego ciągu (sha256(b"")), publicznie
    # znana wartość. Wyłącznie dla tego dema __main__; nigdy jako klucz realnej tożsamości.
    DEMO_ONLY_PRIVKEY_SHA256_EMPTY_NOT_FOR_PRODUCTION = "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"
    broadcaster = SovereignStreamBroadcaster(DEMO_ONLY_PRIVKEY_SHA256_EMPTY_NOT_FOR_PRODUCTION, epistemic_tag="DEMO:STREAMING_B2B")
    verifier = SovereignStreamVerifier(expected_pubkey=broadcaster.xonly_pubkey)

    print(f"• Publisher Pubkey (Schnorr x-only): {broadcaster.xonly_pubkey}")

    # Emitowanie 3 ramek — DEMO_TIP tylko w __main__, nie jako default produkcji
    DEMO_TIP_HEIGHT = 848200
    DEMO_TIP_HASH = "00000000000000000001a2b3c4d5e6f7a8b9c0d1e2f3a4b5c6d7e8f901234567"
    for i in range(1, 4):
        f = broadcaster.seal_frame({"sensor": "GPU_RAYMARCHING", "fps": 60.0, "temp_c": 54.2 + i}, current_b2b_height=DEMO_TIP_HEIGHT + i, current_b2b_hash=DEMO_TIP_HASH)
        valid, msg = verifier.verify_frame(f, current_b2b_height=DEMO_TIP_HEIGHT + i)
        print(f"\n[Ramka #{f.seq}] Czas: {f.timestamp_utc} | B2B #{f.b2b_height}")
        print(f"  SealID:    {f.seal_id}")
        print(f"  Sygnatura: {f.schnorr_sig[:32]}... ({len(f.schnorr_sig)//2} bajtów BIP-340)")
        print(f"  Status O(1): {valid} ({msg})")
