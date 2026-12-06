# -*- coding: utf-8 -*-
"""
Veritas Timechain Widget — OpenTimestamps & OP_RETURN (PSBT) Anchor Engine
"""
import os
import hmac
import base64
import struct
import hashlib
import logging
import secrets
from node_engine import resolve_node_tls_verify
import datetime
from typing import Any, Dict, Tuple, Optional
from urllib.parse import urlparse

from timechain_config import _OPTIONAL_DEPENDENCIES
from _veritas_lite_bridge import ensure_veritas_lite

ensure_veritas_lite()

from veritas_lite.timestamp_engine import (  # noqa: E402, F401
    build_rfc3161_timestamp_req,
    compute_file_sha256,
    extract_rfc3161_sha256,
    merkle_sha256,
    verify_ots_file as _lite_verify_ots_file,
    verify_rfc3161_digest,
)

REQUESTS_TIMEOUT = 8
_DEFAULT_TOR_PROXY = "socks5h://127.0.0.1:9050"
_LOCAL_HOSTS = {'127.0.0.1', 'localhost', '::1', '[::1]'}
_OTS_HEADER_MAGIC = b"\x00OpenTimestamps\x00\x00Proof\x00\xbf\x89\xe2\xe8\x84\xe8\x92\x94"
_OTS_MAJOR_VERSION = b"\x01"
_OTS_OP_SHA256_TAG = b"\x08"


def _resolve_rpc_tls_verify(
    node_url: str,
    allow_insecure_ssl: bool = False,
    config: Optional[Any] = None,
) -> bool:
    """Wyznacza politykę weryfikacji TLS (verify=...) dla wywołań JSON-RPC węzła."""
    allow = bool(allow_insecure_ssl)
    if not allow and config is not None:
        getter = config.get if hasattr(config, "get") else (lambda k, d=None: d)
        allow = bool(getter("node_rpc_allow_insecure_ssl", False))
    return resolve_node_tls_verify(node_url, allow_insecure_ssl=allow)


def _resolve_network_config(config: Optional[Any] = None) -> Optional[Any]:
    if config is not None:
        return config
    try:
        from timechain_config import ConfigManager
        return ConfigManager.last_instance()
    except Exception:
        return None


def _tor_proxy_url(config: Optional[Any]) -> Optional[str]:
    if config is None:
        return None
    if hasattr(config, "get_tor_proxy_url"):
        return config.get_tor_proxy_url()
    get = config.get if hasattr(config, "get") else (lambda k, d=None: d)
    if not get("tor_enabled", False):
        return None
    return f"socks5h://{get('tor_proxy_host', '127.0.0.1')}:{get('tor_proxy_port', 9050)}"


def get_http_session(url: str = "", config: Optional[Any] = None):
    """requests.Session zgodna z polityką Tor.

    - Tor włączony: cały ruch zewnętrzny idzie przez SOCKS5h (DNS też przez Tor).
    - .onion: zawsze przez Tor (domyślny proxy, jeśli nie skonfigurowano).
    - localhost: bezpośrednio (Tor i tak odrzuca adresy lokalne; brak wycieku IP).
    Brak PySocks przy aktywnym Torze kończy się wyjątkiem requests (fail-closed, bez obejścia).
    """
    import requests
    session = requests.Session()
    host = (urlparse(url).hostname or "").lower().strip("[]") if url else ""
    if host in _LOCAL_HOSTS:
        return session
    proxy = _tor_proxy_url(_resolve_network_config(config))
    if not proxy and host.endswith(".onion"):
        proxy = _DEFAULT_TOR_PROXY
    if proxy:
        session.proxies = {"http": proxy, "https": proxy}
    return session


# ── RPC Transport Security Validator ─────────────────────────────────────────────

def validate_rpc_transport_security(node_url: str) -> bool:
    """Weryfikuje bezpieczeństwo transportu przed wysłaniem autoryzowanego żądania RPC.
    
    Blokuje wysyłanie danych uwierzytelniających (Basic Auth) po niezaszyfrowanym kanale
    do zdalnych hostów. Dozwolone wyjątki:
    - Localhost (127.0.0.1, localhost, ::1)
    - Adresy .onion (Tor hidden services)
    - Połączenia HTTPS
    
    Returns: True jeśli transport jest bezpieczny, False jeśli zablokowany.
    """
    if not node_url:
        return False
    
    try:
        parsed = urlparse(node_url)
        hostname = (parsed.hostname or '').lower().strip('[]')
        scheme = (parsed.scheme or '').lower()
        
        # Localhost — bezpieczny (komunikacja lokalna)
        if hostname in _LOCAL_HOSTS:
            return True
        
        # Tor .onion — bezpieczny (szyfrowany overlay)
        if hostname.endswith('.onion'):
            return True
        
        # HTTPS — bezpieczny (TLS)
        if scheme == 'https':
            return True
        
        # Wszystko inne po HTTP — ZABLOKOWANE
        logging.critical(
            f"BEZPIECZEŃSTWO: Zablokowano wysyłanie autoryzacji RPC (Basic Auth) "
            f"do zdalnego hosta '{hostname}' po niezaszyfrowanym kanale ({scheme}://). "
            f"Hasła Base64 są widoczne w ruchu sieciowym! "
            f"Użyj https://, localhost lub adresu .onion."
        )
        return False
    except Exception as e:
        logging.critical(f"Błąd parsowania node_url '{node_url}': {e}. Blokowanie połączenia.")
        return False


