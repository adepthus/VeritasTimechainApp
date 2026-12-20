# -*- coding: utf-8 -*-
"""
Veritas Timechain Anchor — lokalny podpis Taproot (v10.3)
=========================================================
Uruchom: python3 sign_and_broadcast.py --txid <64hex> --vout <n> --value <sat> --fee <sat> --payload <tekst>

Skrypt:
  1. Przyjmuje dane UTXO i payload OP_RETURN wyłącznie z argumentów CLI (brak domyślnego UTXO)
  2. Pyta o 12 słów seed (lokalnie, nie wysyła nigdzie)
  3. Wyprowadza klucze Taproot (BIP-86) dla adresu m/86'/0'/0'/0/0
  4. Buduje i podpisuje transakcję Taproot (BIP-340 Schnorr signatures)
  5. Automatycznie kieruje resztę (change) na nowo wyprowadzony klucz
  6. Wyświetla raw hex gotowy do rozgłoszenia (mempool.space/api/tx lub Sparrow)

Wymagania: pip install embit

NOTA ARCHITEKTONICZNA:
  Kanoniczna implementacja build_op_return_script() żyje w veritas_engine.py.
  Ten skrypt importuje ją stamtąd (single source of truth).
"""

import argparse
import gc
import getpass
import sys
import hashlib
import struct

try:
    from embit import bip39, bip32, ec
    from embit.script import Script
    from embit.transaction import Transaction, TransactionInput, TransactionOutput
    from embit.hashes import tagged_hash
except ImportError:
    print("Brak biblioteki embit. Zainstaluj ją komendą: pip install embit")
    sys.exit(1)

try:
    from veritas_engine import build_op_return_script
except ImportError:
    # Fallback standalone: jeśli veritas_engine.py nie jest dostępny w PATH
    def build_op_return_script(payload_bytes: bytes) -> bytes:
        """Standalone fallback — identyczna logika jak veritas_engine.build_op_return_script."""
        if not isinstance(payload_bytes, (bytes, bytearray)):
            raise TypeError(f"OP_RETURN payload must be bytes, got {type(payload_bytes).__name__}")
        payload_bytes = bytes(payload_bytes)
        length = len(payload_bytes)
        if length == 0:
            raise ValueError("OP_RETURN payload cannot be empty (requires 1..80 bytes).")
        if length > 80:
            raise ValueError(
                f"OP_RETURN payload too large: {length} bytes (max 80). "
                f"Standard OP_RETURN scriptPubKey is limited to 83 bytes; "
                f"shorten the payload (no silent truncation)."
            )
        if length <= 75:
            script = bytes([0x6a, length]) + payload_bytes
        else:
            script = bytes([0x6a, 0x4c, length]) + payload_bytes
        if len(script) > 83:
            raise ValueError(f"OP_RETURN scriptPubKey too large: {len(script)} bytes (max 83).")
        return script


# ── Wartości przykładowe (TYLKO testy jednostkowe; CLI wymaga jawnych argumentów) ──
# Celowo nie wskazują żadnego realnego UTXO: zerowy TXID, okrągłe kwoty, a klucz
# to publiczny wektor BIP-86 dla mnemonika "abandon ×11 about".
DEFAULT_TXID_HEX   = '00' * 32
DEFAULT_VOUT       = 0
DEFAULT_UTXO_VALUE = 10000   # sat
DEFAULT_FEE        = 500     # sat
DEFAULT_PAYLOAD    = 'VERITAS:example-placeholder'
DEFAULT_SRC_PUB    = 'a60869f0dbcf1dc659c9cecbaf8050135ea9e8cdc487053f1dc6880949dc684c'

# Ścieżka derywacji dla Taproot (BIP-86)
DERIVATION_PATH = "m/86h/0h/0h/0/0"


# ── Funkcje Pomocnicze Serializacji ──────────────────────────────────────────

def varint(n: int) -> bytes:
    if n < 0xfd:
        return bytes([n])
    if n <= 0xffff:
        return b'\xfd' + struct.pack('<H', n)
    return b'\xfe' + struct.pack('<I', n)

def sf(s: bytes) -> bytes:
    return varint(len(s)) + s


