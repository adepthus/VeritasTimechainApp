# -*- coding: utf-8 -*-
"""
Veritas Notary Desktop — Air-Gap Sequential Chunked QR PSBT Subsystem
=====================================================================
License: Apache-2.0 (see LICENSE and NOTICE).

Dzieli i rekonstruuje transakcje PSBT (base64) w sekwencyjnym formacie
ramek QR (`p<idx>of<total> <chunk>`) wraz z generowaniem obrazów QR (PIL / QPixmap).

UWAGA (uczciwy zakres implementacji):
  - Moduł implementuje sekwencyjne ramki tekstowe `p{i}of{N}` (statyczne/animowane QR),
    stanowy kolektor fail-closed (`AirGapQRFrameCollector`), klasyfikator ładunków
    Veritas (`classify_veritas_qr_payload`) oraz opcjonalny skaner kamery/obrazu
    (`CameraQRScanner` / `decode_qr_from_image_file` oparty o opcjonalne `cv2`).
  - Pełny standard BC-UR (CBOR + kody fontannowe Luby Transform) pozostaje na roadmapie
    i NIE jest zaimplementowany w tym pliku.
"""

import re
import math
import logging
from urllib.parse import parse_qs, urlparse
from typing import Callable, List, Dict, Any, Optional, Tuple

try:
    import qrcode
    from qrcode.image.pil import PilImage
    HAS_QRCODE = True
except ImportError:
    HAS_QRCODE = False
    qrcode = None


class AirGapQRCodec:
    """Koder i dekoder transakcji PSBT dla komunikacji Air-Gap QR."""

    DEFAULT_CHUNK_SIZE = 200  # Bezpieczna liczba znaków na jedną klatkę QR

    @classmethod
    def encode_psbt_to_qr_frames(cls, psbt_b64: str, chunk_size: int = DEFAULT_CHUNK_SIZE) -> List[str]:
        """
        Dzieli łańcuch PSBT na sekwencję klatek QR.
        Dla krótkich PSBT: pojedyncza ramka.
        Dla dłuższych: ramki sekwencyjne w formacie 'p<idx>of<total> <data>'.
        """
        clean_psbt = psbt_b64.strip()
        if not clean_psbt:
            raise ValueError("PSBT jest pusty!")

        if len(clean_psbt) <= chunk_size:
            return [clean_psbt]

        total_frames = math.ceil(len(clean_psbt) / chunk_size)
        frames = []
        for i in range(total_frames):
            chunk = clean_psbt[i * chunk_size : (i + 1) * chunk_size]
            frame_header = f"p{i + 1}of{total_frames} "
            frames.append(f"{frame_header}{chunk}")
        return frames

    @classmethod
    def decode_qr_frames_to_psbt(cls, frames: List[str]) -> str:
        """
        Rekonstruuje pełną transakcję PSBT z listy klatek QR.
        Obsługuje zarówno pojedyncze klatki, jak i wieloczęściowe ramki 'p1ofN'.
        """
        if not frames:
            raise ValueError("Brak klatek QR do dekodowania!")

        # Jeśli przekazano pojedynczą klatkę bez nagłówka chunked
        if len(frames) == 1 and not re.match(r"^p\d+of\d+\s+", frames[0]):
            return frames[0].strip()

        collected_chunks: Dict[int, str] = {}
        expected_total = None

        for frame in frames:
            match = re.match(r"^p(\d+)of(\d+)\s+(.+)$", frame.strip(), re.DOTALL)
            if match:
                idx = int(match.group(1))
                total = int(match.group(2))
                data = match.group(3)
                if expected_total is None:
                    expected_total = total
                elif expected_total != total:
                    raise ValueError(f"Niespójna liczba oczekiwanych ramek ({expected_total} vs {total})")
                collected_chunks[idx] = data
            else:
                # Nieznany format — jeśli to jedyna ramka, potraktuj jako całość
                if len(frames) == 1:
                    return frame.strip()

        if expected_total is None:
            return "".join(frames).strip()

        if len(collected_chunks) < expected_total:
            missing = set(range(1, expected_total + 1)) - set(collected_chunks.keys())
            raise ValueError(f"Niekompletna transakcja QR! Brakuje ramek: {sorted(missing)} (zebrano {len(collected_chunks)}/{expected_total})")

        # Złożenie w prawidłowej kolejności
        ordered_parts = [collected_chunks[i] for i in range(1, expected_total + 1)]
        return "".join(ordered_parts).strip()


