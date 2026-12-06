# -*- coding: utf-8 -*-
"""
Veritas Protocol — Tor SOCKS5 Proxy Subsystem (v1.0)
====================================================
Zarządza prywatnością sieciową i trasowaniem ruchu przez demona Tor (SOCKS5):
  - Obsługa ukrytych usług (.onion) dla własnego node'a, serwerów Electrum i relayów Nostr
  - Eliminacja wycieków DNS poprzez wymuszenie zdalnego rozwiązywania nazw (socks5h://)
  - Fabryka sesji requests oraz tunelowanych gniazd TCP/TLS (PySocks).
"""

import socket
import logging
from typing import Dict, Tuple, Optional, Any

try:
    import socks
    HAS_SOCKS = True
except ImportError:
    HAS_SOCKS = False
    socks = None

try:
    import requests
    HAS_REQUESTS = True
except ImportError:
    HAS_REQUESTS = False
    requests = None


class VeritasTorProxyManager:
    """Menedżer proxy Tor SOCKS5 dla suwerennych połączeń sieciowych."""

    DEFAULT_TOR_HOST = "127.0.0.1"
    DEFAULT_TOR_PORT = 9050  # 9050 dla demona systemowego Tor, 9150 dla Tor Browser

    @classmethod
    def is_pysocks_available(cls) -> bool:
        """Zwraca True jeśli biblioteka PySocks jest zainstalowana."""
        return HAS_SOCKS

    @classmethod
    def get_proxy_url(cls, host: str = DEFAULT_TOR_HOST, port: int = DEFAULT_TOR_PORT, remote_dns: bool = True) -> str:
        """
        Zwraca URL proxy w formacie 'socks5h://host:port' (remote DNS)
        lub 'socks5://host:port' (local DNS).
        """
        scheme = "socks5h" if remote_dns else "socks5"
        return f"{scheme}://{host}:{port}"

    @classmethod
    def get_proxies_dict(cls, host: str = DEFAULT_TOR_HOST, port: int = DEFAULT_TOR_PORT) -> Dict[str, str]:
        """Zwraca słownik proxy dla biblioteki requests z ochroną przed wyciekiem DNS."""
        proxy_url = cls.get_proxy_url(host, port, remote_dns=True)
        return {
            "http": proxy_url,
            "https": proxy_url
        }

    @classmethod
    def check_tor_connection(cls, host: str = DEFAULT_TOR_HOST, port: int = DEFAULT_TOR_PORT, timeout: float = 2.5) -> Tuple[bool, str]:
        """
        Weryfikuje aktywność demona Tor na wskazanym porcie SOCKS5.
        Wykonuje rzeczywisty handshake RFC 1928 (SOCKS v5).
        """
        try:
            s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            s.settimeout(timeout)
            s.connect((host, int(port)))

            # Handshake SOCKS5: Wersja 5, 1 metoda uwierzytelniania, brak autoryzacji (0x00)
            s.sendall(b"\x05\x01\x00")
            resp = s.recv(2)
            s.close()

            if resp == b"\x05\x00":
                return True, f"Demon Tor aktywny i gotowy na porcie {host}:{port} (SOCKS5 Handshake OK)."
            elif len(resp) >= 1 and resp[0] == 5:
                return True, f"Demon Tor wykryty na porcie {host}:{port} (Wymaga innej metody uwierzytelniania)."
            else:
                return False, f"Port {host}:{port} otwarty, ale nie odpowiada w protokole SOCKS5."
        except ConnectionRefusedError:
            return False, f"Brak połączenia z portem {host}:{port}. Upewnij się, że demon Tor lub Tor Browser jest uruchomiony."
        except Exception as e:
            return False, f"Błąd weryfikacji Tora: {e}"

    @classmethod
    def create_proxied_session(cls, host: str = DEFAULT_TOR_HOST, port: int = DEFAULT_TOR_PORT) -> Any:
        """Tworzy instancję requests.Session ze skierowanym ruchem przez Tor SOCKS5."""
        if not HAS_REQUESTS:
            raise ImportError("Biblioteka 'requests' jest wymagana do tworzenia sesji.")
        session = requests.Session()
        session.proxies = cls.get_proxies_dict(host, port)
        return session

    @classmethod
    def create_tor_socket(cls, dest_host: str, dest_port: int,
                          proxy_host: str = DEFAULT_TOR_HOST, proxy_port: int = DEFAULT_TOR_PORT,
                          timeout: float = 15.0) -> socket.socket:
        """
        Tworzy tunelowane przez Tor gniazdo TCP (dla połączeń Stratum Electrum lub Nostr WebSocket).
        """
        if not HAS_SOCKS:
            raise ImportError("Biblioteka 'PySocks' jest wymagana do tworzenia gniazd proxy. Zainstaluj: pip install pysocks")

        s = socks.socksocket()
        s.set_proxy(socks.SOCKS5, proxy_host, int(proxy_port), rdns=True)
        s.settimeout(timeout)
        s.connect((dest_host, int(dest_port)))
        return s