def build_unsigned_tx(payload: str, change_pubkey_hex: str, txid_hex: str, vout: int, utxo_value: int, fee: int) -> bytes:
    if isinstance(vout, bool) or int(vout) < 0 or int(vout) >= 0xFFFFFFFF:
        raise ValueError(f"Invalid vout ({vout!r}): coinbase (0xffffffff) or negative vout is forbidden.")
    pb = payload.encode('utf-8')
    op_return_script = build_op_return_script(pb)

    chg_pub = bytes.fromhex(change_pubkey_hex)
    p2tr_script = bytes([0x51, 0x20]) + chg_pub

    txid_le = bytes.fromhex(txid_hex)[::-1]
    vin  = txid_le + struct.pack('<I', vout) + sf(b'') + b'\xfd\xff\xff\xff'
    
    change_value = utxo_value - fee
    vout0 = struct.pack('<Q', 0) + sf(op_return_script)
    vout1 = struct.pack('<Q', change_value) + sf(p2tr_script)

    return struct.pack('<I', 2) + varint(1) + vin + varint(2) + vout0 + vout1 + struct.pack('<I', 0)


def taproot_sighash(unsigned_tx_bytes: bytes, input_index: int, utxo_value: int, utxo_scriptpubkey: bytes) -> bytes:
    """BIP-341 sighash dla key-path spend (SIGHASH_DEFAULT = 0x00)."""
    raw = unsigned_tx_bytes
    pos = 0

    def read_vi(d, p):
        v = d[p]; p += 1
        if v < 0xfd: return v, p
        if v == 0xfd: return struct.unpack_from('<H', d, p)[0], p+2
        return struct.unpack_from('<I', d, p)[0], p+4

    version  = raw[0:4]
    pos = 4
    in_count, pos = read_vi(raw, pos)
    inputs = []
    for _ in range(in_count):
        txid = raw[pos:pos+32]; pos += 32
        vout = raw[pos:pos+4];  pos += 4
        slen, pos = read_vi(raw, pos)
        script_ = raw[pos:pos+slen]; pos += slen
        seq  = raw[pos:pos+4];  pos += 4
        inputs.append((txid, vout, script_, seq))

    out_count, pos = read_vi(raw, pos)
    outputs = []
    for _ in range(out_count):
        val   = raw[pos:pos+8]; pos += 8
        slen, pos = read_vi(raw, pos)
        sc    = raw[pos:pos+slen]; pos += slen
        outputs.append((val, sc))
    locktime = raw[pos:pos+4]

    # BIP-341 §4: intermediate hashes use SINGLE SHA-256 (not double)
    sha_prevouts = hashlib.sha256(
        b''.join(t+v for t,v,_,_ in inputs)).digest()
    sha_amounts  = hashlib.sha256(
        b''.join(struct.pack('<Q', utxo_value) for _ in inputs)).digest()
    sha_scriptpubkeys = hashlib.sha256(
        b''.join(sf(utxo_scriptpubkey) for _ in inputs)).digest()
    sha_sequences = hashlib.sha256(
        b''.join(s for _,_,_,s in inputs)).digest()
    sha_outputs   = hashlib.sha256(
        b''.join(v + sf(s) for v,s in outputs)).digest()

    txid_i, vout_i, _, seq_i = inputs[input_index]
    spend_type = bytes([0x00])  # no annex, key-path

    msg = (
        bytes([0x00])      # epoch byte (BIP-341 §4)
        + bytes([0x00])    # sighash type = SIGHASH_DEFAULT
        + version
        + locktime
        + sha_prevouts
        + sha_amounts
        + sha_scriptpubkeys
        + sha_sequences
        + sha_outputs
        + spend_type
        + struct.pack('<I', input_index)
    )

    return tagged_hash("TapSighash", msg)


class HotWalletOptInError(PermissionError):
    """Odmowa podpisu soft-seed (hot wallet) bez jawnego opt-in (fail-closed)."""