def validate_electrum_transport_security(host: str, port: int = 50001, use_ssl: bool = False) -> bool:
    """Weryfikuje bezpieczeństwo transportu dla serwera Electrum (localhost / .onion / TLS)."""
    if not host:
        return False
    h = str(host).strip().lower().strip('[]')
    if h in _LOCAL_HOSTS or h.endswith('.onion'):
        return True
    return bool(use_ssl)


def public_chain_apis_allowed(
    use_custom_node: bool,
    sovereignty_active: bool,
    allow_public_telemetry: bool = False,
) -> bool:
    """Czy wolno bić w publiczne mempoole L1-A / L1-B.

    Przed cutoverem suwerenności: tak (telemetria).
    Po cutoverze (`sovereignty_active`): nie — tip tylko z własnego węzła / Electrum,
    chyba że użytkownik jawnie włączy `allow_public_telemetry`.
    `use_custom_node` zostaje w sygnaturze (wywołania już próbowały własny węzeł).
    """
    _ = use_custom_node
    if allow_public_telemetry:
        return True
    if sovereignty_active:
        return False
    return True


def resolve_bitcoin_rpc_credentials(config) -> tuple:
    """custom_node_* ma pierwszeństwo; puste pola spadają na bitcoin_core_rpc_* (OP_RETURN)."""
    if config is None:
        return "", "", ""

    def _get(key, default=""):
        if hasattr(config, "get"):
            val = config.get(key, default)
        elif isinstance(config, dict):
            val = config.get(key, default)
        else:
            val = default
        return val if val is not None else default

    url = str(_get("custom_node_url") or _get("bitcoin_core_rpc_url") or "").strip()
    user = str(_get("custom_node_user") or _get("bitcoin_core_rpc_user") or "")
    password = str(_get("custom_node_pass") or _get("bitcoin_core_rpc_pass") or "")
    return url, user, password


def bitcoin_rpc_call(node_url: str, node_user: Optional[str], node_pass: Optional[str],
                     method: str, params=None, timeout: Optional[int] = None,
                     allow_insecure_ssl: bool = False, config: Optional[Any] = None):
    """JSON-RPC compatible node (any bitcoind-API implementation). Wymaga validate_rpc_transport_security (localhost / .onion / https)."""
    if not validate_rpc_transport_security(node_url):
        raise PermissionError("Zablokowano RPC: niezabezpieczony transport.")
    auth = (node_user, node_pass) if node_user else None
    payload = {
        "jsonrpc": "1.0",
        "id": "veritas",
        "method": method,
        "params": params or [],
    }
    verify = _resolve_rpc_tls_verify(node_url, allow_insecure_ssl, config)
    r = get_http_session(node_url, config).post(
        node_url, json=payload, auth=auth, timeout=timeout or REQUESTS_TIMEOUT, verify=verify
    )
    r.raise_for_status()
    body = r.json()
    if body.get("error"):
        raise RuntimeError(f"RPC węzła {method} zwrócił błąd.")
    return body.get("result")


def fetch_chain_tip_via_rpc(node_url: str, node_user: Optional[str], node_pass: Optional[str]) -> Dict[str, Any]:
    """Tip łańcucha przez getblockcount + getbestblockhash (+ estimatesmartfee). Bez publicznych API."""
    height = bitcoin_rpc_call(node_url, node_user, node_pass, "getblockcount")
    best = bitcoin_rpc_call(node_url, node_user, node_pass, "getbestblockhash")
    fees = {"fee_fastest": 0, "fee_halfhour": 0, "fee_hour": 0}
    for key, conf_target in (("fee_fastest", 2), ("fee_halfhour", 6), ("fee_hour", 12)):
        try:
            est = bitcoin_rpc_call(node_url, node_user, node_pass, "estimatesmartfee", [conf_target])
            if isinstance(est, dict) and est.get("feerate"):
                fees[key] = max(1, int(round(float(est["feerate"]) * 1e5)))
        except Exception as e:
            logging.warning("estimatesmartfee(%s) nie powiodło się: %s", conf_target, e)
    return {
        "height": int(height),
        "hash": str(best),
        **fees,
    }


# compute_file_sha256 is delegated directly to veritas_lite.timestamp_engine.compute_file_sha256.

_OTS_HEADERS = {
    'Accept': 'application/vnd.opentimestamps.v1',
    'Content-Type': 'application/vnd.opentimestamps.v1',
}
_OTS_MAX_RESPONSE = 10000


def _ots_calendar_submit(calendar_url: str, digest: bytes, config: Optional[Any] = None):
    """Odpowiednik RemoteCalendar.submit() przez sesję Tor-aware (RemoteCalendar używa
    urllib i ignoruje proxy — przy włączonym Torze ujawniłby IP kalendarzowi)."""
    from opentimestamps.core.serialize import BytesDeserializationContext
    from opentimestamps.core.timestamp import Timestamp
    url = calendar_url.rstrip('/') + '/digest'
    resp = get_http_session(url, config).post(url, data=digest, headers=_OTS_HEADERS, timeout=REQUESTS_TIMEOUT)
    if resp.status_code != 200:
        raise RuntimeError(f"Kalendarz OTS zwrócił status {resp.status_code}")
    body = resp.content
    if len(body) > _OTS_MAX_RESPONSE:
        raise RuntimeError("Odpowiedź kalendarza OTS przekracza limit rozmiaru")
    return Timestamp.deserialize(BytesDeserializationContext(body), digest)


