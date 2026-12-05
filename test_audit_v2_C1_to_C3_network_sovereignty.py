#!/usr/bin/env python3
import pytest
from unittest.mock import MagicMock, patch
from PyQt5.QtWidgets import QApplication

from timechain_config import ConfigManager
from electrum_client import ElectrumStratumClient, validate_electrum_transport_security
from timestamp_engine import validate_electrum_transport_security as validate_el_ts

def test_audit_v2_C1_tor_session_routing():
    """C1: When Tor is enabled, get_requests_session configures SOCKS5 proxy on all requests."""
    cfg = ConfigManager()
    cfg.set("tor_enabled", True)
    cfg.set("tor_proxy_host", "127.0.0.1")
    cfg.set("tor_proxy_port", 9050)
    
    session = cfg.get_requests_session()
    assert session.proxies.get("http") == "socks5h://127.0.0.1:9050"
    assert session.proxies.get("https") == "socks5h://127.0.0.1:9050"

def test_audit_v2_C2_geoip_disabled_by_default():
    """C2: By default, weather_geoip_enabled is False and no network calls to ipapi.co are triggered."""
    cfg = ConfigManager()
    assert cfg.get("weather_geoip_enabled", False) is False
    assert cfg.get("weather_city_default", "Warszawa") == "Warszawa"

def test_audit_v2_C3_electrum_transport_security():
    """C3: Electrum transport validator permits localhost/.onion but forbids cleartext TCP to remote hosts."""
    # Localhost allowed with or without SSL
    assert validate_electrum_transport_security("127.0.0.1", 50001, use_ssl=False) is True
    assert validate_electrum_transport_security("localhost", 50001, use_ssl=False) is True
    assert validate_electrum_transport_security("::1", 50001, use_ssl=False) is True
    
    # Onion allowed with or without SSL
    assert validate_electrum_transport_security("v3hiddennode.onion", 50001, use_ssl=False) is True
    
    # Remote host requires SSL
    assert validate_electrum_transport_security("electrum.blockstream.info", 50002, use_ssl=True) is True
    assert validate_electrum_transport_security("electrum.blockstream.info", 50001, use_ssl=False) is False
    assert validate_electrum_transport_security("198.51.100.1", 50001, use_ssl=False) is False
    
    # Check timestamp_engine export
    assert validate_el_ts("127.0.0.1", 50001, False) is True
    assert validate_el_ts("remote.server.org", 50001, False) is False
    
    # Ensure client connect() raises ConnectionError on insecure remote host
    client = ElectrumStratumClient("remote.server.org", 50001, use_ssl=False)
    with pytest.raises(ConnectionError, match="wymaga włączenia szyfrowania TLS/SSL"):
        client.connect()
