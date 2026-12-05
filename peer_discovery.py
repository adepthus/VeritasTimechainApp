# -*- coding: utf-8 -*-
"""
Veritas Protocol — P2P Peer Discovery (v2.0)
=============================================
Dwuetapowe odkrywanie węzłów Veritas:
  1. mDNS (LAN): Broadcast local mesh address via multicast
  2. Nostr Peer Exchange (WAN): kind:30081 relay gossip

Architektura spersonalizowanych węzłów:
  - Każdy węzół Veritas ogłasza swój stan (chain heights, capabilities,
    address) przez Nostr kind:30081 lub mDNS TXT record
  - PeerScorer (z gossip_protocol.py) decyduje o jakości połączeń
  - PeerRegistry utrzymuje aktywną listę peerów z health scoring

BIP-110 compat: Wszystkie wiadomości discovery są off-chain
(pure P2P gossip), zero on-chain footprint.
"""

import hashlib
import json
import logging
import socket
import struct
import threading
import time
from typing import Any, Dict, List, Optional, Tuple

from wire_format import (
    MSG_PEER_ANNOUNCE, MSG_PEER_QUERY, MSG_PEER_REPLY,
    make_peer_announce, make_peer_query,
    decode_message,
)

# ── Constants ────────────────────────────────────────────────────────

MDNS_MULTICAST_ADDR = "224.0.0.251"
MDNS_PORT = 5353
MDNS_TTL = 120  # seconds
MDNS_INTERVAL_S = 60

VERITAS_SERVICE_TYPE = "_veritas-mesh._tcp"
VERITAS_TXT_VERSION = "2.0"
VERITAS_DEFAULT_PORT = 18333  # Default mesh port (matches P2P intent)

PEER_EXPIRY_S = 300  # 5 minutes without announce = stale
PEER_PRUNE_INTERVAL_S = 60
PEER_MAX_REGISTRY = 256


# ── Peer Record ─────────────────────────────────────────────────────

class PeerRecord:
    """Jeden węzeł P2P w rejestrze peerów."""

    __slots__ = (
        "node_id", "npub", "address", "port",
        "chain_a_height", "chain_b_height",
        "chain_a_hash", "chain_b_hash",
        "capabilities", "score", "last_seen",
        "source", "rtt_ms",
    )

    def __init__(self, node_id: str, npub: str = "", address: str = "",
                 port: int = VERITAS_DEFAULT_PORT):
        self.node_id = node_id
        self.npub = npub
        self.address = address
        self.port = port
        self.chain_a_height = 0
        self.chain_b_height = 0
        self.chain_a_hash = ""
        self.chain_b_hash = ""
        self.capabilities: List[str] = []
        self.score = 50.0
        self.last_seen = time.time()
        self.source = "unknown"  # "mdns" | "nostr" | "manual"
        self.rtt_ms = -1.0

    def update_from_announce(self, data: Dict[str, Any]):
        """Aktualizuje rekord z payloadu MSG_PEER_ANNOUNCE."""
        self.chain_a_height = data.get("h_a", self.chain_a_height)
        self.chain_b_height = data.get("h_b", self.chain_b_height)
        self.chain_a_hash = data.get("hash_a", self.chain_a_hash)
        self.chain_b_hash = data.get("hash_b", self.chain_b_hash)
        self.capabilities = data.get("caps", self.capabilities)
        self.address = data.get("addr") or data.get("address") or self.address
        if data.get("port"):
            try:
                self.port = int(data.get("port"))
            except (TypeError, ValueError):
                pass
        self.last_seen = time.time()

    @property
    def is_stale(self) -> bool:
        return (time.time() - self.last_seen) > PEER_EXPIRY_S

    @property
    def is_synced(self) -> bool:
        """Czy peer ma oba łańcuchy na sensownej wysokości?"""
        return self.chain_a_height > 0 and self.chain_b_height > 0

    def to_dict(self) -> Dict[str, Any]:
        return {
            "node_id": self.node_id,
            "npub": self.npub,
            "address": self.address,
            "port": self.port,
            "chain_a_height": self.chain_a_height,
            "chain_b_height": self.chain_b_height,
            "capabilities": self.capabilities,
            "score": round(self.score, 1),
            "last_seen": self.last_seen,
            "age_s": round(time.time() - self.last_seen, 1),
            "source": self.source,
            "rtt_ms": round(self.rtt_ms, 1),
        }


# ── Peer Registry ───────────────────────────────────────────────────