def generate_qr_image_pil(data: str, box_size: int = 8, border: int = 2):
    """Generuje obiekt PIL Image z kodem QR."""
    if not HAS_QRCODE:
        raise ImportError("Biblioteka 'qrcode' jest wymagana do generowania kodów QR. Zainstaluj: pip install qrcode")
    
    qr = qrcode.QRCode(
        version=None,
        error_correction=qrcode.constants.ERROR_CORRECT_M,
        box_size=box_size,
        border=border
    )
    qr.add_data(data)
    qr.make(fit=True)
    return qr.make_image(fill_color="black", back_color="white")


def generate_qr_pixmap(data: str, size: int = 280):
    """
    Generuje QPixmap z kodem QR do bezpośredniego wyświetlenia w Qt QLabel.
    Zwraca QPixmap lub None w przypadku błędu.
    """
    try:
        from PyQt5.QtGui import QPixmap, QImage
        import io
        img = generate_qr_image_pil(data)
        buffer = io.BytesIO()
        img.save(buffer, format="PNG")
        buffer.seek(0)
        
        qimg = QImage.fromData(buffer.getvalue())
        pix = QPixmap.fromImage(qimg)
        return pix.scaled(size, size)
    except Exception as e:
        logging.error(f"[AirGap QR] Błąd generowania QPixmap: {e}")
        return None


# ── Fail-Closed Multi-Frame Collector, Payload Classifier & Camera Scanner ───

_MAX_QR_FRAMES = 256
_FRAME_HEADER_RE = re.compile(r"^p(\d+)of(\d+)\s+(.+)$", re.DOTALL)
_HEX64_RE = re.compile(r"^[0-9a-fA-F]{64}$")
_SHA256_PIN_RE = re.compile(r"^sha256:[0-9a-fA-F]{64}$", re.IGNORECASE)
_ML_DSA_87_B64_LEN = 3456
_B64_CHARS_RE = re.compile(r"^[A-Za-z0-9+/=]+$")


