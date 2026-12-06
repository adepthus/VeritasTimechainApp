# -*- coding: utf-8 -*-
"""
Veritas Protocol — P2P Gossip & Distributed Verification Layer (Nostr Relays)
==============================================================================
Moduł rozgłaszania i weryfikacji pieczęci Veritas (Seal Signatures), dowodów
OpenTimestamps oraz atestacji L3 przez globalną sieć rozproszonych relayów Nostr.

Standardy zdarzeń Nostr:
  - kind: 1040  (OpenTimestamps / Bitcoin Attestation Announcement)
  - kind: 30078 (Veritas ASMP Epistemic Seal Announcement — Parameterized Replaceable)

Tagi:
  ["d", seal_id]
  ["block", blockheight]
  ["glyph", glyph]
  ["commitment", commitment]
  ["ots", ots_proof_base64]
  ["vp", voice_power]
"""

import hmac
import json
import time
import hashlib
import logging
import threading
from typing import List, Dict, Any, Optional, Tuple, Callable
from urllib.parse import urlparse

_LOCAL_HOSTS = {'127.0.0.1', 'localhost', '::1', '[::1]'}
_DEFAULT_TOR_PROXY = "socks5h://127.0.0.1:9050"

# Domyślne globalne relaye Nostr
DEFAULT_NOSTR_RELAYS = [
    "wss://relay.damus.io",
    "wss://nos.today",
    "wss://relay.primal.net",
    "wss://nostr.mom",
    "wss://relay.nostr.band"
]

KIND_OTS_ATTESTATION = 1040
KIND_VERITAS_SEAL = 30078


def create_nostr_event_id(pubkey_hex: str, created_at: int, kind: int, tags: list, content: str) -> str:
    """Oblicza 32-bajtowy skrót SHA256 identyfikatora zdarzenia Nostr (NIP-01)."""
    serialized = json.dumps([0, pubkey_hex.lower(), created_at, kind, tags, content], separators=(',', ':'), ensure_ascii=False)
    return hashlib.sha256(serialized.encode('utf-8')).hexdigest()


def sign_nostr_event(nostr_profile: Any, kind: int, tags: list, content: str) -> Dict[str, Any]:
    """
    Tworzy i podpisuje kryptograficznie zdarzenie Nostr sygnaturą Schnorra (BIP-340)
    wyprowadzoną ze ścieżki m/44'/1237'/0'/0/0 tożsamości suwerennej.
    """
    pubkey_hex = nostr_profile.pubkey_hex.lower()
    created_at = int(time.time())
    event_id = create_nostr_event_id(pubkey_hex, created_at, kind, tags, content)
    
    # Podpis Schnorra BIP-340 dla 32-bajtowego event_id
    sig_hex = nostr_profile.sign_event_hash(bytes.fromhex(event_id))
    
    event = {
        "id": event_id,
        "pubkey": pubkey_hex,
        "created_at": created_at,
        "kind": kind,
        "tags": tags,
        "content": content,
        "sig": sig_hex
    }
    return event


def verify_nostr_seal_event(event: Dict[str, Any]) -> Tuple[bool, str]:
    """
    Weryfikuje poprawność kryptograficzną zdarzenia Nostr:
      1. Poprawność obliczenia event_id (NIP-01 hash)
      2. Weryfikacja sygnatury Schnorra (BIP-340) względem x-only pubkey
    """
    try:
        event_id = event.get("id", "")
        pubkey_hex = event.get("pubkey", "")
        created_at = event.get("created_at", 0)
        kind = event.get("kind", 0)
        tags = event.get("tags", [])
        content = event.get("content", "")
        sig_hex = event.get("sig", "")
        
        # 1. Sprawdź hash
        expected_id = create_nostr_event_id(pubkey_hex, created_at, kind, tags, content)
        import hmac
        if not hmac.compare_digest(event_id.lower(), expected_id.lower()):
            return False, "Niepoprawny skrót identyfikatora zdarzenia Nostr (event_id mismatch)."
            
        # 2. Sprawdź sygnaturę Schnorra (BIP-340)
        from embit import ec
        pubkey = ec.PublicKey.from_xonly(bytes.fromhex(pubkey_hex))
        sig = ec.SchnorrSig.parse(bytes.fromhex(sig_hex))
        
        if not pubkey.schnorr_verify(sig, bytes.fromhex(event_id)):
            return False, "Niepoprawna sygnatura Schnorra BIP-340 dla zdarzenia Nostr."
            
        return True, "Zdarzenie Nostr zweryfikowane kryptograficznie pomyślnie."
    except Exception as e:
        return False, f"Błąd walidacji zdarzenia Nostr: {e}"


