# -*- coding: utf-8 -*-
"""
Veritas Timechain Suite — Hardware Wallet Interface (HWI) Engine
================================================================
Moduł komunikacji z fizycznymi portfelami sprzętowymi:
  - Coldcard (Mk3 / Mk4 / Q)
  - Trezor (One / T / Safe 3 / Safe 5)
  - BitBox02 (Bitcoin-only / Multi)
  - Ledger (Nano S / Nano S Plus / Nano X / Stax / Flex)
  - Blockstream Jade (USB / Virtual)

Umożliwia:
  1. Wykrywanie urządzeń (USB/HID/Serial)
  2. Pobieranie odcisku klucza głównego (Master Key Fingerprint) i kluczy publicznych (xpub / Taproot BIP-86)
  3. Bezpieczne podpisywanie transakcji PSBT bezpośrednio na ekranie urządzenia bez ujawniania seedu w RAM.
"""

import logging
from typing import List, Dict, Any, Optional

try:
    import hwilib
    from hwilib.commands import (
        enumerate as hwi_enumerate,
        find_device as hwi_find_device
    )
    from hwilib.devices import coldcard, trezor, bitbox02, ledger, jade
    from hwilib.psbt import PSBT as HWI_PSBT
    HAS_HWI = True
except ImportError:
    HAS_HWI = False
    hwilib = None
    HWI_PSBT = None


def is_hwi_available() -> bool:
    """Zwraca True, jeśli biblioteka HWI (hwilib) jest zainstalowana w środowisku."""
    return HAS_HWI


def enumerate_hardware_devices() -> List[Dict[str, Any]]:
    """
    Wykrywa podłączone portfele sprzętowe.
    Zwraca listę słowników z metadanymi urządzeń:
      [{"type": "coldcard", "model": "mk4", "path": "...", "fingerprint": "...", "needs_pin_sent": False}, ...]
    """
    if not HAS_HWI:
        logging.info("[HWI] Biblioteka hwilib nie jest zainstalowana. Uruchom: pip install hwi")
        return []

    devices = []
    try:
        raw_devices = hwi_enumerate()
        for dev in raw_devices:
            dev_info = {
                "type": dev.get("type", "unknown"),
                "model": dev.get("model", "unknown"),
                "path": dev.get("path", ""),
                "fingerprint": dev.get("fingerprint", ""),
                "needs_pin_sent": dev.get("needs_pin_sent", False),
                "needs_passphrase_sent": dev.get("needs_passphrase_sent", False),
                "error": dev.get("error", None)
            }
            devices.append(dev_info)
    except Exception as e:
        logging.error(f"[HWI] Błąd podczas wykrywania urządzeń sprzętowych: {e}")
        
    return devices


def enumerate_hardware_wallets() -> List[Dict[str, Any]]:
    """Alias historyczny — GUI i starsze testy wołały tę nazwę."""
    return enumerate_hardware_devices()


def get_device_client(device_type: str, fingerprint: Optional[str] = None) -> Any:
    """Tworzy i zwraca klienta HWI dla danego urządzenia.
    
    Parametry odpowiadają rzeczywistemu API hwilib.commands.find_device():
      - device_type: typ urządzenia (np. 'coldcard', 'trezor')
      - fingerprint: opcjonalny 8-znakowy hex master fingerprint do identyfikacji
    
    UWAGA: find_device() NIE ma parametru 'path' ani 'type' — wyłącznie
    'device_type' i 'fingerprint'. Zweryfikowano empirycznie z hwilib.
    """
    if not HAS_HWI:
        raise ImportError("Biblioteka 'hwi' nie jest zainstalowana. Zainstaluj ją komendą: pip install hwi")

    try:
        client = hwi_find_device(device_type=device_type, fingerprint=fingerprint)
        if client is None:
            raise ConnectionError(
                f"Nie znaleziono urządzenia sprzętowego typu '{device_type}'"
                + (f" (fingerprint: {fingerprint})" if fingerprint else "")
                + "."
            )
        return client
    except Exception as e:
        logging.error(f"[HWI] Błąd połączenia z urządzeniem {device_type}: {e}")
        raise


def get_master_fingerprint(client: Any) -> str:
    """Pobiera 8-znakowy hex fingerprint klucza głównego (BIP-32 root fingerprint)."""
    try:
        if hasattr(client, "get_master_fingerprint_hex"):
            return client.get_master_fingerprint_hex()
        fp = client.get_master_fingerprint()
        if isinstance(fp, bytes):
            return fp.hex()
        return str(fp)
    except Exception as e:
        logging.error(f"[HWI] Błąd pobierania master fingerprint: {e}")
        raise