def is_hot_wallet_allowed(*, allow_hot_wallet: bool = False, config: object = None) -> bool:
    """Sprawdza jawny opt-in dla podpisu soft-seed (hot wallet) — fail-closed."""
    if allow_hot_wallet:
        return True
    cfg = config
    if cfg is None:
        try:
            from timechain_config import ConfigManager
            cfg = ConfigManager.last_instance()
        except Exception:
            cfg = None
    if cfg is not None:
        try:
            getter = getattr(cfg, "get", None)
            if callable(getter):
                return bool(getter("hot_wallet_opt_in", False))
            if isinstance(cfg, dict):
                return bool(cfg.get("hot_wallet_opt_in", False))
        except Exception:
            return False
    return False


def require_hot_wallet_opt_in(*, allow_hot_wallet: bool = False, config: object = None) -> None:
    """Wymusza jawny opt-in przed podpisem z gorącego seeda w RAM (fail-closed)."""
    if not is_hot_wallet_allowed(allow_hot_wallet=allow_hot_wallet, config=config):
        raise HotWalletOptInError(
            "Lokalny podpis soft-seed (hot wallet) jest zablokowany (fail-closed, hot_wallet_opt_in=False). "
            "Użyj portfela sprzętowego (--hwi) albo jawnie potwierdź tryb hot-wallet "
            "(--allow-hot-wallet / allow_hot_wallet=True / hot_wallet_opt_in=True w konfiguracji)."
        )


def derive_taproot_key(
    seed_bytes: bytes,
    *,
    allow_hot_wallet: bool = False,
    config: object = None,
) -> ec.PrivateKey:
    """BIP-86 derywacja: m/86'/0'/0'/0/0 -> klucz prywatny (wymaga jawnego opt-in hot-wallet)."""
    require_hot_wallet_opt_in(allow_hot_wallet=allow_hot_wallet, config=config)
    root = bip32.HDKey.from_seed(seed_bytes)
    child = root.derive("m/86h/0h/0h/0/0")
    return child.key


HARDENED = 0x80000000
BIP86_ACCOUNT = [86 | HARDENED, 0 | HARDENED, 0 | HARDENED]


class HWIChangeError(ValueError):
    """Odmowa budowy tx HWI zamiast wysłania reszty na wektor testowy DEFAULT_SRC_PUB."""


def resolve_hwi_change_pubkey(xpub_str: str, branch: int = 1, index: int = 0) -> str:
    """Wyprowadza tweaked x-only pubkey Taproot z xpub konta BIP-86 (m/86'/0'/0').
    branch 0 = receive, 1 = change. Nigdy nie wraca do DEFAULT_SRC_PUB — puste xpub = wyjątek."""
    if not xpub_str or not str(xpub_str).strip():
        raise HWIChangeError(
            "Brak xpub urządzenia — odmowa budowy transakcji HWI (fail-closed, bez DEFAULT_SRC_PUB)."
        )
    info = derive_bip86_from_account_xpub(xpub_str, branch, index)
    hex_pub = info["tweaked_xonly_hex"]
    if not hex_pub:
        raise HWIChangeError("Pusty klucz change z xpub urządzenia — odmowa budowy transakcji.")
    return hex_pub


def derive_bip86_from_account_xpub(xpub_str: str, branch: int, index: int = 0) -> dict:
    """Zwraca internal PublicKey + tweaked x-only hex z xpub konta. Rzuca HWIChangeError."""
    try:
        xpub = bip32.HDKey.from_string(str(xpub_str).strip())
        child = xpub.derive(f"m/{int(branch)}/{int(index)}")
        internal = child.key
        if hasattr(internal, "get_public_key"):
            internal = internal.get_public_key()
        tweaked = internal.taproot_tweak(b"")
        tweaked_hex = tweaked.xonly().hex()
    except HWIChangeError:
        raise
    except Exception as e:
        raise HWIChangeError(
            f"Nie udało się wyprowadzić klucza Taproot z xpub urządzenia: {e}"
        ) from e
    if not tweaked_hex:
        raise HWIChangeError("Derywacja xpub dała pusty klucz Taproot.")
    return {
        "internal_pubkey": internal,
        "tweaked_xonly_hex": tweaked_hex,
        "branch": int(branch),
        "index": int(index),
    }