class PeerRegistry:
    """
    Centralny rejestr odkrytych peerów.
    Thread-safe. Automatycznie prune'uje stare wpisy.
    """

    def __init__(self, max_peers: int = PEER_MAX_REGISTRY):
        self._peers: Dict[str, PeerRecord] = {}
        self._lock = threading.Lock()
        self._max_peers = max_peers

    def upsert_from_announce(self, data: Dict[str, Any],
                             source: str = "unknown",
                             score: float = 50.0) -> Optional[PeerRecord]:
        """
        Dodaje lub aktualizuje peer na podstawie payloadu MSG_PEER_ANNOUNCE.
        Zwraca zaktualizowany PeerRecord.
        """
        node_id = data.get("node_id", "")
        if not node_id:
            return None

        with self._lock:
            if node_id in self._peers:
                peer = self._peers[node_id]
                peer.update_from_announce(data)
                peer.score = max(peer.score, score)
                peer.source = source
            else:
                if len(self._peers) >= self._max_peers:
                    self._prune_locked()

                peer = PeerRecord(
                    node_id=node_id,
                    npub=data.get("npub", ""),
                    address=data.get("addr", ""),
                )
                peer.update_from_announce(data)
                peer.score = score
                peer.source = source
                self._peers[node_id] = peer

        return peer

    def get_peer(self, node_id: str) -> Optional[PeerRecord]:
        with self._lock:
            return self._peers.get(node_id)

    def get_all_peers(self, include_stale: bool = False) -> List[PeerRecord]:
        with self._lock:
            peers = list(self._peers.values())
        if not include_stale:
            peers = [p for p in peers if not p.is_stale]
        return peers

    def get_best_peers(self, chain: str = "", min_score: float = 30,
                       limit: int = 10) -> List[PeerRecord]:
        """Zwraca top-N peerów wg score, opcjonalnie z min. wysokością łańcucha."""
        peers = self.get_all_peers(include_stale=False)
        if chain:
            chain = chain.upper()
            if chain == "A":
                peers = [p for p in peers if p.chain_a_height > 0]
            elif chain == "B":
                peers = [p for p in peers if p.chain_b_height > 0]

        peers = [p for p in peers if p.score >= min_score]
        peers.sort(key=lambda p: p.score, reverse=True)
        return peers[:limit]

    def get_stats(self) -> Dict[str, Any]:
        with self._lock:
            total = len(self._peers)
            stale = sum(1 for p in self._peers.values() if p.is_stale)
            synced = sum(1 for p in self._peers.values() if p.is_synced and not p.is_stale)
            by_source = {}
            for p in self._peers.values():
                by_source[p.source] = by_source.get(p.source, 0) + 1

        return {
            "total_peers": total,
            "active_peers": total - stale,
            "stale_peers": stale,
            "synced_peers": synced,
            "by_source": by_source,
            "avg_score": round(
                sum(p.score for p in self._peers.values()) / max(1, total), 1
            ),
        }

    def _prune_locked(self):
        """Usuwa stare i niskie-score peeri (wewnątrz lock)."""
        to_remove = []
        for nid, peer in self._peers.items():
            if peer.is_stale:
                to_remove.append(nid)
        for nid in to_remove:
            del self._peers[nid]

        if len(self._peers) > self._max_peers:
            sorted_peers = sorted(self._peers.items(), key=lambda x: x[1].score)
            while len(self._peers) > self._max_peers * 0.8 and sorted_peers:
                nid, _ = sorted_peers.pop(0)
                self._peers.pop(nid, None)


# ── mDNS LAN Discovery ──────────────────────────────────────────────

