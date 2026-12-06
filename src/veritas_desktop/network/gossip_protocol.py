# -*- coding: utf-8 -*-
"""
Veritas Protocol — P2P Gossip Protocol (v2.0)
==============================================
Rozszerzenie nostr_gossip.py o nowe zdarzenia Nostr dla spersonalizowanych
węzłów P2P. Implementuje BIP-152-inspired compact block relay + Nostr
seal attestation gossip + peer discovery announcements.

Nowe kinds Nostr:
  - kind: 30079 — Compact Tip Announcement (BIP-152-inspired)
  - kind: 30080 — Seal Attestation (double-chain, Blake2b-enhanced)
  - kind: 30081 — Peer Announcement (sovereign node discovery)

Starze-kindy (zachowane w nostr_gossip.py):
  - kind: 30078 — Veritas ASMP Seal (legacy, SHA-256)
  - kind: 1040  — OTS Attestation
"""

import json
import time
import hashlib
import logging
import threading
from typing import Any, Dict, List, Optional, Tuple

from wire_format import (
    MSG_COMPACT_TIP, MSG_SEAL_ATTEST, MSG_PEER_ANNOUNCE, MSG_PEER_QUERY,
    make_compact_tip, make_seal_attest, make_peer_announce, make_peer_query,
)
from veritas_engine import (
    is_blake2b_seal_id, generate_blake2b_seal_id, generate_dual_blake2b_seal_id,
    SEAL_ID_BLAKE2B_PREFIX, seal_id_fingerprint_hex,
)

# ── Nostr Event Kinds (v2.0 P2P Overlay) ────────────────────────────

KIND_COMPACT_TIP = 30079
KIND_SEAL_ATTEST = 30080
KIND_PEER_ANNOUNCE = 30081

KIND_V2_NAMES = {
    KIND_COMPACT_TIP: "COMPACT_TIP",
    KIND_SEAL_ATTEST: "SEAL_ATTEST",
    KIND_PEER_ANNOUNCE: "PEER_ANNOUNCE",
}

# ── Peer Scoring ────────────────────────────────────────────────────

PEER_SCORE_INITIAL = 50
PEER_SCORE_MAX = 100
PEER_SCORE_MIN = 0
PEER_SCORE_TIP_CORRECT = 10     # +10 for valid compact tip
PEER_SCORE_SEAL_VALID = 5       # +5 for valid seal attestation
PEER_SCORE_SEAL_INVALID = -20   # -20 for invalid signature
PEER_SCORE_TIP_STALE = -5       # -5 for tip >10 blocks behind


class PeerScorer:
    """
    Agreguje wynik (trust score) dla każdego węzła P2P na podstawie
    jakości rozgłaszanych danych. Węzły z niskim score są ignorowane
    w mesh_transport przy ustalaniu ścieżek.

    Score ∈ [PEER_SCORE_MIN, PEER_SCORE_MAX].
    """

    def __init__(self):
        self._scores: Dict[str, float] = {}  # node_id -> score
        self._counts: Dict[str, Dict[str, int]] = {}
        self._lock = threading.Lock()

    def get_score(self, node_id: str) -> float:
        with self._lock:
            return self._scores.get(node_id, PEER_SCORE_INITIAL)

    def record_tip(self, node_id: str, valid: bool, height_diff: int = 0):
        """Record compact tip validation result."""
        with self._lock:
            score = self._scores.get(node_id, PEER_SCORE_INITIAL)
            counts = self._counts.setdefault(node_id, {"tips": 0, "valid": 0, "invalid": 0})
            counts["tips"] += 1
            if valid:
                counts["valid"] += 1
                score += PEER_SCORE_TIP_CORRECT
                if height_diff > 10:
                    score += PEER_SCORE_TIP_STALE
            else:
                counts["invalid"] += 1
                score += PEER_SCORE_TIP_STALE
            self._scores[node_id] = max(PEER_SCORE_MIN, min(PEER_SCORE_MAX, score))

    def record_seal(self, node_id: str, valid: bool):
        """Record seal attestation validation result."""
        with self._lock:
            score = self._scores.get(node_id, PEER_SCORE_INITIAL)
            if valid:
                score += PEER_SCORE_SEAL_VALID
            else:
                score += PEER_SCORE_SEAL_INVALID
            self._scores[node_id] = max(PEER_SCORE_MIN, min(PEER_SCORE_MAX, score))

    def get_all_scores(self) -> Dict[str, float]:
        with self._lock:
            return dict(self._scores)

    def get_trusted_peers(self, min_score: float = 30) -> List[str]:
        """Zwraca listę node_id z score >= min_score."""
        with self._lock:
            return [nid for nid, s in self._scores.items() if s >= min_score]