def build_hwi_psbt(payload: str, xpub_str: str, master_fingerprint_hex: str,
                   txid_hex: str, vout: int, utxo_value: int, fee: int):
    """Buduje PSBT HWI z change z xpub urządzenia, witness_utxo i derywacjami BIP-32.
    Rzuca HWIChangeError zamiast użyć DEFAULT_SRC_PUB."""
    from embit.psbt import PSBT, DerivationPath
    from embit.transaction import TransactionOutput
    from embit.script import Script
    import base64

    recv = derive_bip86_from_account_xpub(xpub_str, 0, 0)
    change = derive_bip86_from_account_xpub(xpub_str, 1, 0)
    change_hex = change["tweaked_xonly_hex"]
    recv_hex = recv["tweaked_xonly_hex"]
    if change_hex.lower() == DEFAULT_SRC_PUB.lower() and str(xpub_str).strip() == "":
        raise HWIChangeError("Odmowa: change spadłby na DEFAULT_SRC_PUB.")

    unsigned_tx = build_unsigned_tx(payload, change_hex, txid_hex, vout, utxo_value, fee)
    embit_tx = Transaction.parse(unsigned_tx)
    psbt_obj = PSBT(embit_tx)

    utxo_script = Script(bytes([0x51, 0x20]) + bytes.fromhex(recv_hex))
    psbt_obj.inputs[0].witness_utxo = TransactionOutput(utxo_value, utxo_script)

    fp_hex = (master_fingerprint_hex or "").strip().replace("0x", "")
    if fp_hex:
        try:
            fp = bytes.fromhex(fp_hex)
            recv_path = BIP86_ACCOUNT + [0, 0]
            change_path = BIP86_ACCOUNT + [1, 0]
            psbt_obj.inputs[0].taproot_internal_key = recv["internal_pubkey"]
            psbt_obj.inputs[0].taproot_bip32_derivations[recv["internal_pubkey"]] = (
                [],
                DerivationPath(fp, recv_path),
            )
            if len(psbt_obj.outputs) > 1:
                psbt_obj.outputs[1].taproot_internal_key = change["internal_pubkey"]
                psbt_obj.outputs[1].taproot_bip32_derivations[change["internal_pubkey"]] = (
                    [],
                    DerivationPath(fp, change_path),
                )
        except Exception:
            pass

    if psbt_obj.inputs[0].witness_utxo is None:
        raise HWIChangeError("PSBT bez witness_utxo — odmowa podpisu HWI.")

    psbt_b64 = base64.b64encode(psbt_obj.serialize()).decode("ascii")
    return psbt_obj, psbt_b64, change_hex


def extract_and_validate_schnorr_sigs(psbt) -> list:
    """
    Fail-closed walidator podpisów PSBT (audyt V3/R3):
      - ANY `partial_sigs` (ECDSA/legacy) na jakimkolwiek wejściu → ValueError
        ("partial_sigs (ECDSA)") — projekt akceptuje WYŁĄCZNIE BIP-340 Schnorra.
      - Taproot key-path signature musi mieć dokładnie 64 B.
    Zwraca listę zweryfikowanych 64-bajtowych sygnatur.
    Kompatybilne z embit.psbt.PSBT oraz mockami w testach.
    """
    sigs = []
    inputs = getattr(psbt, "inputs", None) or []
    for idx, inp in enumerate(inputs):
        partial = getattr(inp, "partial_sigs", None)
        if partial:
            raise ValueError(
                f"Wejście #{idx}: wykryto partial_sigs (ECDSA) — "
                f"odrzucono (fail-closed; dozwolony wyłącznie BIP-340 Schnorr)."
            )
        tap_sig = getattr(inp, "taproot_key_path_sig", None)
        if tap_sig:
            tap_sig = bytes(tap_sig)
            if len(tap_sig) != 64:
                raise ValueError(
                    f"Wejście #{idx}: sygnatura Taproot key-path ma {len(tap_sig)} B — "
                    f"oczekiwano 64-bajtowej sygnatury Schnorra."
                )
            sigs.append(tap_sig)
    return sigs