def derive_bip86_taproot_xpub(client: Any, derivation_path: str = "m/86h/0h/0h") -> Dict[str, str]:
    """
    Pobiera rozszerzony klucz publiczny (xpub) oraz wewnętrzny klucz dla ścieżki BIP-86 (Taproot).
    Domyślna ścieżka: m/86'/0'/0' (Bitcoin Mainnet Account 0).
    """
    try:
        res = client.get_pubkey_at_path(derivation_path)
        if isinstance(res, dict):
            xpub = res.get("xpub", "")
        elif hasattr(res, 'to_string'):
            # hwilib.key.ExtendedKey — nie ma __str__, trzeba użyć to_string()
            xpub = res.to_string()
        else:
            raise TypeError(
                f"[HWI] get_pubkey_at_path() zwrócił nieoczekiwany typ: {type(res).__name__}. "
                f"Oczekiwano obiektu z metodą to_string() lub dict."
            )
        return {
            "path": derivation_path,
            "xpub": xpub,
            "master_fingerprint": get_master_fingerprint(client)
        }
    except Exception as e:
        logging.error(f"[HWI] Błąd derywacji klucza publicznego ze ścieżki {derivation_path}: {e}")
        raise


def sign_psbt_with_hardware_wallet(client: Any, psbt_b64: str, inspection_approved: bool = False) -> Dict[str, Any]:
    """
    Wysyła transakcję PSBT do podpisania na portfelu sprzętowym.
    Wymaga wcześniejszego zatwierdzenia pre-flight (fee / change) — fail-closed.
    
    Zwraca słownik:
      {"signed_psbt": "...base64...", "complete": True/False}
    """
    if not inspection_approved:
        raise PermissionError(
            "PSBT wymaga zatwierdzenia pre-flight (opłata sieciowa i adres zmiany) "
            "zanim trafi na urządzenie sprzętowe."
        )
    try:
        # Deserializacja PSBT z base64 do obiektu hwilib.psbt.PSBT
        if HWI_PSBT is not None:
            psbt_obj = HWI_PSBT()
            psbt_obj.deserialize(psbt_b64)
            res = client.sign_tx(psbt_obj)
        else:
            # Fallback gdy hwilib niedostępne (nie powinno wystąpić — guard na górze)
            res = client.sign_tx(psbt_b64)

        if isinstance(res, dict):
            return {
                "signed_psbt": res.get("psbt", psbt_b64),
                "complete": res.get("complete", False)
            }

        # res jest obiektem PSBT — serializuj z powrotem do base64
        if hasattr(res, 'serialize'):
            signed_b64 = res.serialize()
        else:
            signed_b64 = str(res)

        # Sprawdź kompletność: wszystkie wejścia muszą mieć finalne skrypty/świadków
        # FIX (audyt): hwilib.psbt.PartiallySignedInput.final_script_witness NIE jest
        # nigdy None — konstruktor zawsze tworzy pusty obiekt CTxInWitness(), nawet
        # dla całkowicie niepodpisanego wejścia. `getattr(inp, 'final_script_witness', None)`
        # zwracał więc ZAWSZE prawdziwy (truthy) obiekt, więc `complete` był ZAWSZE True —
        # także dla PSBT odrzuconego/anulowanego na urządzeniu (np. użytkownik nacisnął
        # "Cancel" na Coldcard) albo tylko częściowo podpisanego w kontekście multisig.
        # To dokładnie ten rodzaj cichej fałszywej "działa" zamiast jawnego "nie działa",
        # przed którym ostrzega własna filozofia projektu — aplikacja mogłaby próbować
        # rozgłosić transakcję, którą urządzenie w rzeczywistości nigdy nie podpisało.
        # Naprawiono: `final_script_sig` sprawdzane na niepustość bajtów (poprawne, było
        # OK), `final_script_witness` sprawdzane przez jego własną metodę `.is_null()`
        # (zweryfikowano empirycznie przeciw zainstalowanej hwilib 3.2.0), nie przez samą
        # obecność obiektu.
        complete = False
        if hasattr(res, 'inputs') and res.inputs:
            def _witness_present(inp):
                wit = getattr(inp, "final_script_witness", None)
                if wit is None:
                    return False
                if isinstance(wit, (bytes, bytearray)):
                    return len(wit) > 0
                if hasattr(wit, "is_null"):
                    try:
                        return not wit.is_null()
                    except Exception:
                        return False
                return bool(wit)

            complete = all(
                bool(getattr(inp, "final_script_sig", b"") or b"")
                or _witness_present(inp)
                for inp in res.inputs
            )

        return {"signed_psbt": signed_b64, "complete": complete}
    except Exception as e:
        logging.error(f"[HWI] Błąd podpisywania PSBT na portfelu sprzętowym: {e}")
        raise