class AirGapQRFrameCollector:
    """Stanowy, fail-closed akumulator ramek QR (`p<idx>of<total> <chunk>` lub pojedyncza ramka)."""

    def __init__(self, *, max_frames: int = _MAX_QR_FRAMES) -> None:
        if max_frames < 1 or max_frames > 1024:
            raise ValueError("max_frames musi należeć do zakresu [1, 1024].")
        self.max_frames = int(max_frames)
        self._expected_total: Optional[int] = None
        self._chunks: Dict[int, str] = {}
        self._single_payload: Optional[str] = None

    def reset(self) -> None:
        self._expected_total = None
        self._chunks.clear()
        self._single_payload = None

    @property
    def is_complete(self) -> bool:
        if self._single_payload is not None:
            return True
        return (
            self._expected_total is not None
            and len(self._chunks) == self._expected_total
        )

    @property
    def expected_total(self) -> Optional[int]:
        if self._single_payload is not None:
            return 1
        return self._expected_total

    @property
    def collected_count(self) -> int:
        if self._single_payload is not None:
            return 1
        return len(self._chunks)

    def missing_indices(self) -> List[int]:
        if self._single_payload is not None or self._expected_total is None:
            return []
        return [i for i in range(1, self._expected_total + 1) if i not in self._chunks]

    def payload(self) -> Optional[str]:
        if not self.is_complete:
            return None
        if self._single_payload is not None:
            return self._single_payload
        assert self._expected_total is not None
        return "".join(self._chunks[i] for i in range(1, self._expected_total + 1)).strip()

    def add_frame(self, raw_frame: str) -> Dict[str, Any]:
        """Dodaje zdekodowaną klatkę QR i zwraca stan postępu; odrzuca konflikty fail-closed."""
        if not isinstance(raw_frame, str) or not raw_frame.strip():
            raise ValueError("Pusta ramka QR.")
        clean = raw_frame.strip()

        match = _FRAME_HEADER_RE.match(clean)
        if not match:
            if self._expected_total is not None:
                raise ValueError(
                    "Otrzymano pojedynczą ramkę bez nagłówka p<idx>of<total> w trakcie składania sesji wieloramkowej."
                )
            if self._single_payload is not None and self._single_payload != clean:
                raise ValueError("Konflikt ładunku w pojedynczej ramce QR.")
            self._single_payload = clean
            return {
                "complete": True,
                "collected": 1,
                "total": 1,
                "missing": [],
                "payload": clean,
                "duplicate": False,
            }

        if self._single_payload is not None:
            raise ValueError("Konflikt: kolektor zawiera już kompletną pojedynczą ramkę QR.")

        idx = int(match.group(1))
        total = int(match.group(2))
        data = match.group(3)
        if total < 1 or total > self.max_frames:
            raise ValueError(f"Nieprawidłowa liczba ramek total={total} (dozwolone 1..{self.max_frames}).")
        if idx < 1 or idx > total:
            raise ValueError(f"Indeks ramki poza zakresem: {idx}/{total}.")
        if self._expected_total is None:
            self._expected_total = total
        elif self._expected_total != total:
            raise ValueError(
                f"Niespójna liczba oczekiwanych ramek ({self._expected_total} vs {total})."
            )

        duplicate = False
        if idx in self._chunks:
            if self._chunks[idx] != data:
                raise ValueError(f"Konflikt zawartości dla ramki p{idx}of{total} — odrzucono fail-closed.")
            duplicate = True
        else:
            self._chunks[idx] = data

        complete = len(self._chunks) == self._expected_total
        return {
            "complete": complete,
            "collected": len(self._chunks),
            "total": self._expected_total,
            "missing": self.missing_indices(),
            "payload": self.payload() if complete else None,
            "duplicate": duplicate,
        }


def _norm_pqc_pin(value: Any) -> Optional[str]:
    if not isinstance(value, str):
        return None
    s = value.strip()
    if not s:
        return None
    if _HEX64_RE.fullmatch(s):
        return s.lower()
    if _SHA256_PIN_RE.fullmatch(s):
        return "sha256:" + s.split(":", 1)[1].lower()
    return s


def _strict_parse_json_obj(text: str) -> Optional[Dict[str, Any]]:
    try:
        from _veritas_lite_bridge import ensure_veritas_lite

        ensure_veritas_lite()
        from veritas_lite._json_strict import strict_json_loads

        parsed = strict_json_loads(text)
    except Exception:
        return None
    return parsed if isinstance(parsed, dict) else None


