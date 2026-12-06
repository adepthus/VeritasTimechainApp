# -*- coding: utf-8 -*-
"""
Veritas Notary Desktop — Air-Gap Sequential Chunked QR PSBT Subsystem
=====================================================================
License: Apache-2.0 (see LICENSE and NOTICE).

Dzieli i rekonstruuje transakcje PSBT (base64) w sekwencyjnym formacie
ramek QR (`p<idx>of<total> <chunk>`) wraz z generowaniem obrazów QR (PIL / QPixmap).

UWAGA (uczciwy zakres implementacji):
  - Moduł implementuje sekwencyjne ramki tekstowe `p{i}of{N}` (statyczne/animowane QR).
  - Pełny standard BC-UR (CBOR + kody fontannowe Luby Transform) oraz skaner kamery
    pozostają na roadmapie i NIE są zaimplementowane w tym pliku.
"""

import re
import math
import logging
from typing import List, Dict, Any, Optional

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