def submit_to_ots(file_path: str, calendar_url: str, config: Optional[Any] = None) -> Optional[str]:
    """
    Przesyła plik do kalendarza OpenTimestamps.
    Zapisuje dowód jako {file_path}.ots.
    Zwraca ścieżkę do pliku OTS w przypadku sukcesu lub None przy błędzie.
    """
    try:
        file_hash = compute_file_sha256(file_path)
        digest_bytes = bytes.fromhex(file_hash)
        ots_path = file_path + '.ots'

        if _OPTIONAL_DEPENDENCIES.get('opentimestamps'):
            # Wykorzystanie pełnej biblioteki opentimestamps
            import opentimestamps
            from opentimestamps.core.timestamp import DetachedTimestampFile
            from opentimestamps.core.op import OpSHA256
            
            with open(file_path, 'rb') as f:
                detached = DetachedTimestampFile.from_fd(OpSHA256(), f)
            
            # FIX (audyt 2026-06, potwierdzone w źródle pakietu opentimestamps):
            # submit zwraca Timestamp "committing to that digest" — to właśnie ten
            # obiekt niesie dowód złożenia w kalendarzu i musi zostać scalony
            # (Timestamp.merge), inaczej .ots zawiera tylko surowy skrót pliku.
            calendar_timestamp = _ots_calendar_submit(calendar_url, detached.timestamp.msg, config)
            if calendar_timestamp is None:
                logging.warning(
                    f"Kalendarz {calendar_url} nie zwrócił Timestamp — przerywam (fail-closed, bez zapisu pustego pliku .ots)."
                )
                return None
            detached.timestamp.merge(calendar_timestamp)

            with open(ots_path, 'wb') as ots_f:
                ctx = opentimestamps.core.serialize.StreamSerializationContext(ots_f)
                detached.serialize(ctx)
            logging.info(f"Zapisano OTS proof: {ots_path}")
            return ots_path

        elif _OPTIONAL_DEPENDENCIES.get('requests'):
            # Fallback: bezpośredni POST do kalendarza OTS przez HTTP
            # FIX (audyt 2026-06, zweryfikowane w źródle RemoteCalendar.__init__):
            # oficjalny klient opentimestamps wysyła surowe bajty digestu z nagłówkiem
            # Accept: application/vnd.opentimestamps.v1 — NIE Content-Type:
            # application/x-www-form-urlencoded (to ostatnie sugeruje formularz,
            # podczas gdy ciało to surowe bajty skrótu; część serwerów kalendarza
            # mogła to ignorować, ale nie ma powodu zostawiać niezgodnego nagłówka).
            submit_url = calendar_url.rstrip('/') + '/digest'
            resp = get_http_session(submit_url, config).post(
                submit_url,
                data=digest_bytes,
                headers=_OTS_HEADERS,
                timeout=REQUESTS_TIMEOUT
            )
            if resp.status_code == 200:
                body = resp.content or b""
                if not body or len(body) > _OTS_MAX_RESPONSE:
                    logging.warning("Odpowiedź kalendarza OTS (HTTP Fallback) pusta lub przekracza limit rozmiaru.")
                    return None
                if body.startswith(_OTS_HEADER_MAGIC):
                    ots_payload = body
                else:
                    ots_payload = (
                        _OTS_HEADER_MAGIC
                        + _OTS_MAJOR_VERSION
                        + _OTS_OP_SHA256_TAG
                        + digest_bytes
                        + body
                    )
                with open(ots_path, 'wb') as ots_f:
                    ots_f.write(ots_payload)
                logging.info(f"Zapisano OTS proof (HTTP Fallback): {ots_path}")
                return ots_path
            else:
                logging.warning(f"Kalendarz OTS zwrócił status: {resp.status_code}")
        else:
            logging.warning("Brak bibliotek do przesłania OTS (opentimestamps lub requests).")
    except Exception as e:
        logging.error(f"Błąd przesyłania do OTS: {e}")
    return None