# ── Event Creation (v2.0 Kinds) ─────────────────────────────────────

def create_compact_tip_event(nostr_profile: Any,
                             chain: str,
                             height: int,
                             block_hash: str,
                             short_txids: list,
                             timestamp: float = 0) -> Dict[str, Any]:
    """
    Tworzy podpisane zdarzenie Nostr kind:30079 (Compact Tip).
    Inspiracja: BIP-152 compact block relay — 6-bajtowe short TX IDs
    zamiast pełnych transakcji, drastycznie redukując bandwidth.
    """
    tags = [
        ["d", f"tip-{chain}-{height}"],
        ["chain", chain],
        ["block", str(height)],
        ["hash", block_hash],
        ["client", "Veritas-Timechain-Suite/v2.0"],
    ]
    content_dict = {
        "protocol": "Veritas-ASMP",
        "version": "2.0",
        "chain": chain,
        "height": height,
        "hash": block_hash,
        "short_txids": short_txids,
        "ts": timestamp or time.time(),
    }
    content = json.dumps(content_dict, ensure_ascii=False)

    pubkey_hex = nostr_profile.pubkey_hex.lower()
    created_at = int(time.time())
    event_id = hashlib.sha256(
        json.dumps([0, pubkey_hex, created_at, KIND_COMPACT_TIP, tags, content],
                   separators=(',', ':'), ensure_ascii=False).encode('utf-8')
    ).hexdigest()
    sig_hex = nostr_profile.sign_event_hash(bytes.fromhex(event_id))

    return {
        "id": event_id, "pubkey": pubkey_hex, "created_at": created_at,
        "kind": KIND_COMPACT_TIP, "tags": tags, "content": content, "sig": sig_hex,
    }


def create_seal_attest_event(nostr_profile: Any,
                             seal_id: str,
                             chain: str,
                             height: int,
                             block_hash: str,
                             signer_pubkey: str = "",
                             voice_power: float = 0.0,
                             glyph: str = "",
                             ots_proof_b64: str = "") -> Dict[str, Any]:
    """
    Tworzy podpisane zdarzenie Nostr kind:30080 (Seal Attestation).
    Uzupełnia legacy kind:30078 o:
      - wsparcie dual-chain (tag "chain_a" + "chain_b")
      - Blake2b seal IDs (prefiks "blake2b_")
      - compact OP_RETURN payload (≤80 bytes, BIP-110 compatible)
    """
    tags = [
        ["d", seal_id],
        ["chain", chain],
        ["block", str(height)],
        ["hash", block_hash],
        ["signer", signer_pubkey],
        ["glyph", glyph],
        ["vp", f"{voice_power:.2f}"],
        ["client", "Veritas-Timechain-Suite/v2.0"],
    ]
    if ots_proof_b64:
        tags.append(["ots", ots_proof_b64])
    if is_blake2b_seal_id(seal_id):
        tags.append(["hash_alg", "blake2b-256"])
        tags.append(["fp", seal_id_fingerprint_hex(seal_id)])
        tags.append(["seal_bits", "256"])

    content_dict = {
        "protocol": "Veritas-ASMP",
        "version": "2.0",
        "seal_id": seal_id,
        "chain": chain,
        "height": height,
        "hash": block_hash,
        "signer": signer_pubkey,
        "voice_power": voice_power,
        "glyph": glyph,
        "ts": time.time(),
    }
    content = json.dumps(content_dict, ensure_ascii=False)

    pubkey_hex = nostr_profile.pubkey_hex.lower()
    created_at = int(time.time())
    event_id = hashlib.sha256(
        json.dumps([0, pubkey_hex, created_at, KIND_SEAL_ATTEST, tags, content],
                   separators=(',', ':'), ensure_ascii=False).encode('utf-8')
    ).hexdigest()
    sig_hex = nostr_profile.sign_event_hash(bytes.fromhex(event_id))

    return {
        "id": event_id, "pubkey": pubkey_hex, "created_at": created_at,
        "kind": KIND_SEAL_ATTEST, "tags": tags, "content": content, "sig": sig_hex,
    }