def classify_veritas_qr_payload(raw_payload: str) -> Dict[str, Any]:
    """Klasyfikuje zdekodowany tekst QR pod kątem przepływów Veritas (PSBT, pin, receipt, URI)."""
    text = str(raw_payload or "").strip()
    if not text:
        return {"kind": "empty", "raw": ""}

    # 1. Air-Gap PSBT (base64 zaczynający się od magicznych bajtów 'psbt\\xff' -> 'cHNidP') lub BC-UR
    if text.startswith("cHNidP") or text.lower().startswith("ur:crypto-psbt/"):
        return {
            "kind": "psbt",
            "psbt": text,
            "raw": text,
        }

    # 2. Kompaktowy pin PQC (`sha256:<64-hex>`) lub pełny Base64 ML-DSA-87 (3456 znaków)
    if _SHA256_PIN_RE.fullmatch(text):
        return {
            "kind": "pqc_pin",
            "expected_pqc_pubkey": _norm_pqc_pin(text),
            "raw": text,
        }
    if len(text) == _ML_DSA_87_B64_LEN and _B64_CHARS_RE.fullmatch(text):
        return {
            "kind": "pqc_pin",
            "expected_pqc_pubkey": text,
            "raw": text,
        }

    # 3. Klucz 64-hex (BIP-340 x-only lub SLH-DSA-SHA2-128s)
    if _HEX64_RE.fullmatch(text):
        return {
            "kind": "hex64_key",
            "hex64": text.lower(),
            "raw": text,
        }

    # 4. URI `veritas://...`
    if text.lower().startswith("veritas://"):
        parsed = urlparse(text)
        qs = parse_qs(parsed.query, keep_blank_values=False)
        fields: Dict[str, Any] = {}
        for key in (
            "bundle_digest",
            "seal_id",
            "content_sha256",
            "expected_pubkey",
            "pubkey",
            "expected_pqc_pubkey",
            "pqc_pubkey",
            "expected_verifier_pubkey",
            "expected_verifier_pqc_pubkey",
        ):
            vals = qs.get(key)
            if vals:
                fields[key] = vals[0] if len(vals) == 1 else vals
        if "pubkey" in fields and "expected_pubkey" not in fields:
            fields["expected_pubkey"] = fields["pubkey"]
        if "pqc_pubkey" in fields and "expected_pqc_pubkey" not in fields:
            fields["expected_pqc_pubkey"] = fields["pqc_pubkey"]
        if isinstance(fields.get("expected_pubkey"), str) and _HEX64_RE.fullmatch(fields["expected_pubkey"].strip()):
            fields["expected_pubkey"] = fields["expected_pubkey"].strip().lower()
        if isinstance(fields.get("expected_pqc_pubkey"), str):
            fields["expected_pqc_pubkey"] = _norm_pqc_pin(fields["expected_pqc_pubkey"])
        return {
            "kind": "veritas_uri",
            "action": parsed.netloc or parsed.path.lstrip("/"),
            "fields": fields,
            "raw": text,
        }

    # 5. JSON (receipt / pin / fragment bundle'a) — wyłącznie przez ścisły parser veritas_lite
    if text.startswith("{") and text.endswith("}"):
        obj = _strict_parse_json_obj(text)
        if obj is not None:
            known_keys = {
                "bundle_digest",
                "seal_id",
                "content_sha256",
                "pubkey_xonly",
                "taproot_xonly",
                "expected_pubkey",
                "pqc_pubkey",
                "expected_pqc_pubkey",
                "pqc_pubkey_fingerprint",
                "expected_verifier_pubkeys",
                "expected_verifier_pqc_pubkeys",
            }
            if any(k in obj for k in known_keys):
                out_fields: Dict[str, Any] = {}
                for k in ("bundle_digest", "seal_id", "content_sha256"):
                    if isinstance(obj.get(k), str) and obj[k].strip():
                        out_fields[k] = obj[k].strip()
                pub_raw = obj.get("expected_pubkey") or obj.get("pubkey_xonly") or obj.get("taproot_xonly")
                if isinstance(pub_raw, str) and _HEX64_RE.fullmatch(pub_raw.strip()):
                    out_fields["expected_pubkey"] = pub_raw.strip().lower()
                pqc_raw = (
                    obj.get("expected_pqc_pubkey")
                    or obj.get("pqc_pubkey_fingerprint")
                    or obj.get("pqc_pubkey")
                )
                norm_pqc = _norm_pqc_pin(pqc_raw)
                if norm_pqc:
                    out_fields["expected_pqc_pubkey"] = norm_pqc
                if obj.get("expected_verifier_pubkeys") is not None:
                    out_fields["expected_verifier_pubkeys"] = obj["expected_verifier_pubkeys"]
                if obj.get("expected_verifier_pqc_pubkeys") is not None:
                    out_fields["expected_verifier_pqc_pubkeys"] = obj["expected_verifier_pqc_pubkeys"]
                return {
                    "kind": "veritas_receipt",
                    "fields": out_fields,
                    "raw": text,
                }

    return {"kind": "unknown", "raw": text}