def verify_ots_file(ots_path: str, file_path: str,
                    node_url: Optional[str] = None,
                    node_user: Optional[str] = None,
                    node_pass: Optional[str] = None,
                    config: Optional[Any] = None) -> Tuple[bool, str]:
    """
    Weryfikuje plik OTS względem pliku źródłowego.

    UWAGA (audyt 2026-06): poprzednia wersja tej funkcji sprawdzała WYŁĄCZNIE, czy
    `detached.file_hash_op` zapisany w .ots zgadza się ze skrótem aktualnego pliku
    ("Dowód OTS zgadza się ze skrótem pliku") — to potwierdza tylko, że dowód
    DOTYCZY tego pliku, NIE że dowód jest kryptograficznie zweryfikowany względem
    Bitcoina. Plik .ots, który zawiera tylko "pending" atestację kalendarza (kalendarz
    obiecał włączyć skrót do przyszłego bloku, ale jeszcze tego nie zrobił) przechodził
    poprzedni test tak samo "pozytywnie" jak plik z prawdziwą, potwierdzoną atestacją
    blokową — co jest myślące, biorąc pod uwagę że cały sens Veritas to nieufanie
    twierdzeniom bez dowodu.

    Ta wersja (fail-closed) rozróżnia poziomy weryfikacji:
      1. Skrót pliku lub funkcja skrótu nie zgadza się -> (False, ...)
      2. 0 atestacji lub wyłącznie 'pending' (kalendarz) -> (False, komunikat diagnostyczny)
      3. >=1 BitcoinBlockHeaderAttestation:
         3a. node_url nie podano            -> (True, komunikat: "zaatestowane na
                                                wysokości H, ale BEZ weryfikacji
                                                merkle root względem realnego nagłówka")
         3b. node_url podano                -> pełna weryfikacja kryptograficzna
             przez Core RPC (getblockhash + getblockheader, attestation.verify_against_blockheader)

    Returns: (sukces, komunikat)
    """
    try:
        if not os.path.exists(ots_path) or not os.path.exists(file_path):
            return False, "Brak pliku lub dowodu OTS."

        if not _OPTIONAL_DEPENDENCIES.get('opentimestamps'):
            return False, "Do weryfikacji wymagana jest biblioteka opentimestamps."

        import opentimestamps
        from opentimestamps.core.timestamp import DetachedTimestampFile
        from opentimestamps.core.op import OpSHA256
        from opentimestamps.core.notary import BitcoinBlockHeaderAttestation, PendingAttestation

        with open(ots_path, 'rb') as ots_f:
            ctx = opentimestamps.core.serialize.StreamDeserializationContext(ots_f)
            detached = DetachedTimestampFile.deserialize(ctx)
        with open(file_path, 'rb') as f:
            expected = DetachedTimestampFile.from_fd(OpSHA256(), f)

        if detached.file_hash_op != expected.file_hash_op or not hmac.compare_digest(
            detached.file_digest, expected.file_digest
        ):
            return False, "Niezgodność skrótu w dowodzie OTS."

        btc_attestations = []
        pending_count = 0
        for msg, att in detached.timestamp.all_attestations():
            if isinstance(att, BitcoinBlockHeaderAttestation):
                btc_attestations.append((msg, att))
            elif isinstance(att, PendingAttestation):
                pending_count += 1

        if not btc_attestations:
            if pending_count:
                return False, (
                    f"NIEZWERYFIKOWANO (fail-closed, pending): skrót pliku zgadza się z dowodem OTS, "
                    f"ale dowód jest NA RAZIE TYLKO 'pending' ({pending_count} kalendarz(y) "
                    "obiecał włączenie do bloku — jeszcze nie potwierdzone w Bitcoinie). "
                    "Zaktualizuj dowód później ('ots upgrade')."
                )
            return False, (
                "ODRZUCONO (fail-closed): dowód OTS nie zawiera żadnej atestacji "
                "(0 atestacji — ani pending, ani blokowej Bitcoin)."
            )

        # Mamy >=1 BitcoinBlockHeaderAttestation. Bez node_url nie możemy potwierdzić
        # merkle roota względem realnego nagłówka — mówimy to jasno.
        heights = sorted({att.height for _, att in btc_attestations})
        if not node_url:
            return True, (f"Skrót pliku zgadza się z dowodem OTS; dowód deklaruje "
                          f"atestację blokową na wysokości {heights}. UWAGA: bez "
                          "node_url nie zweryfikowano merkle roota względem realnego "
                          "nagłówka bloku z sieci — to deklaracja z pliku, nie "
                          "potwierdzona kryptograficznie kontrola.")

        # Głęboka weryfikacja kryptograficzna delegowana do veritas_lite.timestamp_engine
        # z per-height callbackiem Core RPC przez bezpieczną sesję Tor/TLS.
        if not validate_rpc_transport_security(node_url):
            return False, "Zablokowano weryfikację OTS przez RPC: niezabezpieczony transport (Basic Auth po HTTP do zdalnego hosta)."
        session = get_http_session(node_url, config)
        verify_tls = _resolve_rpc_tls_verify(node_url, config=config)
        auth = (node_user, node_pass) if node_user else None

        def _fetch_header(height: int) -> Tuple[bytes, int]:
            rh = session.post(node_url, json={
                'jsonrpc': '1.0', 'id': 'otsverify', 'method': 'getblockhash',
                'params': [height]
            }, auth=auth, timeout=REQUESTS_TIMEOUT, verify=verify_tls)
            rh.raise_for_status()
            block_hash = rh.json().get('result')
            if not block_hash:
                raise ValueError(f"Brak block_hash dla wysokości {height}")
            rhdr = session.post(node_url, json={
                'jsonrpc': '1.0', 'id': 'otsverify', 'method': 'getblockheader',
                'params': [block_hash]
            }, auth=auth, timeout=REQUESTS_TIMEOUT, verify=verify_tls)
            rhdr.raise_for_status()
            hdr = rhdr.json().get('result', {})
            merkleroot_hex = hdr.get('merkleroot')
            block_time = hdr.get('time')
            if not merkleroot_hex or block_time is None:
                raise ValueError(f"Niekompletny nagłówek bloku {height}")
            return (bytes.fromhex(merkleroot_hex)[::-1], int(block_time))

        ok_lite, msg_lite = _lite_verify_ots_file(ots_path, file_path, block_header_fn=_fetch_header)
        if ok_lite:
            return True, (f"ZWERYFIKOWANO kryptograficznie względem realnych nagłówków "
                          f"bloków: wysokości {heights}. ({msg_lite})")
        return False, (f"Dowód deklaruje atestację na wysokości {heights}, ale weryfikacja "
                       f"względem realnego nagłówka z węzła NIE powiodła się ({msg_lite}).")

    except Exception as e:
        return False, f"Błąd weryfikacji OTS: {e}"

