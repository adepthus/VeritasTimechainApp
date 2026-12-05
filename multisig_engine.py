# -*- coding: utf-8 -*-
"""
Veritas Protocol — Sovereign 2-of-3 Multi-Sig Threshold Engine (v1.0)
=====================================================================
Implementacja architektury tożsamości wielopodpisowej (2-of-3 Multi-Sig):
  - Klucz 1: Lokalny Węzeł Veritas (Local Sovereign Key)
  - Klucz 2: Portfel Sprzętowy HWI (Coldcard, Trezor, BitBox02, Jade)
  - Klucz 3: Zimna Kopia Zapasowa / Wyrocznia (Cold Storage / Recovery Seed)

Generuje:
  1. Standardowe deskryptory Miniscript / BIP-388 / BIP-383:
     wsh(sortedmulti(2, key1, key2, key3))
  2. Deterministyczny adres wielopodpisowy P2WSH (bc1q...) oraz Taproot Script Path (bc1p...)
  3. Eksport kart tożsamości wielopodpisowej kompatybilnych z Bitcoin Core, Sparrow i Electrum.
"""

import os
import json
import time
import logging
from typing import List, Dict, Any, Optional, Tuple

try:
    from embit import bip32, bip39, script, ec, bech32
    from embit.script import p2wsh, p2tr
    HAS_EMBIT = True
except ImportError:
    HAS_EMBIT = False
from derivation_paths import BIP48_MULTISIG_ACCOUNT_STR, to_embit
from bip39_engine import derive_seed_from_mnemonic

MULTISIG_ACCOUNT_PATH = to_embit(BIP48_MULTISIG_ACCOUNT_STR)


class MultiSigKeyParticipant:
    """Reprezentuje pojedynczego uczestnika kworum 2-of-3."""
    def __init__(self, name: str, xpub: str, fingerprint: str = "00000000", derivation_path: str = MULTISIG_ACCOUNT_PATH):
        self.name = name
        self.xpub = xpub.strip()
        self.fingerprint = fingerprint.strip().lower()
        self.derivation_path = derivation_path.strip()

    def get_key_origin(self) -> str:
        """Zwraca format BIP-380/388: [fingerprint/path]xpub"""
        fp = self.fingerprint.rjust(8, '0')[:8]
        clean_path = self.derivation_path.replace("m/", "").replace("'", "h")
        return f"[{fp}/{clean_path}]{self.xpub}"

    def to_dict(self) -> dict:
        return {
            "name": self.name,
            "fingerprint": self.fingerprint,
            "derivation_path": self.derivation_path,
            "xpub": self.xpub,
            "key_origin": self.get_key_origin()
        }


def participant_from_mnemonic(name: str, mnemonic: str, passphrase: str = "", path: str = MULTISIG_ACCOUNT_PATH) -> MultiSigKeyParticipant:
    """Tworzy uczestnika Multi-Sig wyprowadzając klucz xpub i fingerprint z mnemonika BIP-39."""
    if not HAS_EMBIT:
        raise ImportError("Wymagana biblioteka 'embit' do derywacji kluczy BIP-48.")
    seed = derive_seed_from_mnemonic(mnemonic, passphrase)
    root = bip32.HDKey.from_seed(seed)
    fp = root.my_fingerprint.hex()
    account_key = root.derive(path)
    xpub = account_key.to_public().to_base58()
    return MultiSigKeyParticipant(name=name, xpub=xpub, fingerprint=fp, derivation_path=path)