def create_peer_announce_event(nostr_profile: Any,
                               node_id: str,
                               chain_a_height: int,
                               chain_b_height: int,
                               chain_a_hash: str,
                               chain_b_hash: str,
                               capabilities: list = None,
                               address: str = "",
                               voice_power: float = 0.0) -> Dict[str, Any]:
    """
    Tworzy podpisane zdarzenie Nostr kind:30081 (Peer Announcement).
    Węzły suwerenne ogłaszają swój stan sieciowy, umożliwiając
    peer discovery i mesh routing.
    """
    caps = capabilities or ["seal", "tip"]
    tags = [
        ["d", node_id],
        ["h_a", str(chain_a_height)],
        ["h_b", str(chain_b_height)],
        ["hash_a", chain_a_hash],
        ["hash_b", chain_b_hash],
        ["caps", ",".join(caps)],
        ["vp", f"{voice_power:.2f}"],
        ["client", "Veritas-Timechain-Suite/v2.0"],
    ]
    if address:
        tags.append(["addr", address])

    content_dict = {
        "protocol": "Veritas-ASMP",
        "version": "2.0",
        "node_id": node_id,
        "npub": nostr_profile.npub if hasattr(nostr_profile, 'npub') else "",
        "h_a": chain_a_height,
        "h_b": chain_b_height,
        "hash_a": chain_a_hash,
        "hash_b": chain_b_hash,
        "caps": caps,
        "addr": address,
        "voice_power": voice_power,
        "ts": time.time(),
    }
    content = json.dumps(content_dict, ensure_ascii=False)

    pubkey_hex = nostr_profile.pubkey_hex.lower()
    created_at = int(time.time())
    event_id = hashlib.sha256(
        json.dumps([0, pubkey_hex, created_at, KIND_PEER_ANNOUNCE, tags, content],
                   separators=(',', ':'), ensure_ascii=False).encode('utf-8')
    ).hexdigest()
    sig_hex = nostr_profile.sign_event_hash(bytes.fromhex(event_id))

    return {
        "id": event_id, "pubkey": pubkey_hex, "created_at": created_at,
        "kind": KIND_PEER_ANNOUNCE, "tags": tags, "content": content, "sig": sig_hex,
    }


# ── Event Verification ──────────────────────────────────────────────

def verify_v2_event(event: Dict[str, Any]) -> Tuple[bool, str]:
    """
    Weryfikuje kryptograficznie zdarzenie Nostr kind:30079/30080/30081.
    Ten sam algorytm co verify_nostr_seal_event z nostr_gossip.py
    (NIP-01 hash + BIP-340 Schnorr).
    """
    try:
        event_id = event.get("id", "")
        pubkey_hex = event.get("pubkey", "")
        created_at = event.get("created_at", 0)
        kind = event.get("kind", 0)
        tags = event.get("tags", [])
        content = event.get("content", "")
        sig_hex = event.get("sig", "")

        if kind not in KIND_V2_NAMES:
            return False, f"Nieznany kind: {kind} (oczekiwano {list(KIND_V2_NAMES.keys())})"

        expected_id = hashlib.sha256(
            json.dumps([0, pubkey_hex.lower(), created_at, kind, tags, content],
                       separators=(',', ':'), ensure_ascii=False).encode('utf-8')
        ).hexdigest()

        import hmac
        if not hmac.compare_digest(event_id.lower(), expected_id.lower()):
            return False, "Niepoprawny event_id (NIP-01 hash mismatch)"

        from embit import ec
        pubkey = ec.PublicKey.from_xonly(bytes.fromhex(pubkey_hex))
        sig = ec.SchnorrSig.parse(bytes.fromhex(sig_hex))
        if not pubkey.schnorr_verify(sig, bytes.fromhex(event_id)):
            return False, "Niepoprawna sygnatura Schnorra BIP-340"

        return True, f"OK ({KIND_V2_NAMES[kind]})"
    except Exception as e:
        return False, f"Błąd walidacji: {e}"