def generate_opreturn_psbt(payload: str, fee_rate: int = 15, max_bytes: int = 80, node_url: Optional[str] = None, node_user: Optional[str] = None, node_pass: Optional[str] = None, config: Optional[Any] = None) -> Dict[str, Any]:
    """
    Generuje szablon transakcji PSBT z wyjściem OP_RETURN.
    Jeśli podano dane połączenia z węzłem Core, próbuje sfinansować transakcję automatycznie przez RPC Core.
    W przeciwnym wypadku tworzy lokalny offline PSBT (używając skonfigurowanego offline UTXO lub atrapy).
    """
    result = {"psbt_b64": "", "payload": payload, "fee_sat": 0, "txid_expected": "", "funded": False}
    try:
        payload_bytes = payload.encode('utf-8')
        from veritas_engine import build_op_return_script
        if max_bytes > 80:
            max_bytes = 80
        if len(payload_bytes) > max_bytes:
            raise ValueError(f"Payload ({len(payload_bytes)}B) przekracza limit {max_bytes}B.")
        op_return_script_canon = build_op_return_script(payload_bytes)

        # 1. Próba sfinansowania przez RPC portfela węzła (JSON-RPC)
        if node_url:
            if not validate_rpc_transport_security(node_url):
                logging.error("Zablokowano auto-finansowanie PSBT: niezabezpieczony transport RPC.")
            else:
                try:
                    auth = (node_user, node_pass) if node_user else None
                    payload_hex = payload_bytes.hex()
                    # FIX (audyt 2026-06): Bitcoin Core RPC walletcreatefundedpsbt ma DWIE
                    # różne opcje fee: starą (zdeprecjonowaną) 'feeRate' w BTC/kvB, oraz
                    # nową 'fee_rate' (snake_case, od v0.21+) wyrażoną WPROST w sat/vB.
                    # Poprzedni kod konwertował fee_rate (sat/vB) -> BTC/kvB, a wynik
                    # podawał pod kluczem 'fee_rate' — Core interpretował tę przekonwertowaną
                    # wartość jako sat/vB, czyli stawka była ~100 000x za niska (np. 15 sat/vB
                    # -> 0.00015 sat/vB), poniżej minimalnej stawki relay. RPC kończyło się
                    # błędem "Fee rate (...) is lower than..." i kod cicho spadał do
                    # trybu offline/unfunded — auto-finansowanie przez Core w praktyce
                    # nigdy realnie nie działało z domyślną konfiguracją.
                    fee_rate_sat_vb = float(fee_rate)

                    rpc_payload = {
                        'jsonrpc': '1.0',
                        'id': 'opreturn_fund',
                        'method': 'walletcreatefundedpsbt',
                        'params': [
                            [],                       # inputs (puste = portfel automatycznie dobiera UTXO)
                            [{"data": payload_hex}],  # outputs (wyjście OP_RETURN z payloadem)
                            0,                        # locktime
                            {"fee_rate": fee_rate_sat_vb}, # options - fee_rate WPROST w sat/vB
                            True                      # bip32derivs
                        ]
                    }
                    verify_tls = _resolve_rpc_tls_verify(node_url, config=config)
                    r = get_http_session(node_url, config).post(
                        node_url, json=rpc_payload, auth=auth, timeout=REQUESTS_TIMEOUT, verify=verify_tls
                    )
                    if r.status_code == 200:
                        res = r.json().get('result', {})
                        psbt_b64 = res.get('psbt')
                        fee_btc = res.get('fee', 0.0)
                        fee_sat = int(fee_btc * 100_000_000)
                        if psbt_b64:
                            return {"psbt_b64": psbt_b64, "payload": payload, "fee_sat": fee_sat, "txid_expected": "", "funded": True}
                    else:
                        logging.warning(f"Core RPC walletcreatefundedpsbt zwrócił kod {r.status_code}. Fallback na offline PSBT.")
                except Exception as e:
                    logging.error(f"Błąd automatycznego finansowania PSBT przez Core: {e}. Fallback na offline PSBT.")

        # 2. Offline / Unfunded PSBT Generator (Zero-Trust, BIP-174 / BIP-370)
        def _compact_size(n: int) -> bytes:
            if n < 253:
                return bytes([n])
            if n <= 0xFFFF:
                return b"\xfd" + struct.pack("<H", n)
            if n <= 0xFFFFFFFF:
                return b"\xfe" + struct.pack("<I", n)
            return b"\xff" + struct.pack("<Q", n)

        def _psbt_kv(key: bytes, val: bytes) -> bytes:
            return _compact_size(len(key)) + key + _compact_size(len(val)) + val

        prev_txid_str = ""
        prev_vout_raw: Any = 0
        if config is not None:
            if hasattr(config, "get"):
                prev_txid_str = config.get("offline_utxo_txid", "")
                prev_vout_raw = config.get("offline_utxo_vout", 0)
            elif isinstance(config, dict):
                prev_txid_str = config.get("offline_utxo_txid", "")
                prev_vout_raw = config.get("offline_utxo_vout", 0)

        prev_txid_clean = str(prev_txid_str or "").strip().lower()
        if prev_txid_clean:
            # Case A: Explicit offline UTXO provided -> validate strictly fail-closed and build BIP-174 PSBT v0.
            if len(prev_txid_clean) != 64:
                raise ValueError(
                    f"Invalid offline_utxo_txid length: expected 64 hex chars, got {len(prev_txid_clean)}."
                )
            try:
                prev_txid_be = bytes.fromhex(prev_txid_clean)
            except ValueError as ex:
                raise ValueError(f"Invalid offline_utxo_txid hex: {ex}") from ex
            if prev_txid_be == b"\x00" * 32:
                raise ValueError(
                    "Invalid offline_utxo_txid: zero coinbase txid is forbidden in PSBT inputs."
                )
            if isinstance(prev_vout_raw, bool):
                raise ValueError("Invalid offline_utxo_vout: boolean is not allowed.")
            try:
                prev_vout_int = int(prev_vout_raw if prev_vout_raw is not None else 0)
            except (TypeError, ValueError) as ex:
                raise ValueError(f"Invalid offline_utxo_vout: {ex}") from ex
            if prev_vout_int < 0 or prev_vout_int >= 0xFFFFFFFF:
                raise ValueError(
                    "Invalid offline_utxo_vout: 0xffffffff (coinbase) or negative vout is forbidden."
                )

            version = b"\x02\x00\x00\x00"
            prev_txid = prev_txid_be[::-1]
            prev_vout = struct.pack("<I", prev_vout_int)
            tx_input = prev_txid + prev_vout + b"\x00" + b"\xfd\xff\xff\xff"
            tx_output = (b"\x00" * 8) + _compact_size(len(op_return_script_canon)) + op_return_script_canon
            locktime = b"\x00\x00\x00\x00"
            raw_bytes = version + b"\x01" + tx_input + b"\x01" + tx_output + locktime

            estimated_vsize = len(raw_bytes)
            fee_sat = fee_rate * estimated_vsize
            txid = hashlib.sha256(hashlib.sha256(raw_bytes).digest()).digest()[::-1].hex()
            psbt_bytes = b"psbt\xff" + _psbt_kv(b"\x00", raw_bytes) + b"\x00\x00\x00"
            psbt_b64 = base64.b64encode(psbt_bytes).decode("ascii")

            result.update({
                "psbt_b64": psbt_b64,
                "fee_sat": fee_sat,
                "txid_expected": txid,
                "funded": False,
                "psbt_version": 0,
                "inputs_count": 1,
                "unfunded_template": False,
            })
        else:
            # Case B: No offline UTXO configured -> build BIP-370 PSBT v2 output-only template
            # (0 inputs, 1 OP_RETURN output; zero synthetic coinbase outpoints).
            psbt_bytes = (
                b"psbt\xff"
                + _psbt_kv(b"\x02", struct.pack("<I", 2))       # PSBT_GLOBAL_TX_VERSION = 2
                + _psbt_kv(b"\x03", struct.pack("<I", 0))       # PSBT_GLOBAL_FALLBACK_LOCKTIME = 0
                + _psbt_kv(b"\x04", b"\x00")                    # PSBT_GLOBAL_INPUT_COUNT = 0
                + _psbt_kv(b"\x05", b"\x01")                    # PSBT_GLOBAL_OUTPUT_COUNT = 1
                + _psbt_kv(b"\xfb", struct.pack("<I", 2))       # PSBT_GLOBAL_PSBT_VERSION = 2
                + b"\x00"                                       # Global separator
                + _psbt_kv(b"\x03", b"\x00" * 8)                # PSBT_OUT_AMOUNT = 0 sat
                + _psbt_kv(b"\x04", op_return_script_canon)     # PSBT_OUT_SCRIPT = OP_RETURN
                + b"\x00"                                       # Output 0 separator
            )
            psbt_b64 = base64.b64encode(psbt_bytes).decode("ascii")
            estimated_vsize = 110 + len(op_return_script_canon)
            fee_sat = fee_rate * estimated_vsize
            result.update({
                "psbt_b64": psbt_b64,
                "fee_sat": fee_sat,
                "txid_expected": "",
                "funded": False,
                "psbt_version": 2,
                "inputs_count": 0,
                "unfunded_template": True,
            })
    except ValueError:
        raise
    except Exception as e:
        logging.error(f"Błąd generowania PSBT: {e}")
    return result