class MdnsDiscovery:
    """
    mDNS-based peer discovery for LAN.
    Bez external dependencies (zeroconf) — implementuje
    minimalny mDNS responder/querier przez raw UDP multicast.

    Dla produkcyjnego use-case zalecamy python-zeroconf, ale
    ta implementacja wystarczy do testów i LAN deployment.
    """

    def __init__(self, port: int = VERITAS_DEFAULT_PORT,
                 node_id: str = "", callback: Optional[callable] = None):
        self.port = port
        self.node_id = node_id or hashlib.blake2b(
            socket.gethostname().encode(), digest_size=8
        ).hexdigest()[:16]
        self.callback = callback
        self._running = False
        self._sock: Optional[socket.socket] = None
        self._thread: Optional[threading.Thread] = None

    def start(self):
        """Uruchamia mDNS listener i periodyczny broadcast."""
        if self._running:
            return
        self._running = True

        try:
            self._sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM, socket.IPPROTO_UDP)
            self._sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            if hasattr(socket, 'SO_REUSEPORT'):
                try:
                    self._sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEPORT, 1)
                except Exception:
                    pass
            self._sock.settimeout(2.0)
            self._sock.bind(('', MDNS_PORT))

            # Join multicast group
            mreq = struct.pack('4s4s',
                               socket.inet_aton(MDNS_MULTICAST_ADDR),
                               socket.inet_aton('0.0.0.0'))
            self._sock.setsockopt(socket.IPPROTO_IP, socket.IP_ADD_MEMBERSHIP, mreq)
        except Exception as e:
            logging.warning(f"[mDNS] Nie udało się otworzyć multicast socket: {e}")
            self._sock = None

        self._thread = threading.Thread(target=self._loop, daemon=True, name="MdnsDiscovery")
        self._thread.start()
        logging.info(f"[mDNS] Uruchomiono peer discovery (node_id={self.node_id}, port={self.port})")

    def stop(self):
        self._running = False
        if self._sock:
            try:
                self._sock.close()
            except Exception:
                pass
            self._sock = None

    def _loop(self):
        """Główna pętla: nasłuchuj broadcastów i wysyłaj periodycznie."""
        last_broadcast = 0.0

        while self._running:
            # Broadcast own presence
            if time.time() - last_broadcast > MDNS_INTERVAL_S:
                self._broadcast()
                last_broadcast = time.time()

            # Listen for others
            if self._sock:
                try:
                    data, addr = self._sock.recvfrom(4096)
                    self._handle_discovery_packet(data, addr)
                except socket.timeout:
                    pass
                except Exception as e:
                    logging.debug(f"[mDNS] Błąd odczytu: {e}")

    def _broadcast(self):
        """Wysyła mDNS-style announcement."""
        if not self._sock:
            return
        try:
            payload = json.dumps({
                "type": "veritas_peer",
                "version": VERITAS_TXT_VERSION,
                "node_id": self.node_id,
                "port": self.port,
                "service": VERITAS_SERVICE_TYPE,
            }).encode('utf-8')

            self._sock.sendto(payload, (MDNS_MULTICAST_ADDR, MDNS_PORT))
        except Exception as e:
            logging.debug(f"[mDNS] Błąd broadcast: {e}")

    def _handle_discovery_packet(self, data: bytes, addr: Tuple[str, int]):
        """Przetwarza otrzymany pakiet discovery."""
        try:
            msg = json.loads(data.decode('utf-8'))
            if msg.get("type") == "veritas_peer" and msg.get("node_id") != self.node_id:
                peer_data = {
                    "node_id": msg["node_id"],
                    "address": addr[0],
                    "port": msg.get("port", VERITAS_DEFAULT_PORT),
                    "caps": ["seal", "tip"],
                    "h_a": 0, "h_b": 0,
                    "hash_a": "", "hash_b": "",
                }
                if self.callback:
                    self.callback(peer_data, source="mdns")
        except Exception:
            pass

    def announce_with_data(self, chain_a_height: int, chain_b_height: int,
                           chain_a_hash: str, chain_b_hash: str):
        """
        Ręczny announce z danymi łańcucha (poza normalnym interwałem).
        Używane przez mesh_transport gdy peer się pyta.
        """
        if not self._sock:
            return
        try:
            payload = json.dumps({
                "type": "veritas_peer",
                "version": VERITAS_TXT_VERSION,
                "node_id": self.node_id,
                "port": self.port,
                "service": VERITAS_SERVICE_TYPE,
                "h_a": chain_a_height,
                "h_b": chain_b_height,
                "hash_a": chain_a_hash,
                "hash_b": chain_b_hash,
            }).encode('utf-8')
            self._sock.sendto(payload, (MDNS_MULTICAST_ADDR, MDNS_PORT))
        except Exception as e:
            logging.debug(f"[mDNS] Błąd announce: {e}")


# ── Nostr WAN Peer Exchange ──────────────────────────────────────────

class NostrPeerExchange:
    """
    Wykorzystuje istniejący relay pool (nostr_gossip.py) do peer discovery.
    Węzły publikują kind:30081 a inne węzły subskrybują i budują PeerRegistry.
    """

    def __init__(self, relay_pool=None, registry: Optional[PeerRegistry] = None,
                 scorer=None):
        self.relay_pool = relay_pool
        self.registry = registry or PeerRegistry()
        self.scorer = scorer
        self._running = False
        self._thread: Optional[threading.Thread] = None

    def start_background_sync(self):
        """Uruchamia periodyczne subskrypcje kind:30081."""
        if self._running:
            return
        self._running = True
        self._thread = threading.Thread(target=self._sync_loop, daemon=True,
                                        name="NostrPeerExchange")
        self._thread.start()

    def stop_background_sync(self):
        self._running = False

    def _sync_loop(self):
        """Pętla subskrybująca kind:30081 peer announcements."""
        try:
            import websocket
        except ImportError:
            return

        while self._running:
            if not self.relay_pool:
                time.sleep(5)
                continue

            for r_url in list(self.relay_pool.relays):
                if not self._running:
                    break
                try:
                    ws = websocket.create_connection(r_url, timeout=5)
                    from gossip_protocol import KIND_PEER_ANNOUNCE
                    sub = json.dumps(["REQ", "peer_discovery",
                                      {"kinds": [KIND_PEER_ANNOUNCE], "limit": 50}])
                    ws.send(sub)

                    start = time.time()
                    while time.time() - start < 3:
                        try:
                            raw = ws.recv()
                            data = json.loads(raw)
                            if isinstance(data, list) and len(data) >= 3 and data[0] == "EVENT":
                                ev = data[2]
                                from gossip_protocol import verify_v2_event, extract_event_data
                                valid, _ = verify_v2_event(ev)
                                if valid:
                                    peer_data = extract_event_data(ev)
                                    self.registry.upsert_from_announce(
                                        peer_data, source="nostr",
                                        score=self.scorer.get_score(peer_data.get("pubkey", ""))
                                        if self.scorer else 50.0
                                    )
                            elif isinstance(data, list) and data[0] == "EOSE":
                                break
                        except Exception:
                            break
                    ws.close()
                except Exception as e:
                    logging.debug(f"[Nostr PeerExchange] Błąd na {r_url}: {e}")

            for _ in range(60):
                if not self._running:
                    break
                time.sleep(1)