def extract_event_data(event: Dict[str, Any]) -> Dict[str, Any]:
    """
    Wyciąga znormalizowane dane z zdarzenia Nostr kind:30079/30080/30081
    i zwraca je jako dict ustandaryzowany (niezależny od formatu tags/content).
    """
    kind = event.get("kind", 0)
    tags = event.get("tags", [])

    tag_map = {}
    for tag in tags:
        if len(tag) >= 2:
            tag_map[tag[0]] = tag[1]

    try:
        content = json.loads(event.get("content", "{}"))
    except Exception:
        content = {}

    result = {
        "kind": kind,
        "kind_name": KIND_V2_NAMES.get(kind, "UNKNOWN"),
        "event_id": event.get("id", ""),
        "pubkey": event.get("pubkey", ""),
        "created_at": event.get("created_at", 0),
        "signer_npub": event.get("signer_npub", ""),
        **tag_map,
        **content,
    }
    return result


# ── Compact Tip Relay (BIP-152-inspired) ─────────────────────────────

class CompactTipRelay:
    """
    Zarządza buforem najnowszych compact tips per łańcuch.
    Służy do szybkiego porównania stanu sieciowego węzłów
    bez pobierania pełnych nagłówków bloków.

    Bufor: ostatnie 256 tipów per chain (max ~50 KB w pamięci).
    """

    MAX_TIPS_PER_CHAIN = 256

    def __init__(self):
        self._tips: Dict[str, List[Dict[str, Any]]] = {"A": [], "B": []}
        self._lock = threading.Lock()

    def record_tip(self, chain: str, height: int, block_hash: str,
                   short_txids: list, source_node: str = "") -> bool:
        """
        Zapisuje nowy compact tip. Zwraca True jeśli tip jest nowszy
        niż ostatnio znany (innym słowy: łańcuch się posunął).
        """
        chain = chain.upper()
        if chain not in ("A", "B"):
            return False

        tip = {
            "height": height,
            "hash": block_hash,
            "short_txids": short_txids,
            "source": source_node,
            "received_at": time.time(),
        }

        with self._lock:
            existing = self._tips[chain]
            if existing and existing[-1]["height"] >= height:
                return False  # Stary lub duplikat

            existing.append(tip)
            if len(existing) > self.MAX_TIPS_PER_CHAIN:
                self._tips[chain] = existing[-self.MAX_TIPS_PER_CHAIN:]

        return True

    def get_latest_tip(self, chain: str) -> Optional[Dict[str, Any]]:
        """Zwraca najnowszy tip dla podanego łańcucha."""
        chain = chain.upper()
        with self._lock:
            tips = self._tips.get(chain, [])
            return tips[-1] if tips else None

    def get_tip_diff(self) -> Dict[str, Any]:
        """
        Porównuje stany obu łańcuchów i zwraca podsumowanie.
        Używane do decyzji o peer scoring.
        """
        with self._lock:
            tip_a = self._tips["A"][-1] if self._tips["A"] else None
            tip_b = self._tips["B"][-1] if self._tips["B"] else None

        return {
            "chain_a": {
                "height": tip_a["height"] if tip_a else 0,
                "hash": tip_a["hash"] if tip_a else "",
                "age_s": time.time() - tip_a["received_at"] if tip_a else float('inf'),
            },
            "chain_b": {
                "height": tip_b["height"] if tip_b else 0,
                "hash": tip_b["hash"] if tip_b else "",
                "age_s": time.time() - tip_b["received_at"] if tip_b else float('inf'),
            },
            "sync_status": "synced" if tip_a and tip_b else ("partial" if tip_a or tip_b else "empty"),
        }

    def prune_stale(self, max_age_seconds: float = 600):
        """Usuwa tipy starsze niż max_age_seconds."""
        cutoff = time.time() - max_age_seconds
        with self._lock:
            for chain in ("A", "B"):
                self._tips[chain] = [
                    t for t in self._tips[chain]
                    if t["received_at"] > cutoff
                ]