def broadcast_via_core(psbt_b64: str, node_url: str, node_user: str, node_pass: str,
                       config: Optional[Any] = None) -> bool:
    """Wysyła PSBT za pomocą RPC węzła (JSON-RPC)."""
    if not psbt_b64 or not node_url:
        return False
    if not validate_rpc_transport_security(node_url):
        logging.error("Zablokowano rozgłaszanie PSBT: niezabezpieczony transport RPC.")
        return False
    try:
        session = get_http_session(node_url, config)
        verify_tls = _resolve_rpc_tls_verify(node_url, config=config)
        auth = (node_user, node_pass) if node_user else None
        
        # 1. walletprocesspsbt
        payload1 = {'jsonrpc': '1.0', 'id': 'opreturn', 'method': 'walletprocesspsbt', 'params': [psbt_b64]}
        r1 = session.post(node_url, json=payload1, auth=auth, timeout=REQUESTS_TIMEOUT, verify=verify_tls)
        r1.raise_for_status()
        res1 = r1.json().get('result', {})
        psbt_signed = res1.get('psbt')
        if not psbt_signed:
            logging.error("Węzeł nie zwrócił podpisanego PSBT.")
            return False
            
        # 2. finalizepsbt
        payload2 = {'jsonrpc': '1.0', 'id': 'opreturn', 'method': 'finalizepsbt', 'params': [psbt_signed]}
        r2 = session.post(node_url, json=payload2, auth=auth, timeout=REQUESTS_TIMEOUT, verify=verify_tls)
        r2.raise_for_status()
        res2 = r2.json().get('result', {})
        raw_hex = res2.get('hex')
        if not raw_hex:
            logging.error("Węzeł nie był w stanie sfinalizować PSBT.")
            return False
            
        # 3. sendrawtransaction
        payload3 = {'jsonrpc': '1.0', 'id': 'opreturn', 'method': 'sendrawtransaction', 'params': [raw_hex]}
        r3 = session.post(node_url, json=payload3, auth=auth, timeout=REQUESTS_TIMEOUT, verify=verify_tls)
        r3.raise_for_status()
        txid = r3.json().get('result')
        
        if txid:
            logging.info(f"PSBT rozgłoszony pomyślnie. TXID: {txid}")
            try:
                from audit_trail import VeritasAuditTrail
                VeritasAuditTrail.append_onchain_record(
                    txid=txid,
                    seal_id="0x_broadcast_rpc",
                    broadcast_method="bitcoin_core_rpc",
                    event_type="OP_RETURN_BROADCAST"
                )
            except Exception as aud_err:
                logging.debug(f"[Audit Trail] Auto-record skipped: {aud_err}")
            return True
    except Exception as e:
        logging.error(f"Błąd rozgłaszania PSBT (via Core RPC): {e}")
    return False

