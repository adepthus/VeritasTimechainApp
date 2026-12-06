# -*- coding: utf-8 -*-
"""
Veritas Protocol — NIP-05 Domain Identifier Verification Subsystem (v1.0)
========================================================================
Weryfikacja tożsamości Nostr za pomocą identyfikatorów internetowych DNS (NIP-05):
  - Parsowanie formatu name@domain.com (oraz domeny bazowej _@domain.com)
  - Bezpieczne pobieranie JSON /.well-known/nostr.json przez HTTPS (lub Tor SOCKS5)
  - Kryptograficzne powiązanie x-only pubkey z tożsamością suwerenną
"""

import json
import logging
from typing import Tuple, Dict, Any, Optional, List

try:
    import requests
    HAS_REQUESTS = True
except ImportError:
    HAS_REQUESTS = False
    requests = None


class NIP05Verifier:
    """Weryfikator identyfikatorów domenowych NIP-05 dla protokołu Nostr."""

    @staticmethod
    def parse_handle(handle: str) -> Tuple[str, str]:
        """
        Rozbija ciąg NIP-05 na (nazwa, domena).
        Przykłady:
          - 'satoshi@veritas.org' -> ('satoshi', 'veritas.org')
          - 'veritas.org' -> ('_', 'veritas.org')
        """
        clean = handle.strip().lower()
        if "@" in clean:
            parts = clean.split("@", 1)
            return parts[0].strip(), parts[1].strip()
        else:
            return "_", clean

    @classmethod
    def resolve_identifier(cls, handle: str,
                           tor_proxy: Optional[str] = None,
                           timeout: float = 6.0) -> Tuple[bool, str, str, List[str]]:
        """
        Rozwiązuje identyfikator NIP-05 na 32-bajtowy klucz publiczny Nostr w hex.
        Zwraca: (sukces, pubkey_hex, komunikat, lista_relayów)
        """
        if not HAS_REQUESTS:
            return False, "", "Brak zainstalowanej biblioteki 'requests'.", []

        name, domain = cls.parse_handle(handle)
        if not domain:
            return False, "", "Niepoprawna domena NIP-05.", []

        url = f"https://{domain}/.well-known/nostr.json?name={name}"
        session = requests.Session()
        if tor_proxy:
            session.proxies = {"http": tor_proxy, "https": tor_proxy}

        try:
            headers = {"Accept": "application/json", "User-Agent": "Veritas-Timechain-Suite/v1.0"}
            r = session.get(url, headers=headers, timeout=timeout)
            if r.status_code != 200:
                return False, "", f"Serwer HTTP zwrócił kod {r.status_code} dla {url}", []

            data = r.json()
            names_dict = data.get("names", {})
            resolved_hex = names_dict.get(name, "")

            if not resolved_hex:
                return False, "", f"Brak wpisu dla nazwy '{name}' w pliku nostr.json domeny {domain}.", []

            # Pobierz ewentualne relaye przypisane do klucza
            relays = data.get("relays", {}).get(resolved_hex, [])

            return True, resolved_hex.lower(), f"Pomyślnie rozwiązano identyfikator {handle}.", relays
        except requests.exceptions.RequestException as req_err:
            return False, "", f"Błąd sieciowy podczas pobierania NIP-05 z {domain}: {req_err}", []
        except Exception as err:
            return False, "", f"Błąd przetwarzania NIP-05: {err}", []

    @classmethod
    def verify_identifier(cls, handle: str, expected_pubkey_hex: str,
                          tor_proxy: Optional[str] = None,
                          timeout: float = 6.0) -> Tuple[bool, str, Dict[str, Any]]:
        """
        Weryfikuje, czy dany identyfikator NIP-05 wskazuje dokładnie na oczekiwany pubkey.
        Zwraca: (jest_poprawny, komunikat_statusu, metadane)
        """
        clean_expected = expected_pubkey_hex.strip().lower()
        if not clean_expected:
            return False, "Brak klucza publicznego do porównania.", {}

        success, resolved_hex, msg, relays = cls.resolve_identifier(handle, tor_proxy=tor_proxy, timeout=timeout)
        if not success:
            return False, msg, {}

        if resolved_hex == clean_expected:
            name, domain = cls.parse_handle(handle)
            return True, f"✅ Identyfikator NIP-05 '{handle}' poprawnie zweryfikowany dla domeny {domain}!", {
                "handle": handle,
                "name": name,
                "domain": domain,
                "pubkey": resolved_hex,
                "relays": relays
            }
        else:
            return False, (
                f"❌ Niezgodność klucza NIP-05!\n"
                f"Domena wskazuje na: {resolved_hex}\n"
                f"Oczekiwano:         {clean_expected}"
            ), {
                "handle": handle,
                "domain_pubkey": resolved_hex,
                "expected_pubkey": clean_expected
            }