# ── Gossip Aggregator ───────────────────────────────────────────────

class GossipAggregator:
    """
    Agreguje zdarzenia gossip z wielu relayów i peerów,
    deduplikuje, weryfikuje kryptograficznie i dostarcza
    znormalizowane dane do warstwy mesh_transport.
    """

    def __init__(self, relay_pool=None, scorer: Optional[PeerScorer] = None):
        self.relay_pool = relay_pool
        self.scorer = scorer or PeerScorer()
        self.tip_relay = CompactTipRelay()
        self._received_events: Dict[str, Dict[str, Any]] = {}  # event_id -> data
        self._lock = threading.Lock()
        self._listeners: List[callable] = []

    def register_listener(self, callback: callable):
        with self._lock:
            if callback not in self._listeners:
                self._listeners.append(callback)

    def process_event(self, event: Dict[str, Any]) -> bool:
        """
        Przetwarza zdarzenie Nostr kind:30079/30080/30081.
        Weryfikuje, deduplikuje, aktualizuje scoring.
        Zwraca True jeśli event jest prawidłowy i nowy.
        """
        event_id = event.get("id", "")
        if not event_id:
            return False

        with self._lock:
            if event_id in self._received_events:
                return False

        valid, msg = verify_v2_event(event)
        if not valid:
            logging.debug(f"[Gossip] Odrzucono zdarzenie {event_id[:16]}: {msg}")
            self.scorer.record_seal(event.get("pubkey", ""), False)
            return False

        data = extract_event_data(event)
        kind = data.get("kind", 0)

        with self._lock:
            self._received_events[event_id] = data

        if kind == KIND_COMPACT_TIP:
            chain = data.get("chain", "A")
            height = data.get("height", 0)
            block_hash = data.get("hash", "")
            short_txids = data.get("short_txids", [])
            is_new = self.tip_relay.record_tip(chain, height, block_hash, short_txids,
                                               source_node=data.get("pubkey", ""))
            self.scorer.record_tip(data.get("pubkey", ""), is_new, 0)

        elif kind == KIND_SEAL_ATTEST:
            seal_id = data.get("seal_id", "")
            is_valid = is_blake2b_seal_id(seal_id) or seal_id.startswith("0x")
            self.scorer.record_seal(data.get("pubkey", ""), is_valid)

        for cb in self._listeners:
            try:
                cb(data)
            except Exception:
                pass

        logging.info(f"[Gossip] Przetworzono {KIND_V2_NAMES.get(kind, '?')}: {event_id[:16]}")
        return True

    def get_stats(self) -> Dict[str, Any]:
        """Zwraca podsumowanie stanu agregatora."""
        with self._lock:
            kinds_count = {}
            for data in self._received_events.values():
                k = data.get("kind", 0)
                kinds_count[k] = kinds_count.get(k, 0) + 1

        return {
            "total_events": len(self._received_events),
            "by_kind": {KIND_V2_NAMES.get(k, str(k)): v for k, v in kinds_count.items()},
            "tip_status": self.tip_relay.get_tip_diff(),
            "peer_scores": self.scorer.get_all_scores(),
            "trusted_peers": self.scorer.get_trusted_peers(),
        }