# ASN.1 DER RFC 3161 request encoding is delegated to veritas_lite.timestamp_engine.build_rfc3161_timestamp_req.


def _validate_tsa_transport_security(server_url: str) -> bool:
    """Wymaga HTTPS dla serwerów TSA RFC 3161 (dozwolone wyjątki: localhost oraz .onion)."""
    if not server_url:
        return False
    try:
        parsed = urlparse(server_url)
        scheme = (parsed.scheme or "").lower()
        hostname = (parsed.hostname or "").lower().strip("[]")
        if not hostname:
            return False
        if scheme == "https":
            return True
        if scheme == "http" and (hostname in _LOCAL_HOSTS or hostname.endswith(".onion")):
            return True
        logging.critical(
            f"BEZPIECZEŃSTWO: Zablokowano zapytanie RFC 3161 do '{hostname}' po niezaszyfrowanym "
            f"kanale ({scheme}://). Wymagany jest HTTPS, localhost lub .onion."
        )
        return False
    except Exception as e:
        logging.critical(f"Błąd parsowania adresu TSA '{server_url}': {e}.")
        return False


def submit_to_rfc3161(file_path: str, server_url: str, config: Optional[Any] = None) -> Optional[str]:
    """
    Tworzy zapytanie i pobiera znacznik czasu RFC 3161 (Trusted/Qualified Timestamp).
    Generuje TSQ natywnie w Pythonie (ASN.1 DER) z losowym 64-bitowym nonce — nie wymaga OpenSSL w PATH.
    Wymaga HTTPS (poza localhost i .onion) oraz weryfikuje, że odpowiedź jest ASN.1 DER (0x30).
    Zapisuje odpowiedź serwera jako {file_path}.tsr.
    Zwraca ścieżkę do pliku TSR lub None przy błędzie.
    """

    tsr_path = file_path + '.tsr'
    
    try:
        if not _validate_tsa_transport_security(server_url):
            return None

        # 1. Oblicz hash SHA-256 pliku i zbuduj TimeStampReq przez veritas_lite (ASN.1 DER + 64-bit nonce)
        file_hash = compute_file_sha256(file_path)
        digest_bytes = bytes.fromhex(file_hash)
        nonce_val = secrets.randbits(64) or 1
        tsq_data = build_rfc3161_timestamp_req(digest_bytes, nonce=nonce_val)
        
        # 3. Wyślij TSQ do serwera TSA przez HTTP POST
        headers = {
            'Content-Type': 'application/timestamp-query',
            'Accept': 'application/timestamp-reply'
        }
        
        resp = get_http_session(server_url, config).post(server_url, data=tsq_data, headers=headers, timeout=REQUESTS_TIMEOUT)
        if resp.status_code == 200:
            body = resp.content or b""
            if len(body) < 2 or body[0] != 0x30:
                logging.warning(
                    f"Serwer TSA {server_url} zwrócił nieprawidłową odpowiedź "
                    "(nie zaczyna się od tagu ASN.1 DER SEQUENCE 0x30) — nie zapisano pliku .tsr."
                )
                return None
            with open(tsr_path, 'wb') as tsr_f:
                tsr_f.write(body)
            logging.info(f"Zapisano RFC3161 TSR: {tsr_path}")
            return tsr_path
        else:
            logging.warning(f"Serwer TSA {server_url} zwrócił kod statusu: {resp.status_code}")
    except Exception as e:
        logging.error(f"Błąd RFC 3161 stemplowania: {e}")
    return None