def prompt_pin_on_device(client: Any, pin: str) -> bool:
    """Przesyła PIN do urządzenia (jeśli wymagane, np. Trezor / KeepKey)."""
    try:
        client.send_pin(pin)
        return True
    except Exception as e:
        logging.error(f"[HWI] Błąd wysyłania PIN do urządzenia: {e}")
        return False


def _extract_op_return_payload(script_data: bytes) -> bytes:
    """Wyodrębnia surowe bajty ładunku z OP_RETURN (w tym OP_PUSHDATA1 dla 76..80 B)."""
    if not script_data or script_data[0] != 0x6a or len(script_data) < 2:
        return b""
    op = script_data[1]
    if 0x01 <= op <= 0x4b:
        return script_data[2 : 2 + op]
    if op == 0x4c and len(script_data) >= 3:
        length = script_data[2]
        return script_data[3 : 3 + length]
    if op == 0x4d and len(script_data) >= 4:
        length = int.from_bytes(script_data[2:4], "little")
        return script_data[4 : 4 + length]
    if op == 0x4e and len(script_data) >= 6:
        length = int.from_bytes(script_data[2:6], "little")
        return script_data[6 : 6 + length]
    return script_data[2:] if len(script_data) > 2 else b""


def _normalize_master_fingerprint(fp: Any) -> Optional[bytes]:
    """Normalizuje 4-bajtowy BIP-32 master fingerprint (hex str lub bytes)."""
    if fp is None:
        return None
    if isinstance(fp, (bytes, bytearray)):
        return bytes(fp) if len(fp) == 4 else None
    cleaned = str(fp).strip().lower().replace("0x", "")
    if len(cleaned) != 8:
        return None
    try:
        return bytes.fromhex(cleaned)
    except ValueError:
        return None


def _iter_output_derivations(psbt_out: Any):
    """Iteruje po wszystkich DerivationPath (zarówno bip32_derivations jak i taproot_bip32_derivations)."""
    bip32_map = getattr(psbt_out, "bip32_derivations", None) or {}
    for der in bip32_map.values():
        if der is not None:
            yield der
    tr_map = getattr(psbt_out, "taproot_bip32_derivations", None) or {}
    for entry in tr_map.values():
        if isinstance(entry, (tuple, list)) and len(entry) >= 2:
            der = entry[1]
        else:
            der = entry
        if der is not None:
            yield der