# ── Unified Discovery Manager ────────────────────────────────────────

class PeerDiscoveryManager:
    """
    Połączony manager odkrywania peerów:
      - mDNS (LAN) — szybkie, automatyczne
      - Nostr (WAN) — globalne, przez relaye
      - Manual — ręczne dodawanie peerów

    Zapewnia jedną spójną PeerRegistry niezależnie od źródła.
    """

    def __init__(self, relay_pool=None, node_id: str = ""):
        self.registry = PeerRegistry()
        self._scorer = None

        self.mdns = MdnsDiscovery(
            node_id=node_id,
            callback=self._on_peer_discovered,
        )
        self.nostr = NostrPeerExchange(
            relay_pool=relay_pool,
            registry=self.registry,
            scorer=self._scorer,
        )

    @property
    def scorer(self):
        return self._scorer

    @scorer.setter
    def scorer(self, val):
        self._scorer = val
        if hasattr(self, 'nostr') and self.nostr is not None:
            self.nostr.scorer = val

    def start(self):
        """Uruchamia oba mechanizmy discovery."""
        self.mdns.start()
        self.nostr.start_background_sync()
        logging.info("[PeerDiscovery] mDNS + Nostr peer exchange uruchomione")

    def stop(self):
        self.mdns.stop()
        self.nostr.stop_background_sync()

    def add_peer_manual(self, address: str, port: int = VERITAS_DEFAULT_PORT,
                        node_id: str = "") -> PeerRecord:
        """Ręczne dodanie peera (np. z configu)."""
        if not node_id:
            node_id = hashlib.blake2b(
                f"{address}:{port}".encode(), digest_size=8
            ).hexdigest()[:16]

        data = {
            "node_id": node_id,
            "addr": address,
            "address": address,
            "port": port,
            "caps": ["seal", "tip"],
            "h_a": 0, "h_b": 0,
            "hash_a": "", "hash_b": "",
        }
        score = self._scorer.get_score(node_id) if self._scorer else 50.0
        peer = self.registry.upsert_from_announce(data, source="manual", score=score)
        logging.info(f"[PeerDiscovery] Dodano peera ręcznie: {address}:{port} (id={node_id})")
        return peer

    def announce_self(self, chain_a_height: int, chain_b_height: int,
                      chain_a_hash: str, chain_b_hash: str):
        """Ogłasza swój stan sieciowy (przez mDNS i przyszły Nostr announce)."""
        self.mdns.announce_with_data(chain_a_height, chain_b_height,
                                     chain_a_hash, chain_b_hash)

    def _on_peer_discovered(self, peer_data: Dict[str, Any], source: str = "unknown"):
        """Callback z mDNS — aktualizuje registry z uwzględnieniem scoringu."""
        node_id = peer_data.get("node_id", "")
        score = self._scorer.get_score(node_id) if self._scorer else 50.0
        self.registry.upsert_from_announce(peer_data, source=source, score=score)

    def get_stats(self) -> Dict[str, Any]:
        return {
            "registry": self.registry.get_stats(),
            "mdns_running": self.mdns._running,
            "nostr_running": self.nostr._running,
        }

    def get_topology(self) -> Dict[str, Any]:
        """
        Zwraca pełną topologię sieci dla UI dashboard:
        lista peerów, ich stany, score, odległości.
        """
        peers = self.registry.get_all_peers(include_stale=False)
        return {
            "peers": [p.to_dict() for p in peers],
            "best_chain_a": max((p.chain_a_height for p in peers), default=0),
            "best_chain_b": max((p.chain_b_height for p in peers), default=0),
            "synced_count": sum(1 for p in peers if p.is_synced),
            "total_active": len(peers),
            "stats": self.registry.get_stats(),
        }