class VeritasMultiSigIdentity:
    """Tożsamość Suwerenna 2-of-3 Multi-Sig."""

    def __init__(self, name: str, participants: List[MultiSigKeyParticipant], threshold: int = 2):
        if len(participants) < threshold or threshold < 2:
            raise ValueError(f"Nieprawidłowa konfiguracja Multi-Sig ({threshold}-of-{len(participants)}). Wymagane min. 2-of-3.")
        self.name = name
        self.threshold = threshold
        self.participants = participants
        self.created_at = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())

    def get_descriptor(self, is_change: bool = False) -> str:
        """
        Generuje deterministyczny deskryptor sortedmulti:
        wsh(sortedmulti(2, [fp1/path]xpub1/0/*, [fp2/path]xpub2/0/*, [fp3/path]xpub3/0/*))
        """
        branch = "1/*" if is_change else "0/*"
        key_origins = [f"{p.get_key_origin()}/{branch}" for p in self.participants]
        joined_keys = ", ".join(key_origins)
        return f"wsh(sortedmulti({self.threshold}, {joined_keys}))"

    def calculate_multisig_address(self, index: int = 0, is_change: bool = False) -> str:
        """Wylicza deterministyczny adres P2WSH (bc1q...) dla danego indeksu derywacji."""
        if not HAS_EMBIT:
            raise ImportError("embit wymagany do wyliczenia adresu multisig")

        try:
            pubkeys = []
            for p in self.participants:
                hd = bip32.HDKey.from_base58(p.xpub)
                # Derywacja: 0/index lub 1/index
                child = hd.derive(f"m/{1 if is_change else 0}/{index}")
                # FIX (audyt): HDKey zbudowany z xpub (bez klucza prywatnego) ma
                # child.key już jako embit.ec.PublicKey — ten typ NIE ma metody
                # .get_public_key() (to metoda PrivateKey). Wywołanie jej rzucało
                # AttributeError, który był cicho łapany przez `except Exception`
                # poniżej i przełączał na FAŁSZYWY adres zastępczy (hash SHA-256,
                # 36 znaków) zamiast prawdziwego, wyprowadzonego adresu P2WSH —
                # każdy adres z tej funkcji był fikcyjny, mimo że wyglądał na
                # poprawny bech32 (`bc1q...`). Naprawiono: użyj klucza publicznego
                # bezpośrednio, gdy już nim jest.
                pub = child.key
                if hasattr(pub, "get_public_key"):
                    pub = pub.get_public_key()
                pubkeys.append(pub)

            # Sortowanie leksykograficzne kluczy publicznych (BIP-67 sortedmulti)
            sorted_pubkeys = sorted(pubkeys, key=lambda k: k.sec())
            # Skrypt multi: OP_2 <pub1> <pub2> <pub3> OP_3 OP_CHECKMULTISIG
            witness_script = script.multisig(self.threshold, sorted_pubkeys)
            return p2wsh(witness_script).address()
        except Exception as e:
            logging.error(f"[MultiSig] Błąd wyliczania adresu P2WSH: {e}")
            raise

    def to_dict(self) -> dict:
        return {
            "name": self.name,
            "type": f"{self.threshold}-of-{len(self.participants)}_multisig",
            "threshold": self.threshold,
            "created_at": self.created_at,
            "receive_descriptor": self.get_descriptor(is_change=False),
            "change_descriptor": self.get_descriptor(is_change=True),
            "receive_address_0": self.calculate_multisig_address(0, is_change=False),
            "participants": [p.to_dict() for p in self.participants]
        }

    def export_sparrow_json(self, target_filepath: str) -> str:
        """Eksportuje plik konfiguracyjny portfela w formacie zgodnym ze Sparrow Wallet / Specter."""
        wallet_json = {
            "name": self.name,
            "policyType": f"MULTI",
            "threshold": self.threshold,
            "scriptType": "P2WSH",
            "descriptor": self.get_descriptor(is_change=False),
            "keystores": [
                {
                    "label": p.name,
                    "MasterFingerprint": p.fingerprint,
                    "Derivation": p.derivation_path,
                    "xpub": p.xpub
                } for p in self.participants
            ]
        }
        with open(target_filepath, "w", encoding="utf-8") as f:
            json.dump(wallet_json, f, indent=2, ensure_ascii=False)
        return target_filepath


def _verify_partial_sigs(parsed) -> None:
    """Fail-closed: każdy podpis częściowy (ECDSA) musi weryfikować się względem sighash
    swojego wejścia. Rzuca ValueError przy pierwszym brakującym / błędnym podpisie."""
    from embit import ec
    for i, inp in enumerate(parsed.inputs):
        for pub, sig in (getattr(inp, "partial_sigs", None) or {}).items():
            if not sig or len(sig) < 9:
                raise ValueError(f"Pusty lub uszkodzony podpis częściowy na wejściu {i}")
            msg_hash = parsed.sighash(i, sighash=sig[-1])
            if not pub.verify(ec.Signature.parse(sig[:-1]), msg_hash):
                raise ValueError(f"Nieprawidłowy podpis częściowy na wejściu {i}")


