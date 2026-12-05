# -*- coding: utf-8 -*-
"""
Veritas Mesh Runtime — most między warstwą P2P (wire/gossip/discovery/Noise NK)
a GUI. Mesh NIE startuje sam z aplikacją: użytkownik włącza go w monitorze.
"""
from __future__ import annotations

import hashlib
import logging
import threading
import time
from collections import deque
from typing import Any, Deque, Dict, List, Optional
import wire_format

from gossip_protocol import GossipAggregator, PeerScorer
from mesh_transport import MESH_PORT, MeshNode
from peer_discovery import PeerDiscoveryManager, PeerRecord


class MeshRuntime:
    """Wątek-bezpieczny runtime meshu dla okna głównego i dialogu monitora."""

    def __init__(self, config=None, dry_run: bool = False):
        self.config = config
        self.dry_run = bool(dry_run)
        self.node: Optional[MeshNode] = None
        self.discovery: Optional[PeerDiscoveryManager] = None
        self.aggregator = GossipAggregator()
        self.scorer = self.aggregator.scorer
        self._lock = threading.Lock()
        self._started = False
        self._log: Deque[str] = deque(maxlen=80)
        self._last_error = ""
        self.aggregator.register_listener(self._on_gossip)

    def _cfg(self, key: str, default=None):
        if self.config is None:
            return default
        try:
            return self.config.get(key, default)
        except Exception:
            return default

    def _log_line(self, msg: str):
        ts = time.strftime("%H:%M:%S")
        with self._lock:
            self._log.append(f"[{ts}] {msg}")
        logging.info(f"[MeshRuntime] {msg}")

    def _on_gossip(self, event: Dict[str, Any]):
        kind = event.get("kind", 0)
        if kind == 30079:
            self._log_line(f"gossip tip: A={event.get('chain_a_height', event.get('height'))} B={event.get('chain_b_height', 0)}")
        elif kind == 30080:
            sid = str(event.get("seal_id", ""))[:12]
            self._log_line(f"gossip seal: {sid}...")
        elif kind == 30081:
            nid = str(event.get("node_id", event.get("pubkey", "")))[:12]
            self._log_line(f"gossip peer announce: {nid}...")

    @property
    def running(self) -> bool:
        return self._started

    def start(self) -> bool:
        if self._started:
            return True
        port = int(self._cfg("mesh_port", MESH_PORT) or MESH_PORT)
        listen_lan = bool(self._cfg("mesh_listen_lan", False))
        bind_host = "0.0.0.0" if listen_lan else "127.0.0.1"
        node_id = str(self._cfg("mesh_node_id", "") or "")

        if self.dry_run:
            self.node = MeshNode(node_id=node_id or "dry-run", port=port, bind_host=bind_host)
            self.discovery = PeerDiscoveryManager(node_id=self.node.node_id)
            self.discovery.scorer = self.scorer
            self.node.registry = self.discovery.registry
            self._started = True
            self._last_error = ""
            self._log_line(f"dry-run start node={self.node.node_id} bind={bind_host}:{port}")
            return True

        try:
            self.node = MeshNode(node_id=node_id, port=port, bind_host=bind_host)
            self.node.start()
            if not getattr(self.node, "_running", False):
                raise RuntimeError(f"serwer mesh nie wystartował na {bind_host}:{port}")
            self.discovery = PeerDiscoveryManager(node_id=self.node.node_id)
            self.discovery.scorer = self.scorer
            self.node.registry = self.discovery.registry
            try:
                self.discovery.start()
            except Exception as disc_err:
                self._log_line(f"discovery częściowe: {disc_err}")
            self._started = True
            self._last_error = ""
            if self.config is not None:
                try:
                    self.config.set("mesh_enabled", True)
                    if not node_id:
                        self.config.set("mesh_node_id", self.node.node_id)
                    self.config.save()
                except Exception as cfg_err:
                    logging.debug(f"[MeshRuntime] Błąd zapisu konfiguracji przy starcie: {cfg_err}")
            self._log_line(f"start node={self.node.node_id} bind={bind_host}:{port}")
            return True
        except Exception as e:
            self._last_error = str(e)
            self._log_line(f"błąd startu: {e}")
            self.stop()
            return False

    def stop(self):
        if self.discovery is not None:
            try:
                self.discovery.stop()
            except Exception as disc_err:
                logging.debug(f"[MeshRuntime] Błąd zatrzymywania discovery: {disc_err}")
        if self.node is not None:
            try:
                self.node.stop()
            except Exception as node_err:
                logging.debug(f"[MeshRuntime] Błąd zatrzymywania węzła: {node_err}")
        was = self._started
        self._started = False
        if self.config is not None:
            try:
                self.config.set("mesh_enabled", False)
                self.config.save()
            except Exception as cfg_err:
                logging.debug(f"[MeshRuntime] Błąd zapisu konfiguracji przy zatrzymaniu: {cfg_err}")
        if was:
            self._log_line("stop")

    def add_peer_manual(self, address: str, port: int = MESH_PORT) -> Optional[PeerRecord]:
        address = (address or "").strip()
        if not address:
            return None
        if self.discovery is None:
            self.discovery = PeerDiscoveryManager()
            self.discovery.scorer = self.scorer
        if self.node is not None:
            self.node.registry = self.discovery.registry
        peer = self.discovery.add_peer_manual(address, int(port))
        self._log_line(f"ręczny peer {address}:{port}")
        return peer

    def connect_peer(self, address: str, port: int) -> bool:
        if not self._started or self.node is None:
            self._last_error = "mesh wyłączony"
            return False
        if self.dry_run:
            self._log_line(f"dry-run connect {address}:{port}")
            return True
        ok = bool(self.node.connect_to_peer(address, int(port)))
        self._log_line(f"{'OK' if ok else 'FAIL'} connect {address}:{port}")
        return ok

    def announce(self, height_a: int = 0, height_b: int = 0,
                 hash_a: str = "", hash_b: str = ""):
        if self.discovery is None:
            return
        try:
            self.discovery.announce_self(int(height_a or 0), int(height_b or 0),
                                         hash_a or "", hash_b or "")
            self._log_line(f"announce A={height_a} B={height_b}")
        except Exception as e:
            self._log_line(f"announce error: {e}")

    def broadcast_seal(self, seal_id: str, height_a: int = 0, height_b: int = 0,
                       block_hash: str = "", voice_power: float = 0.0, glyph: str = ""):
        """Rozgłasza poświadczenie pieczęci L3 (SealAttest) do siatki P2P i protokołu Gossip."""
        if not seal_id:
            return
        node_pk = self.node.node_id if self.node else "local_node"
        ev_id = hashlib.sha256(f"{seal_id}_{time.time()}".encode()).hexdigest()
        data = {
            "kind": 30080,
            "event_id": ev_id,
            "pubkey": node_pk,
            "seal_id": str(seal_id),
            "chain_a_height": height_a,
            "chain_b_height": height_b,
            "created_at": int(time.time()),
        }
        with self.aggregator._lock:
            self.aggregator._received_events[ev_id] = data
        for cb in self.aggregator._listeners:
            try:
                cb(data)
            except Exception:
                pass

        # Rzeczywista emisja ramki binarnej do połączonych peerów w siatce P2P Mesh
        if self.node and self._started:
            try:
                payload = wire_format.make_seal_attest(
                    seal_id=str(seal_id),
                    chain="dual",
                    height=int(height_a or 0),
                    block_hash=str(block_hash or ""),
                    signer_pubkey=str(node_pk),
                    voice_power=float(voice_power or 0.0),
                    glyph=str(glyph or ""),
                )
                taproot = getattr(getattr(self, "identity", None), "taproot", None)
                if taproot is not None and hasattr(taproot, "privkey"):
                    payload = wire_format.sign_seal_attest(payload, taproot)
                else:
                    self._log_line("pieczęć v1 bez podpisu — odbiorca oznaczy ją jako brak autora")
                results = self.node.broadcast(wire_format.MSG_SEAL_ATTEST, payload)
                success_count = sum(1 for v in results.values() if v)
                total_count = len(results)
                self._log_line(f"🔱 Rozgłoszono Pieczęć L3 {seal_id[:16]}... do P2P Gossip (wysłano do {success_count}/{total_count} peerów)")
            except Exception as broadcast_err:
                self._log_line(f"🔱 Błąd rozgłaszania pieczęci L3 do sieci P2P: {broadcast_err}")
        else:
            self._log_line(f"🔱 Zarejestrowano Pieczęć L3 {seal_id[:16]}... lokalnie (mesh offline)")

    def snapshot(self) -> Dict[str, Any]:
        node_stats = self.node.get_stats() if self.node else {}
        topo = self.discovery.get_topology() if self.discovery else {
            "peers": [], "total_active": 0, "synced_count": 0, "stats": {},
        }
        connected = set(node_stats.get("peers") or [])
        peers: List[Dict[str, Any]] = []
        for p in topo.get("peers") or []:
            row = dict(p)
            addr = f"{p.get('address', '')}:{p.get('port', '')}"
            row["connected"] = addr in connected or str(p.get("node_id")) in connected
            peers.append(row)
        with self._lock:
            log = list(self._log)
        return {
            "running": self._started,
            "dry_run": self.dry_run,
            "node_id": node_stats.get("node_id", ""),
            "port": node_stats.get("port", self._cfg("mesh_port", MESH_PORT)),
            "bind_host": node_stats.get("bind_host", ""),
            "connections": node_stats.get("connections", 0),
            "connected_ids": list(connected),
            "peers": peers,
            "topology": topo,
            "gossip": self.aggregator.get_stats(),
            "log": log,
            "last_error": self._last_error,
        }