class NostrRelayStats:
    """Metryki diagnostyczne i stan zdrowia pojedynczego relaya Nostr."""
    def __init__(self, url: str):
        self.url = url
        self.status = "untested"  # online, offline, connecting, untested
        self.latency_ms = -1.0
        self.last_seen_utc = "Nigdy"
        self.last_publish_utc = "Brak"
        self.published_count = 0
        self.failed_count = 0
        self.software = "N/A"
        self.version = "N/A"
        self.supported_nips = []

    def to_dict(self) -> Dict[str, Any]:
        return {
            "url": self.url,
            "status": self.status,
            "latency_ms": round(self.latency_ms, 1) if self.latency_ms >= 0 else "---",
            "last_seen_utc": self.last_seen_utc,
            "last_publish_utc": self.last_publish_utc,
            "published_count": self.published_count,
            "failed_count": self.failed_count,
            "software": self.software,
            "supported_nips": self.supported_nips
        }


class NostrRelayPool:
    """Menedżer puli połączeń WebSocket z relayami Nostr z diagnostyką i wyszukiwarką."""

    def __init__(self, relays: Optional[List[str]] = None, tor_proxy: Optional[str] = None):
        self.relays = relays or list(DEFAULT_NOSTR_RELAYS)
        self.tor_proxy = tor_proxy
        self.received_seals: List[Dict[str, Any]] = []
        self._listeners: List[Callable[[Dict[str, Any]], None]] = []
        self._running = False
        self._lock = threading.Lock()
        self.stats: Dict[str, NostrRelayStats] = {r: NostrRelayStats(r) for r in self.relays}

    def add_relay(self, relay_url: str):
        if relay_url not in self.relays:
            self.relays.append(relay_url)
            self.stats[relay_url] = NostrRelayStats(relay_url)

    def remove_relay(self, relay_url: str):
        if relay_url in self.relays:
            self.relays.remove(relay_url)
            self.stats.pop(relay_url, None)

    def _resolve_tor_proxy(self, url: str = "") -> Optional[str]:
        """Wyznacza URL proxy Tor SOCKS5h dla podanego relaya/URL.

        Priorytet:
          1. Localhost -> brak proxy (brak wycieku IP, Tor i tak odrzuca localhost).
          2. Jawnie ustawione `self.tor_proxy`.
          3. Fallback do `ConfigManager.last_instance()` gdy `tor_enabled=True`.
          4. Domena `.onion` -> wymuszone `socks5h://127.0.0.1:9050`.
        Normalizuje `socks5://` do `socks5h://`, aby DNS nigdy nie wyciekał poza Tor.
        """
        host = (urlparse(url).hostname or "").lower().strip("[]") if url else ""
        if host in _LOCAL_HOSTS:
            return None

        proxy: Optional[str] = self.tor_proxy.strip() if isinstance(self.tor_proxy, str) and self.tor_proxy.strip() else None

        if not proxy:
            try:
                from timechain_config import ConfigManager
                cfg = ConfigManager.last_instance()
                if cfg is not None:
                    if hasattr(cfg, "get_tor_proxy_url"):
                        proxy = cfg.get_tor_proxy_url()
                    elif hasattr(cfg, "get") and cfg.get("tor_enabled", False):
                        p_host = cfg.get("tor_proxy_host", "127.0.0.1")
                        p_port = cfg.get("tor_proxy_port", 9050)
                        proxy = f"socks5h://{p_host}:{p_port}"
            except Exception:
                proxy = None

        if not proxy and host.endswith(".onion"):
            proxy = _DEFAULT_TOR_PROXY

        if not proxy:
            return None

        proxy = proxy.strip()
        if "://" not in proxy:
            proxy = f"socks5h://{proxy}"
        elif proxy.lower().startswith("socks5://"):
            proxy = "socks5h://" + proxy[len("socks5://"):]
        return proxy

    def _ws_proxy_kwargs(self, relay_url: str) -> Dict[str, Any]:
        """Buduje argumenty proxy dla `websocket.create_connection` (bez wycieku IP/DNS)."""
        proxy = self._resolve_tor_proxy(relay_url)
        if not proxy:
            return {}
        parsed = urlparse(proxy)
        host = parsed.hostname or "127.0.0.1"
        port = parsed.port or 9050
        scheme = (parsed.scheme or "socks5h").lower()
        proxy_type = "socks5h" if scheme in ("socks5", "socks5h", "") else scheme
        kwargs: Dict[str, Any] = {
            "http_proxy_host": host,
            "http_proxy_port": port,
            "proxy_type": proxy_type,
        }
        if parsed.username:
            kwargs["http_proxy_auth"] = (parsed.username, parsed.password or "")
        return kwargs

    # ── PANEL ZDROWIA RELAYÓW (D.1) ───────────────────────────────────────────

    def ping_relay(self, relay_url: str, timeout: float = 3.5) -> Dict[str, Any]:
        """
        Mierzy opóźnienie RTT (latency w ms) oraz pobiera metadane NIP-11 relaya.
        """
        stat = self.stats.setdefault(relay_url, NostrRelayStats(relay_url))
        start_t = time.time()
        
        ws = None
        try:
            import websocket
            stat.status = "connecting"
            ws = websocket.create_connection(
                relay_url, timeout=timeout, **self._ws_proxy_kwargs(relay_url)
            )
            
            # Wyślij ping lub zapytanie REQ z natychmiastowym CLOSE
            ws.send(json.dumps(["REQ", "ping_test", {"kinds": [1], "limit": 1}]))
            ws.settimeout(timeout)
            try:
                _ = ws.recv()
            except Exception:
                pass
            ws.send(json.dumps(["CLOSE", "ping_test"]))

            rtt = (time.time() - start_t) * 1000.0
            stat.latency_ms = rtt
            stat.status = "online"
            stat.last_seen_utc = time.strftime("%Y-%m-%d %H:%M:%SZ", time.gmtime())
        except Exception as e:
            stat.status = "offline"
            stat.latency_ms = -1.0
            logging.debug(f"[Nostr Health] Ping do {relay_url} nie powiódł się: {e}")
        finally:
            if ws is not None:
                try:
                    ws.close()
                except Exception:
                    pass

        # Próba pobrania dokumentu NIP-11 przez HTTP/HTTPS (z poszanowaniem proxy Tor)
        try:
            import requests
            http_url = relay_url.replace("wss://", "https://").replace("ws://", "http://")
            req_kwargs: Dict[str, Any] = {
                "headers": {"Accept": "application/nostr+json"},
                "timeout": 2.0,
            }
            proxy_url = self._resolve_tor_proxy(http_url)
            if proxy_url:
                req_kwargs["proxies"] = {"http": proxy_url, "https": proxy_url}
            r = requests.get(http_url, **req_kwargs)
            if r.status_code == 200:
                doc = r.json()
                stat.software = doc.get("software", "N/A")
                stat.version = doc.get("version", "N/A")
                stat.supported_nips = doc.get("supported_nips", [])
        except Exception:
            pass

        return stat.to_dict()

    def refresh_all_relay_health(self) -> List[Dict[str, Any]]:
        """Odświeża stan zdrowia wszystkich relayów równolegle w wątkach roboczych."""
        threads = []
        for r_url in list(self.relays):
            t = threading.Thread(target=self.ping_relay, args=(r_url,), daemon=True)
            threads.append(t)
            t.start()

        for t in threads:
            t.join(timeout=4.0)

        return self.get_relays_health_summary()

    def get_relays_health_summary(self) -> List[Dict[str, Any]]:
        """Zwraca listę podsumowań stanu zdrowia relayów dla panelu UI."""
        return [self.stats[r].to_dict() for r in self.relays if r in self.stats]

    # ── PUBLIKACJA I TWORZENIE PIECZĘCI ──────────────────────────────────────

    def create_seal_event(self,
                          nostr_profile: Any,
                          seal_id: str,
                          blockheight: int,
                          glyph: str,
                          commitment: str,
                          ots_proof_b64: str = "",
                          voice_power: float = 0.0) -> Dict[str, Any]:
        """Tworzy podpisane zdarzenie Nostr kind:30078 z pieczęcią Veritas."""
        tags = [
            ["d", seal_id],
            ["block", str(blockheight)],
            ["glyph", str(glyph)],
            ["commitment", str(commitment)],
            ["vp", f"{voice_power:.2f}"],
            ["client", "Veritas-Timechain-Suite/v1.0"]
        ]
        if ots_proof_b64:
            tags.append(["ots", ots_proof_b64])
            
        content_dict = {
            "protocol": "Veritas-ASMP",
            "version": "10.3",
            "seal_id": seal_id,
            "blockheight": blockheight,
            "glyph": glyph,
            "commitment": commitment,
            "voice_power": voice_power,
            "timestamp": time.time()
        }
        content = json.dumps(content_dict, ensure_ascii=False)
        return sign_nostr_event(nostr_profile, KIND_VERITAS_SEAL, tags, content)

    def publish_event(self, event: Dict[str, Any]) -> Dict[str, bool]:
        """
        Rozsyła zdarzenie Nostr do skonfigurowanych relayów przez WebSocket (fail-closed).
        Wymaga potwierdzenia NIP-01 `["OK", event_id, true, message]` zanim oznaczy relay jako True.
        Rejestruje statystyki udanych/nieudanych publikacji.
        """
        results: Dict[str, bool] = {}
        message = json.dumps(["EVENT", event])
        expected_event_id = str(event.get("id", "")).lower()
        now_str = time.strftime("%Y-%m-%d %H:%M:%SZ", time.gmtime())
        
        try:
            import websocket
        except ImportError:
            logging.error(
                "[Nostr Gossip] Brak biblioteki 'websocket-client' — publikacja niemożliwa (fail-closed)."
            )
            for r in self.relays:
                results[r] = False
                stat = self.stats.setdefault(r, NostrRelayStats(r))
                stat.failed_count += 1
                stat.status = "offline"
            return results

        def _send_to_relay(relay_url: str):
            with self._lock:
                stat = self.stats.setdefault(relay_url, NostrRelayStats(relay_url))
            ws = None
            try:
                ws = websocket.create_connection(
                    relay_url, timeout=4, **self._ws_proxy_kwargs(relay_url)
                )
                ws.send(message)

                accepted = False
                relay_responded = False
                ok_reason = ""
                for _ in range(5):
                    raw_res = ws.recv()
                    if not raw_res:
                        break
                    try:
                        parsed = json.loads(raw_res)
                    except Exception:
                        break
                    if isinstance(parsed, list) and len(parsed) >= 3 and parsed[0] == "OK":
                        relay_responded = True
                        resp_id = str(parsed[1]).lower() if parsed[1] is not None else ""
                        resp_ok = parsed[2]
                        ok_reason = str(parsed[3]) if len(parsed) >= 4 and parsed[3] is not None else ""
                        id_matches = bool(expected_event_id) and hmac.compare_digest(resp_id, expected_event_id)
                        accepted = id_matches and (resp_ok is True)
                        break

                with self._lock:
                    if accepted:
                        results[relay_url] = True
                        stat.published_count += 1
                        stat.last_publish_utc = now_str
                        stat.last_seen_utc = now_str
                        stat.status = "online"
                        logging.info(f"[Nostr Gossip] Relay {relay_url} potwierdził OK zdarzenie {expected_event_id[:12]}...")
                    else:
                        results[relay_url] = False
                        stat.failed_count += 1
                        if relay_responded:
                            stat.last_seen_utc = now_str
                            stat.status = "online"
                        logging.warning(
                            f"[Nostr Gossip] Relay {relay_url} odrzucił lub nie potwierdził NIP-01 OK "
                            f"dla zdarzenia {expected_event_id[:12]}... ({ok_reason or 'brak OK'})"
                        )
            except Exception as err:
                logging.debug(f"[Nostr Gossip] Błąd wysyłania do {relay_url}: {err}")
                with self._lock:
                    results[relay_url] = False
                    stat.failed_count += 1
                    stat.status = "offline"
            finally:
                if ws is not None:
                    try:
                        ws.close()
                    except Exception:
                        pass

        threads = []
        for r_url in self.relays:
            t = threading.Thread(target=_send_to_relay, args=(r_url,), daemon=True)
            threads.append(t)
            t.start()

        for t in threads:
            t.join(timeout=4.5)

        with self._lock:
            for r_url in self.relays:
                results.setdefault(r_url, False)

        return results

    # ── WYSZUKIWARKA & EKSPLORATOR PIECZĘCI (D.2) ─────────────────────────────

    def query_seals_by_id_or_txid(self, query_str: str,
                                  relays: Optional[List[str]] = None,
                                  timeout: float = 4.0) -> List[Dict[str, Any]]:
        """
        Przeszukuje relaye Nostr pod kątem zdarzeń pieczęci Veritas (seal_id / block / commitment).
        Weryfikuje kryptograficznie każde odebrane zdarzenie (NIP-01 + BIP-340).
        """
        clean_q = query_str.strip()
        if not clean_q:
            return []

        target_relays = relays or self.relays
        found_events: Dict[str, Dict[str, Any]] = {}
        
        try:
            import websocket
        except ImportError:
            # Fallback na lokalnie odebrane pieczęcie
            with self._lock:
                return [
                    e for e in self.received_seals
                    if clean_q.lower() in json.dumps(e).lower()
                ]

        def _query_relay(relay_url: str):
            ws = None
            try:
                ws = websocket.create_connection(
                    relay_url, timeout=timeout, **self._ws_proxy_kwargs(relay_url)
                )
                # Zapytanie z filtrem tagu "d" (seal_id) oraz filtrem kind
                filter_d = {"kinds": [KIND_VERITAS_SEAL, KIND_OTS_ATTESTATION], "#d": [clean_q], "limit": 25}
                filter_block = {"kinds": [KIND_VERITAS_SEAL], "#block": [clean_q], "limit": 25}
                
                ws.send(json.dumps(["REQ", "seal_search", filter_d, filter_block]))
                
                start_time = time.time()
                while time.time() - start_time < timeout:
                    try:
                        raw = ws.recv()
                        if not raw: break
                        msg = json.loads(raw)
                        if isinstance(msg, list) and len(msg) >= 3 and msg[0] == "EVENT":
                            ev = msg[2]
                            ev_id = ev.get("id")
                            with self._lock:
                                already_seen = not ev_id or ev_id in found_events
                            if not already_seen:
                                valid, _ = verify_nostr_seal_event(ev)
                                if valid:
                                    # Dodatkowe metadane dla czytelności
                                    try:
                                        from embit import bech32
                                        pub_bytes = bytes.fromhex(ev.get("pubkey", ""))
                                        data5 = bech32.convertbits(pub_bytes, 8, 5, True)
                                        npub = bech32.bech32_encode(bech32.Encoding.BECH32, "npub", data5)
                                        ev["signer_npub"] = npub or ev.get("pubkey", "")
                                    except Exception:
                                        ev["signer_npub"] = ev.get("pubkey", "")

                                    with self._lock:
                                        found_events[ev_id] = ev
                        elif isinstance(msg, list) and msg[0] == "EOSE":
                            break
                    except Exception:
                        break
            except Exception as q_err:
                logging.debug(f"[Nostr Explorer] Błąd wyszukiwania na {relay_url}: {q_err}")
            finally:
                if ws is not None:
                    try:
                        ws.close()
                    except Exception:
                        pass

        threads = []
        for r_url in target_relays:
            t = threading.Thread(target=_query_relay, args=(r_url,), daemon=True)
            threads.append(t)
            t.start()

        for t in threads:
            t.join(timeout=timeout + 0.5)

        return list(found_events.values())

    def aggregate_seal_attestations(self, seal_id: str, relays: Optional[List[str]] = None) -> Dict[str, Any]:
        """
        Agreguje wszystkie poświadczenia danej pieczęci z relayów Nostr:
        wylicza sumaryczną masę epistemiczną (Voice Power) i unikalnych sygnatariuszy.
        """
        events = self.query_seals_by_id_or_txid(seal_id, relays=relays)
        unique_signers = set()
        total_voice_power = 0.0
        blockheights = []

        for ev in events:
            signer = ev.get("pubkey", "")
            if signer and signer not in unique_signers:
                unique_signers.add(signer)
                # Wyciągnij Voice Power z tagów
                for tag in ev.get("tags", []):
                    if len(tag) >= 2 and tag[0] == "vp":
                        try:
                            total_voice_power += float(tag[1])
                        except ValueError:
                            pass
                    elif len(tag) >= 2 and tag[0] == "block":
                        try:
                            blockheights.append(int(tag[1]))
                        except ValueError:
                            pass

        return {
            "seal_id": seal_id,
            "attestations_count": len(events),
            "unique_signers_count": len(unique_signers),
            "unique_signers": list(unique_signers),
            "total_voice_power": round(total_voice_power, 2),
            "min_block": min(blockheights) if blockheights else 0,
            "max_block": max(blockheights) if blockheights else 0,
            "events": events
        }

    # ── NASŁUCH I TŁO ────────────────────────────────────────────────────────

    def register_listener(self, callback: Callable[[Dict[str, Any]], None]):
        """Rejestruje funkcję wywoływaną po odebraniu nowej zweryfikowanej pieczęci."""
        with self._lock:
            if callback not in self._listeners:
                self._listeners.append(callback)

    def start_background_sync(self):
        """Uruchamia wątek tła nasłuchujący pieczęci od innych węzłów."""
        if self._running:
            return
        self._running = True
        t = threading.Thread(target=self._sync_loop, daemon=True, name="NostrGossipSync")
        t.start()

    def stop_background_sync(self):
        self._running = False

    def _sync_loop(self):
        """Pętla pobierająca najnowsze pieczęci Veritas z relayów Nostr."""
        try:
            import websocket
        except ImportError:
            return

        while self._running:
            for r_url in self.relays:
                if not self._running:
                    break
                ws = None
                try:
                    ws = websocket.create_connection(
                        r_url, timeout=5, **self._ws_proxy_kwargs(r_url)
                    )
                    sub_req = json.dumps(["REQ", "veritas_sub", {"kinds": [KIND_VERITAS_SEAL, KIND_OTS_ATTESTATION], "limit": 20}])
                    ws.send(sub_req)
                    
                    start_t = time.time()
                    while time.time() - start_t < 3:
                        try:
                            msg = ws.recv()
                            data = json.loads(msg)
                            if isinstance(data, list) and len(data) >= 3 and data[0] == "EVENT":
                                ev = data[2]
                                valid, _ = verify_nostr_seal_event(ev)
                                if valid:
                                    with self._lock:
                                        if not any(e.get("id") == ev.get("id") for e in self.received_seals):
                                            self.received_seals.append(ev)
                                            for cb in self._listeners:
                                                try: cb(ev)
                                                except Exception: pass
                            elif isinstance(data, list) and data[0] == "EOSE":
                                break
                        except Exception:
                            break
                except Exception as e:
                    logging.debug(f"[Nostr Gossip] Błąd odczytu z {r_url}: {e}")
                finally:
                    if ws is not None:
                        try:
                            ws.close()
                        except Exception:
                            pass
                    
            for _ in range(30):
                if not self._running: break
                time.sleep(1)