def qr_scanner_available() -> bool:
    """Zwraca True, gdy dostępny jest lokalny dekoder QR oparty o `cv2` + `numpy`."""
    try:
        import cv2  # noqa: F401
        import numpy  # noqa: F401

        return hasattr(cv2, "QRCodeDetector")
    except ImportError:
        return False


def decode_qr_from_bgr_frame(frame_bgr: Any) -> List[str]:
    """Dekoduje wszystkie kody QR z klatki OpenCV BGR (fail-closed, bez wyjątków przy braku kodu)."""
    import cv2

    if frame_bgr is None:
        return []
    detector = cv2.QRCodeDetector()
    found: List[str] = []
    try:
        ok, decoded_info, _points, _straight = detector.detectAndDecodeMulti(frame_bgr)
        if ok and decoded_info is not None:
            for item in decoded_info:
                if isinstance(item, str) and item.strip():
                    found.append(item.strip())
    except Exception:
        pass
    if not found:
        try:
            text, _pts, _straight = detector.detectAndDecode(frame_bgr)
            if isinstance(text, str) and text.strip():
                found.append(text.strip())
        except Exception:
            pass
    return list(dict.fromkeys(found))


def decode_qr_from_image_file(image_path: str) -> List[str]:
    """Dekoduje kody QR z pliku graficznego (PNG/JPG/BMP/WEBP) — obsługuje ścieżki Unicode na Windows."""
    if not qr_scanner_available():
        raise RuntimeError("Dekoder QR wymaga opcjonalnych pakietów opencv-python (`cv2`) oraz `numpy`.")
    import numpy as np
    from PIL import Image

    with Image.open(image_path) as img:
        rgb = img.convert("RGB")
        arr_rgb = np.asarray(rgb, dtype=np.uint8)
    frame_bgr = arr_rgb[:, :, ::-1].copy()
    return decode_qr_from_bgr_frame(frame_bgr)


class CameraQRScanner:
    """Skaner QR z kamery (lub wstrzykniętego źródła klatek do testów) z kolektorem `p{i}of{N}`."""

    def __init__(
        self,
        *,
        camera_index: int = 0,
        frame_provider: Optional[Callable[[], Any]] = None,
        max_frames: int = _MAX_QR_FRAMES,
    ) -> None:
        self.camera_index = int(camera_index)
        self._frame_provider = frame_provider
        self._cap = None
        self.collector = AirGapQRFrameCollector(max_frames=max_frames)

    def open(self) -> None:
        if self._frame_provider is not None:
            return
        if not qr_scanner_available():
            raise RuntimeError(
                "Skaner kamery QR wymaga opcjonalnych pakietów opencv-python (`cv2`) oraz `numpy`."
            )
        import cv2

        cap = cv2.VideoCapture(self.camera_index)
        if not cap or not cap.isOpened():
            if cap is not None:
                cap.release()
            raise RuntimeError(f"Nie można otworzyć kamery (index={self.camera_index}).")
        self._cap = cap

    def close(self) -> None:
        if self._cap is not None:
            try:
                self._cap.release()
            finally:
                self._cap = None

    def __enter__(self) -> "CameraQRScanner":
        self.open()
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        self.close()

    def read_frame(self) -> Any:
        if self._frame_provider is not None:
            return self._frame_provider()
        if self._cap is None:
            raise RuntimeError("Kamera nie została otwarta (wywołaj open()).")
        ok, frame = self._cap.read()
        return frame if ok else None

    def step(self) -> Tuple[Any, Optional[Dict[str, Any]]]:
        """Pobiera jedną klatkę, dekoduje QR i karmi kolektor `AirGapQRFrameCollector`."""
        frame = self.read_frame()
        if frame is None:
            return None, None
        decoded = decode_qr_from_bgr_frame(frame)
        last_status: Optional[Dict[str, Any]] = None
        for payload in decoded:
            last_status = self.collector.add_frame(payload)
            if last_status.get("complete"):
                last_status["classified"] = classify_veritas_qr_payload(last_status["payload"])
                break
        return frame, last_status