def verify_rfc3161_file(tsr_path: str, file_path: str, ca_cert_path: Optional[str] = None) -> Tuple[bool, str]:
    """
    Weryfikuje kryptograficznie plik TSR (RFC 3161) względem pliku źródłowego (STRICT FAIL-CLOSED).
    Zwraca True WYŁĄCZNIE wtedy, gdy OpenSSL potwierdzi podpis kryptograficzny TSA ("Verification: OK").
    Naiwny skan bajtów OID SHA-256 służy wyłącznie diagnostyce błędu i NIGDY nie zwraca True.
    Zwraca (sukces, komunikat).
    """
    import shutil
    
    if not os.path.exists(tsr_path) or not os.path.exists(file_path):
        return False, "Brak pliku lub tokenu TSR."

    if ca_cert_path and not os.path.exists(ca_cert_path):
        return False, f"Nie znaleziono wskazanego pliku certyfikatu CA: {ca_cert_path}."
    
    file_hash = compute_file_sha256(file_path).lower()
    
    # 1. Diagnostyczne parsowanie MessageImprint (wyłącznie na potrzeby komunikatu błędu — nigdy do akceptacji!)
    tsr_hash_hex = ""
    try:
        with open(tsr_path, 'rb') as f:
            tsr_raw = f.read()
        
        if len(tsr_raw) < 2 or tsr_raw[0] != 0x30:
            return False, "Nieprawidłowy format pliku TSR (brak struktury ASN.1 DER SEQUENCE)."

        # SHA-256 OID bajty: 60 86 48 01 65 03 04 02 01
        sha256_oid_bytes = bytes([0x60, 0x86, 0x48, 0x01, 0x65, 0x03, 0x04, 0x02, 0x01])
        oid_pos = tsr_raw.find(sha256_oid_bytes)
        if oid_pos >= 0:
            # Szukamy OCTET STRING (tag 0x04) po OID + NULL
            search_start = oid_pos + len(sha256_oid_bytes)
            for offset in range(search_start, min(search_start + 20, len(tsr_raw))):
                if tsr_raw[offset] == 0x04 and offset + 1 < len(tsr_raw):
                    octet_len = tsr_raw[offset + 1]
                    if octet_len == 32 and offset + 2 + 32 <= len(tsr_raw):
                        tsr_hash_hex = tsr_raw[offset + 2:offset + 2 + 32].hex().lower()
                        break
    except Exception as e:
        logging.debug(f"Diagnostyczne parsowanie TSR nie powiodło się: {e}")
    
    # 2. Pełna weryfikacja kryptograficzna przez OpenSSL (WYMAGANA — fail-closed)
    has_openssl = shutil.which("openssl") is not None
    openssl_verified = False
    openssl_err_msg = ""
    time_str = "Nieznana"
    
    if has_openssl:
        import subprocess
        try:
            cmd_verify = ["openssl", "ts", "-verify", "-in", tsr_path, "-data", file_path]
            if ca_cert_path:
                cmd_verify += ["-CAfile", ca_cert_path]
            
            proc_v = subprocess.run(cmd_verify, capture_output=True, text=True, timeout=15)
            
            # Odczyt czasu z tokena
            try:
                cmd_text = ["openssl", "ts", "-reply", "-in", tsr_path, "-text"]
                proc_text_result = subprocess.run(cmd_text, capture_output=True, text=True, check=True, timeout=15)
                text_output = proc_text_result.stdout
                for line in text_output.splitlines():
                    if "Time stamp:" in line or "Time:" in line or "UTCTime" in line:
                        time_str = line.replace("Time stamp:", "").replace("Time:", "").strip()
                        break
            except Exception:
                pass
            
            if proc_v.returncode == 0 and "Verification: OK" in proc_v.stdout:
                openssl_verified = True
            else:
                openssl_err_msg = (proc_v.stderr or proc_v.stdout or "").strip()
        except Exception as e:
            openssl_err_msg = str(e)
            logging.debug(f"Weryfikacja OpenSSL nie powiodła się: {e}")
    
    # 3. Decyzja końcowa (STRICT FAIL-CLOSED)
    if openssl_verified:
        return True, f"Token RFC 3161 kryptograficznie zweryfikowany pomyślnie (podpis TSA jest poprawny). Czas stempla: {time_str} UTC."

    if tsr_hash_hex and tsr_hash_hex != file_hash:
        return False, f"Niezgodność hashu pliku z Message Imprint w tokenie TSR. Plik: {file_hash}, TSR: {tsr_hash_hex}."

    if not has_openssl:
        return False, (
            "ODRZUCONO (fail-closed): brak narzędzia OpenSSL w PATH — kryptograficzna weryfikacja "
            "podpisu TSA (RFC 3161) nie została wykonana. Sam skrót w pliku TSR bez weryfikacji "
            "podpisu kryptograficznego TSA nie stanowi ważnego dowodu. Zainstaluj OpenSSL i dostarcz certyfikat CA."
        )

    warning_desc = (
        "brak zaufanego certyfikatu CA lub odrzucony podpis TSA"
        if not ca_cert_path
        else f"błąd weryfikacji łańcucha CA z pliku: {ca_cert_path}"
    )
    detail = f" Szczegóły OpenSSL: {openssl_err_msg}" if openssl_err_msg else ""
    return False, (
        f"ODRZUCONO (fail-closed): kryptograficzna weryfikacja podpisu TSA w OpenSSL nie powiodła się "
        f"({warning_desc}).{detail}"
    )