def build_final_tx(sig_bytes: bytes, change_pubkey_hex: str, txid_hex: str, vout: int, utxo_value: int, fee: int, payload: str) -> bytes:
    """Serializacja transakcji Segwit v1 (Taproot) wraz z Witness."""
    if isinstance(vout, bool) or int(vout) < 0 or int(vout) >= 0xFFFFFFFF:
        raise ValueError(f"Invalid vout ({vout!r}): coinbase (0xffffffff) or negative vout is forbidden.")
    pb = payload.encode('utf-8')
    op_return_script = build_op_return_script(pb)

    chg_pub = bytes.fromhex(change_pubkey_hex)
    p2tr_script = bytes([0x51, 0x20]) + chg_pub

    txid_le = bytes.fromhex(txid_hex)[::-1]

    version  = struct.pack('<I', 2)
    marker   = b'\x00\x01'  # segwit marker + flag
    locktime = struct.pack('<I', 0)

    vin = txid_le + struct.pack('<I', vout) + sf(b'') + b'\xfd\xff\xff\xff'
    change_value = utxo_value - fee
    vout0 = struct.pack('<Q', 0) + sf(op_return_script)
    vout1 = struct.pack('<Q', change_value) + sf(p2tr_script)
    witness = varint(1) + sf(sig_bytes)

    return version + marker + varint(1) + vin + varint(2) + vout0 + vout1 + witness + locktime


# ── Funkcja Główna (CLI) ─────────────────────────────────────────────────────

def _txid_arg(value: str) -> str:
    val_clean = str(value).strip().lower().replace("0x", "")
    if len(val_clean) != 64:
        raise argparse.ArgumentTypeError(f"TXID musi mieć 64 znaki hex, otrzymano {len(val_clean)}.")
    try:
        int(val_clean, 16)
    except ValueError:
        raise argparse.ArgumentTypeError("TXID: niepoprawny format heksadecymalny.")
    if val_clean == DEFAULT_TXID_HEX:
        raise argparse.ArgumentTypeError("TXID: zerowy TXID to placeholder, nie realne UTXO.")
    return val_clean


def parse_cli_args(argv=None) -> argparse.Namespace:
    """Wszystkie parametry UTXO i payload są wymagane — brak domyślnego UTXO w kodzie."""
    p = argparse.ArgumentParser(
        description="Veritas Timechain Anchor — lokalny podpis Taproot (OP_RETURN ≤ 80 B, script ≤ 83 B)."
    )
    p.add_argument("--txid", required=True, type=_txid_arg, help="TXID wydawanego UTXO (64 hex)")
    p.add_argument("--vout", required=True, type=int, help="Indeks wyjścia UTXO")
    p.add_argument("--value", required=True, type=int, help="Wartość UTXO w satoshi")
    p.add_argument("--fee", required=True, type=int, help="Opłata w satoshi")
    p.add_argument("--payload", required=True, help="Ładunek OP_RETURN (UTF-8, max 80 B)")
    p.add_argument("--hwi", action="store_true", help="Podpis portfelem sprzętowym (HWI)")
    p.add_argument(
        "--allow-hot-wallet",
        action="store_true",
        default=False,
        help="Jawny opt-in: zezwól na lokalny podpis soft-seed w RAM (domyślnie zablokowane; preferuj --hwi).",
    )
    args = p.parse_args(argv)
    if not 0 <= args.vout <= 0xFFFF:
        p.error("--vout poza zakresem [0, 65535]")
    if args.value <= 0 or args.fee <= 0:
        p.error("--value i --fee muszą być dodatnie")
    if args.value <= args.fee:
        p.error(f"Wartość UTXO ({args.value} sat) musi być większa niż opłata ({args.fee} sat).")
    try:
        build_op_return_script(args.payload.encode("utf-8"))
    except ValueError as exc:
        p.error(str(exc))
    return args


def _input_int(prompt: str, default: int, min_val: int = 0, max_val: int = 2**63) -> int:
    """Safely read an integer from stdin with range validation."""
    while True:
        raw = input(prompt).strip()
        if not raw:
            return default
        try:
            val = int(raw)
        except ValueError:
            print(f"  ✗ Podaj prawidłową liczbę całkowitą. Spróbuj ponownie.")
            continue
        if val < min_val or val > max_val:
            print(f"  ✗ Wartość musi być w zakresie [{min_val}, {max_val}]. Spróbuj ponownie.")
            continue
        return val