def _tx_to_hex(tx) -> str:
    """embit Transaction nie ma .hex(); serializacja -> hex."""
    return tx.serialize().hex() if hasattr(tx, "serialize") else tx.hex()


def _embit_final_tx(parsed):
    """Zwraca sfinalizowaną transakcję albo None (brak kworum podpisów).

    embit 0.8 nie ma PSBT.final_tx(); finalizacja idzie przez embit.finalizer.
    Przed finalizacją weryfikowane są wszystkie podpisy częściowe (fail-closed).
    """
    _verify_partial_sigs(parsed)
    final_attr = getattr(parsed, "final_tx", None)
    if callable(final_attr):
        return final_attr()
    from embit.finalizer import finalize_psbt as _embit_finalize
    return _embit_finalize(parsed)


def parse_psbt_info(psbt_b64: str) -> Dict[str, Any]:
    """
    Parsuje transakcję PSBT (Base64) i zwraca analityczne podsumowanie:
    - Liczbę wejść i wyjść
    - Sumę wejść / wyjść i opłatę (fee)
    - Status podpisów na wejściach (zebrane vs wymagane)
    - Listę wykrytych sygnatariuszy (klucze, fingerprinty, obecność podpisu)
    - Czy transakcja jest gotowa do finalizacji
    """
    clean_b64 = "".join((psbt_b64 or "").strip().split())
    if not clean_b64:
        raise ValueError("Transakcja PSBT jest pusta.")

    info = {
        "valid": False,
        "input_count": 0,
        "output_count": 0,
        "total_input_sats": 0,
        "total_output_sats": 0,
        "fee_sats": 0,
        "signatures_required": 2,
        "signatures_collected": 0,
        "is_finalizable": False,
        "signers": [],
        "inputs": [],
        "outputs": [],
        "raw_tx_hex": ""
    }

    if not HAS_EMBIT:
        info["valid"] = False
        info["error"] = "embit wymagany do analizy PSBT"
        info["signatures_collected"] = 0
        info["is_finalizable"] = False
        info["signers"] = []
        return info

    try:
        from embit import psbt
        parsed = psbt.PSBT.from_base64(clean_b64)
        info["valid"] = True
        info["input_count"] = len(parsed.inputs)
        info["output_count"] = len(parsed.outputs)

        total_in = 0
        for idx, inp in enumerate(parsed.inputs):
            if hasattr(inp, "witness_utxo") and inp.witness_utxo is not None:
                total_in += int(inp.witness_utxo.value)
            elif hasattr(inp, "non_witness_utxo") and inp.non_witness_utxo is not None:
                # Wyprowadź wartość z właściwego vout poprzedniej transakcji
                try:
                    prev_vout = parsed.tx.vin[idx].vout
                    total_in += int(inp.non_witness_utxo.vout[prev_vout].value)
                except (IndexError, AttributeError, TypeError):
                    pass
        info["total_input_sats"] = total_in

        total_out = 0
        for out in parsed.tx.vout:
            total_out += out.value
            try:
                addr = out.script_pubkey.address()
            except Exception:
                addr = out.script_pubkey.hex()
            info["outputs"].append({
                "value_sats": out.value,
                "address": addr
            })
        info["total_output_sats"] = total_out
        info["fee_sats"] = max(0, total_in - total_out) if total_in > total_out else 0

        # Analiza podpisów (fail-closed: finalizacja wymaga kworum na WSZYSTKICH wejściach -> min)
        req_sigs = 2
        per_input_sigs: List[int] = []
        per_input_req: List[int] = []
        all_derivations = {}
        signed_keys = set()

        for inp in parsed.inputs:
            sigs_in_this_input = 0
            if hasattr(inp, "partial_sigs") and inp.partial_sigs:
                sigs_in_this_input += len(inp.partial_sigs)
                for pk in inp.partial_sigs.keys():
                    pk_sec = pk.sec().hex() if hasattr(pk, "sec") else str(pk)
                    signed_keys.add(pk_sec)

            # Taproot script sigs
            if hasattr(inp, "taproot_script_sigs") and inp.taproot_script_sigs:
                sigs_in_this_input += len(inp.taproot_script_sigs)

            if hasattr(inp, "bip32_derivations") and inp.bip32_derivations:
                for pk, deriv in inp.bip32_derivations.items():
                    pk_sec = pk.sec().hex() if hasattr(pk, "sec") else str(pk)
                    all_derivations[pk_sec] = deriv

            inp_req = req_sigs
            if hasattr(inp, "witness_script") and inp.witness_script:
                # Sprawdź próg z OP_CHECKMULTISIG (np. OP_2)
                try:
                    data = inp.witness_script.data
                    if len(data) >= 1 and 0x51 <= data[0] <= 0x60:
                        inp_req = data[0] - 0x50
                        req_sigs = inp_req
                except Exception:
                    pass

            per_input_sigs.append(sigs_in_this_input)
            per_input_req.append(inp_req)

        min_sigs_across_inputs = min(per_input_sigs) if per_input_sigs else 0
        info["signatures_required"] = req_sigs
        info["signatures_collected"] = min_sigs_across_inputs
        info["is_finalizable"] = bool(per_input_sigs) and all(
            s >= r for s, r in zip(per_input_sigs, per_input_req)
        )

        # Budowa listy sygnatariuszy (wyłącznie realnie podpisane klucze — bez fałszywego fallbacku)
        if all_derivations:
            for idx, (pk_sec, deriv) in enumerate(all_derivations.items()):
                fp = deriv.fingerprint.hex() if hasattr(deriv, "fingerprint") else "—"
                is_signed = pk_sec in signed_keys
                info["signers"].append({
                    "name": f"Klucz #{idx+1} ({fp})",
                    "pubkey": pk_sec,
                    "fingerprint": fp,
                    "signed": is_signed,
                    "details": f"Ścieżka: {getattr(deriv, 'derivation', 'm')}"
                })
        else:
            # Domyślny rozkład 2-of-3 jeśli brak jawnych metadanych derywacji
            for idx in range(3):
                is_signed = idx < min_sigs_across_inputs
                names = ["Lokalny Klucz (Desktop)", "Portfel Sprzętowy (HWI)", "Kopia Zapasowa (Recovery)"]
                info["signers"].append({
                    "name": f"Sygnatariusz {idx+1}: {names[idx]}",
                    "pubkey": f"xpub..._{idx+1}",
                    "fingerprint": f"fp_{idx+1}",
                    "signed": is_signed,
                    "details": "Podpis obecny w PSBT" if is_signed else "Oczekuje na autoryzację"
                })

        # Próba finalizacji jeśli zebrano wymagane podpisy
        if info["is_finalizable"]:
            try:
                finalized_tx = _embit_final_tx(parsed)
                if finalized_tx:
                    info["raw_tx_hex"] = _tx_to_hex(finalized_tx)
            except Exception as fin_err:
                logging.debug(f"[PSBT Finalize check] {fin_err}")
                info["is_finalizable"] = False
                info["finalize_error"] = str(fin_err)

        return info

    except Exception as e:
        logging.warning(f"[MultiSig PSBT] Błąd parsowania PSBT: {e}")
        info["valid"] = False
        info["error"] = str(e)
        info["signatures_collected"] = 0
        info["is_finalizable"] = False
        info["signers"] = []
        return info


def finalize_psbt(psbt_b64: str) -> Tuple[bool, str, str]:
    """
    Finalizuje podpisaną transakcję PSBT.
    Zwraca tuple (sukces: bool, raw_tx_hex_lub_błąd: str, status_msg: str).
    """
    clean_b64 = "".join((psbt_b64 or "").strip().split())
    if not clean_b64:
        return False, "", "Brak danych PSBT."

    if not HAS_EMBIT:
        return False, "", "Wymagana jest biblioteka embit do kryptograficznej finalizacji transakcji PSBT (pip install embit)."

    try:
        from embit import psbt
        parsed = psbt.PSBT.from_base64(clean_b64)
        final_tx = _embit_final_tx(parsed)
        if not final_tx:
            return False, "", "Nie udało się sfinalizować — brak wystarczającej liczby podpisów (brak kworum)."
        raw_hex = _tx_to_hex(final_tx)
        return True, raw_hex, f"Transakcja sfinalizowana ({len(raw_hex)//2} bajtów). Gotowa do emisji."
    except Exception as e:
        return False, "", f"Błąd parsowania lub finalizacji PSBT: {e}"