def inspect_psbt_transaction(
    psbt_b64: str,
    expected_master_fingerprint: Optional[str] = None,
) -> Dict[str, Any]:
    """
    KRYTYCZNY MODUŁ BEZPIECZEŃSTWA (B.2): Human-in-the-Loop PSBT Inspector.
    Analizuje strukturę PSBT przed wysłaniem do portfela sprzętowego (fail-closed):
      - Wymaga wartości UTXO na WSZYSTKICH wejściach (all_inputs_valued) przed parse_ok=True
      - Odrzuca niedofinansowane PSBT (in_sum < out_sum) z parse_ok=False
      - Wylicza dokładną opłatę transakcyjną (fee satoshi oraz sat/vB)
      - Klasyfikuje wyjście jako `change` WYŁĄCZNIE gdy ścieżka ma gałąź wewnętrzną `/1/...`
        ORAZ jej master_fingerprint zgadza się z expected_master_fingerprint (obrona przed change-spoofing)
      - Poprawnie parsuje ładunki OP_RETURN (zarówno <=75 B jak i OP_PUSHDATA1 76..80 B)
      - Generuje ostrzeżenia o anomaliach (np. nadmierna opłata fee, niezweryfikowany change).
    """
    import base64
    analysis: Dict[str, Any] = {
        "parse_ok": False,
        "all_inputs_valued": False,
        "underfunded": False,
        "deficit_sat": 0,
        "inputs_count": 0,
        "inputs_total_sat": 0,
        "outputs_count": 0,
        "outputs_total_sat": 0,
        "fee_sat": 0,
        "fee_btc": 0.0,
        "fee_rate_sat_vb": 0.0,
        "estimated_vsize": 150,
        "outputs": [],
        "recipients": [],
        "change_outputs": [],
        "unverified_change_outputs": [],
        "op_return_payloads": [],
        "change_address": None,
        "op_return_payload": None,
        "has_coinbase_input": False,
        "warnings": []
    }

    expected_fp_bytes = _normalize_master_fingerprint(expected_master_fingerprint)
    if expected_master_fingerprint is not None and expected_fp_bytes is None and str(expected_master_fingerprint).strip():
        analysis["warnings"].append(
            f"⚠️ Nieprawidłowy format expected_master_fingerprint ('{expected_master_fingerprint}') — "
            f"wyjścia /1/... będą traktowane zachowawczo jako odbiorcy."
        )

    try:
        # 1. Próba parsowania przez embit (jeśli dostępny)
        try:
            from embit import psbt as embit_psbt, script
            raw_bytes = base64.b64decode(psbt_b64)
            tx = embit_psbt.PSBT.parse(raw_bytes)

            analysis["inputs_count"] = len(tx.inputs)
            has_coinbase_input = False
            for i, vin in enumerate(getattr(tx.tx, "vin", None) or []):
                if getattr(vin, "txid", None) == b"\x00" * 32 and getattr(vin, "vout", None) == 0xFFFFFFFF:
                    has_coinbase_input = True
                    analysis["warnings"].append(
                        f"Input #{i}: dummy coinbase outpoint (00*32:ffffffff) rejected — not a valid spendable UTXO."
                    )
            analysis["has_coinbase_input"] = has_coinbase_input

            in_sum = 0
            valued_inputs = 0
            for i, inp in enumerate(tx.inputs):
                inp_val = None
                if inp.witness_utxo is not None:
                    inp_val = inp.witness_utxo.value
                elif inp.non_witness_utxo is not None:
                    try:
                        vout_idx = tx.tx.vin[i].vout
                        inp_val = inp.non_witness_utxo.vout[vout_idx].value
                    except Exception:
                        inp_val = None

                if inp_val is None or inp_val < 0:
                    analysis["warnings"].append(
                        f"Input #{i}: brak witness_utxo / poprawnego non_witness_utxo — "
                        f"niekompletne PSBT, odmowa obliczenia fee."
                    )
                else:
                    in_sum += int(inp_val)
                    valued_inputs += 1

            all_inputs_valued = (len(tx.inputs) > 0) and (valued_inputs == len(tx.inputs))
            analysis["all_inputs_valued"] = all_inputs_valued
            analysis["inputs_total_sat"] = in_sum
            analysis["outputs_count"] = len(tx.tx.vout)

            out_sum = 0
            for idx, out in enumerate(tx.tx.vout):
                out_sat = int(out.value)
                out_sum += out_sat
                out_script = out.script_pubkey

                is_op_return = False
                op_ret_text = ""
                op_ret_hex = ""
                addr = "Nieznany skrypt"
                try:
                    if out_script.data and out_script.data[0] == 0x6a:  # OP_RETURN
                        is_op_return = True
                        op_ret_bytes = _extract_op_return_payload(out_script.data)
                        op_ret_hex = op_ret_bytes.hex()
                        try:
                            op_ret_text = op_ret_bytes.decode('utf-8', errors='replace')
                        except Exception:
                            op_ret_text = op_ret_hex
                        analysis["op_return_payload"] = op_ret_text
                        addr = "OP_RETURN (Veritas Payload)"
                    else:
                        addr = out_script.address()
                except Exception:
                    pass

                is_change = False
                unverified_change = False
                # Klasyfikuj jako change WYŁĄCZNIE gdy ścieżka ma gałąź wewnętrzną /1/...
                # ORAZ master_fingerprint zgadza się z expected_master_fingerprint.
                if not is_op_return and idx < len(tx.outputs):
                    internal_fps = []
                    for der in _iter_output_derivations(tx.outputs[idx]):
                        path = getattr(der, "derivation", None)
                        if path and len(path) >= 5 and path[-2] == 1:
                            der_fp = _normalize_master_fingerprint(getattr(der, "fingerprint", None))
                            internal_fps.append(der_fp)
                            if expected_fp_bytes is not None and der_fp == expected_fp_bytes:
                                is_change = True
                                analysis["change_address"] = addr

                    if internal_fps and not is_change:
                        unverified_change = True
                        seen_fps = ", ".join(fp.hex() if fp else "brak" for fp in internal_fps)
                        if expected_fp_bytes is not None:
                            analysis["warnings"].append(
                                f"⚠️ UWAGA (change-spoofing): Wyjście #{idx} ({addr}) deklaruje ścieżkę /1/..., "
                                f"ale master_fingerprint ({seen_fps}) ≠ oczekiwany ({expected_fp_bytes.hex()}) — "
                                f"traktowane zachowawczo jako ODBIORCA!"
                            )
                        else:
                            analysis["warnings"].append(
                                f"⚠️ Niezweryfikowany change na wyjściu #{idx} ({addr}, fingerprint {seen_fps}): "
                                f"brak expected_master_fingerprint — traktowane zachowawczo jako ODBIORCA."
                            )

                analysis["outputs"].append({
                    "index": idx,
                    "amount_sat": out_sat,
                    "address": addr,
                    "is_op_return": is_op_return,
                    "is_change": is_change,
                    "unverified_change": unverified_change,
                    "op_return_payload": op_ret_text if is_op_return else None,
                    "op_return_hex": op_ret_hex if is_op_return else "",
                })

            analysis["outputs_total_sat"] = out_sum

            if has_coinbase_input:
                analysis["parse_ok"] = False
            elif not all_inputs_valued:
                analysis["warnings"].append(
                    "Brak wartości UTXO na wszystkich wejściach — odmowa podpisu do czasu kompletnego PSBT."
                )
                analysis["parse_ok"] = False
            elif in_sum <= 0:
                analysis["warnings"].append(
                    "Suma wartości wejść wynosi 0 sat — odmowa podpisu do czasu kompletnego PSBT."
                )
                analysis["parse_ok"] = False
            elif in_sum < out_sum:
                deficit = out_sum - in_sum
                analysis["underfunded"] = True
                analysis["deficit_sat"] = deficit
                analysis["fee_sat"] = 0
                analysis["fee_btc"] = 0.0
                analysis["fee_rate_sat_vb"] = 0.0
                analysis["warnings"].append(
                    f"⚠️ BŁĄD (niedofinansowane PSBT): suma wejść ({in_sum} sat) < suma wyjść ({out_sum} sat), "
                    f"deficyt {deficit} sat — odmowa podpisu."
                )
                analysis["parse_ok"] = False
            else:
                fee = in_sum - out_sum
                analysis["fee_sat"] = fee
                analysis["fee_btc"] = fee / 100_000_000.0
                vsize = max(110, len(tx.inputs) * 68 + len(tx.tx.vout) * 31 + 10)
                analysis["estimated_vsize"] = vsize
                analysis["fee_rate_sat_vb"] = round(fee / max(1, vsize), 2)
                analysis["parse_ok"] = True

            analysis["recipients"] = [
                {"address": o["address"], "value_sats": o["amount_sat"]}
                for o in analysis["outputs"] if not o.get("is_change") and not o.get("is_op_return")
            ]
            analysis["change_outputs"] = [
                {"address": o["address"], "value_sats": o["amount_sat"]}
                for o in analysis["outputs"] if o.get("is_change")
            ]
            analysis["unverified_change_outputs"] = [
                {"address": o["address"], "value_sats": o["amount_sat"]}
                for o in analysis["outputs"] if o.get("unverified_change")
            ]
            analysis["op_return_payloads"] = [
                {"payload_text": o.get("op_return_payload"), "payload_hex": o.get("op_return_hex", "")}
                for o in analysis["outputs"] if o.get("is_op_return")
            ]

        except Exception as embit_err:
            logging.debug(f"[HWI Inspector] embit parse fallback: {embit_err}")
            analysis["parse_ok"] = False

        # Aliasy dla GUI (historyczne nazwy pól)
        analysis["fee_sats"] = analysis["fee_sat"]
        analysis["feerate_sat_vb"] = analysis["fee_rate_sat_vb"]
        analysis["total_input_sats"] = analysis["inputs_total_sat"]
        analysis["total_output_sats"] = analysis["outputs_total_sat"]

        # 2. Heurystyka ostrzeżeń
        if analysis["fee_sat"] > 100_000:
            analysis["warnings"].append(f"⚠️ UWAGA: Bardzo wysoka opłata transakcyjna: {analysis['fee_sat']} sat!")
        if analysis["inputs_total_sat"] > 0 and analysis["fee_sat"] > analysis["inputs_total_sat"] * 0.3:
            analysis["warnings"].append("⚠️ UWAGA: Opłata sieciowa przekracza 30% wartości środków!")
        if not analysis["change_address"] and analysis["outputs_count"] > 1:
            analysis["warnings"].append("ℹ️ Brak jawnie zweryfikowanego adresu zwrotu reszty (change).")

    except Exception as e:
        logging.error(f"[HWI Inspector] Błąd inspekcji transakcji PSBT: {e}")
        analysis["warnings"].append(f"Nie udało się w pełni sparsować PSBT: {e}")

    return analysis