def main(argv=None, *, allow_hot_wallet: bool = False, config: object = None):
    args = parse_cli_args(argv)
    txid_hex = args.txid
    vout = args.vout
    utxo_value = args.value
    fee = args.fee
    payload = args.payload

    print("=" * 60)
    print("  Veritas Timechain Anchor — Dynamiczny Podpis Taproot")
    print("=" * 60)
    print(f"UTXO: {txid_hex}:{vout} | {utxo_value} sat | fee {fee} sat")
    print(f"OP_RETURN: {len(payload.encode('utf-8'))} B")
    print()

    if args.hwi:
        try:
            import hwi_engine
            if not hwi_engine.is_hwi_available():
                print("\n[!] BŁĄD: Biblioteka 'hwi' nie jest zainstalowana.")
                print("    Zainstaluj ją poleceniem: pip install hwi")
                sys.exit(1)
                
            print("\n[*] Wyszukiwanie podłączonych portfeli sprzętowych USB...")
            devices = hwi_engine.enumerate_hardware_devices()
            if not devices:
                print("[-] Nie wykryto podłączonych portfeli sprzętowych.")
                print("    Upewnij się, że urządzenie jest odblokowane i podłączone przez USB.")
                sys.exit(1)
                
            print("\nWykryte urządzenia:")
            for idx, dev in enumerate(devices):
                print(f"  [{idx+1}] {dev.get('type', 'Urządzenie').upper()} ({dev.get('model', 'model')}) - Fingerprint: {dev.get('fingerprint', 'nieznany')}")
                
            dev_idx = 0
            if len(devices) > 1:
                dev_idx = _input_int(f"Wybierz urządzenie [1-{len(devices)}]: ", 1, min_val=1, max_val=len(devices)) - 1
                
            selected_dev = devices[dev_idx]
            client = hwi_engine.get_device_client(selected_dev["type"], selected_dev.get("fingerprint"))
            print(f"\n[+] Połączono z {selected_dev['type'].upper()}.")
            
            # Pobierz xpub BIP-86
            print("[*] Pobieranie klucza publicznego ze ścieżki m/86'/0'/0'...")
            xpub_info = hwi_engine.derive_bip86_taproot_xpub(client, "m/86h/0h/0h")
            print(f"[+] Master Fingerprint: {xpub_info.get('master_fingerprint')}")
            print(f"[+] XPUB: {xpub_info.get('xpub')}")
            
            # Change i witness_utxo wyłącznie z xpub urządzenia — nigdy DEFAULT_SRC_PUB.
            xpub_str = (xpub_info.get("xpub") or "") if isinstance(xpub_info, dict) else ""
            fp_hex = (xpub_info.get("master_fingerprint") or "") if isinstance(xpub_info, dict) else ""
            _psbt_obj, psbt_b64, change_pubkey_hex = build_hwi_psbt(
                payload, xpub_str, fp_hex, txid_hex, vout, utxo_value, fee
            )
            print(f"[+] Change (BIP-86 m/86'/0'/0'/1/0): {change_pubkey_hex}")

            inspection = hwi_engine.inspect_psbt_transaction(
                psbt_b64,
                expected_master_fingerprint=fp_hex or None,
            )
            print("\n[PRE-FLIGHT] Opłata: {fee} sat | Wejścia: {ins} | Zmiana: {chg}".format(
                fee=inspection.get("fee_sat", 0),
                ins=inspection.get("inputs_total_sat", 0),
                chg=inspection.get("change_address") or "BRAK",
            ))
            if not inspection.get("parse_ok") or int(inspection.get("inputs_total_sat") or 0) <= 0:
                print("[!] Inspekcja PSBT niekompletna — odmawiam podpisu.")
                sys.exit(1)
            confirm = input("Zatwierdzić fee/change i podpisać na HWI? [y/N]: ").strip().lower()
            if confirm not in ("y", "yes", "t", "tak"):
                print("Anulowano.")
                sys.exit(0)
            print("\n[*] Potwierdź podpis na ekranie urządzenia sprzętowego...")
            sign_res = hwi_engine.sign_psbt_with_hardware_wallet(
                client, psbt_b64, inspection_approved=True
            )
            signed_b64 = sign_res.get("signed_psbt", "")
            print("[+] Transakcja została pomyślnie podpisana na urządzeniu sprzętowym!")
            print(f"\nPodpisany PSBT (Base64):\n{signed_b64}")
            sys.exit(0)
            
        except Exception as hwi_err:
            print(f"\n[!] Błąd operacji sprzętowej HWI: {hwi_err}")
            sys.exit(1)

    effective_hot_opt_in = bool(allow_hot_wallet or getattr(args, "allow_hot_wallet", False))
    try:
        require_hot_wallet_opt_in(allow_hot_wallet=effective_hot_opt_in, config=config)
    except HotWalletOptInError as opt_err:
        print(f"\n[!] BŁĄD: {opt_err}")
        sys.exit(1)

    print("Podaj 12 słów seed phrase (oddzielone spacją):")
    print("(ziarno przetwarzane jest lokalnie i nie opuszcza programu)")
    print()

    # Wrażliwe dane — obsługa w bloku try/finally z czyszczeniem pamięci
    mnemonic = None
    seed = None
    privkey = None
    tweaked_privkey = None
    try:
        mnemonic = getpass.getpass("> ").strip()

        if not bip39.mnemonic_is_valid(mnemonic):
            print("BŁĄD: Podano nieprawidłowy mnemonic.")
            sys.exit(1)

        seed = bip39.mnemonic_to_seed(mnemonic)
        privkey = derive_taproot_key(seed, allow_hot_wallet=effective_hot_opt_in, config=config)
        pubkey = privkey.get_public_key()

        # BIP-86/BIP-341 Tweaking (Key-Path spend with no scripts tree)
        tweaked_pubkey = pubkey.taproot_tweak(b"")
        tweaked_privkey = privkey.taproot_tweak(b"")

        pubkey_hex = pubkey.xonly().hex()
        tweaked_pubkey_hex = tweaked_pubkey.xonly().hex()

        print(f"\nWyprowadzony wewnętrzny klucz publiczny (x-only): {pubkey_hex}")
        print(f"Zmodyfikowany (tweaked) klucz publiczny Taproot: {tweaked_pubkey_hex}")

        # Reszta (change) wraca na ten sam adres derived z seed (tweaked);
        # podpis zawsze względem klucza faktycznie wywiedzionego z podanego seedu.
        change_pubkey_hex = tweaked_pubkey_hex
        utxo_scriptpubkey = bytes([0x51, 0x20]) + bytes.fromhex(tweaked_pubkey_hex)

        unsigned_tx = build_unsigned_tx(payload, change_pubkey_hex, txid_hex, vout, utxo_value, fee)
        sighash = taproot_sighash(unsigned_tx, 0, utxo_value, utxo_scriptpubkey)

        print(f"\nSighash: {sighash.hex()}")

        # Podpis Schnorra (BIP-340) na zmodyfikowanym kluczu prywatnym
        sig = tweaked_privkey.schnorr_sign(sighash)
        sig_bytes = sig.serialize()
        print(f"Wygenerowany podpis Schnorra (BIP-340): {sig_bytes.hex()}")

        final_tx = build_final_tx(sig_bytes, change_pubkey_hex, txid_hex, vout, utxo_value, fee, payload)

        print(f"\n{'='*60}")
        print("RAW TRANSACTION HEX (Gotowa do rozgłoszenia lub importu):")
        print(f"{'='*60}")
        print(final_tx.hex())
        print(f"{'='*60}")
        print(f"\nRozmiar transakcji: {len(final_tx)} bajtów")
        print("\nRozgłoszenie bezpośrednie:")
        print(f"  curl -X POST https://mempool.space/api/tx -d '{final_tx.hex()}'")

        # Zapisz plik wyjściowy
        with open('VERITAS_signed_tx.hex', 'w') as f:
            f.write(final_tx.hex())
        print("\nZapisano do pliku: VERITAS_signed_tx.hex")

    finally:
        # Bezpieczne czyszczenie wrażliwych danych z pamięci
        del mnemonic, seed, privkey, tweaked_privkey
        gc.collect()


if __name__ == '__main__':
    main()

