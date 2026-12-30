# -*- coding: utf-8 -*-
"""Live Sealed Camera & External Sensor Capture -> `VERITAS-STREAM-V1`.

License: Apache-2.0 (see LICENSE and NOTICE).

Headless, zero-GUI capture engine that seals live camera frames or external
sensor telemetry (JSONL / Serial COM / IMU / GPS / IoT / lab instruments)
directly into a cryptographically verified `VERITAS-STREAM-V1` stream
(`veritas_lite.stream.VeritasStream`) with:
  - periodic BIP-340 (+ optional hybrid PQC SLH-DSA-SHA2-128s / ML-DSA-87) checkpoints,
  - terminal EOS anti-truncation closure,
  - optional Time-Sandwich lower bound (`anchor_after_block_hash`),
  - optional 0-disk RAM Rolling Ring-Buffer ("dashcam / black-box" mode),
  - optional signed `veritas_ai_bundle_v1` wrapper for CHECK-V1 / Epoch Batching / OTS,
  - explicit Analog Hole epistemic boundary notice.
"""
from __future__ import annotations

import base64
import collections
import datetime
import hashlib
import inspect
import json
import os
import re
import secrets
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Deque, Dict, Iterable, List, Mapping, Optional, Sequence, Tuple

from _veritas_lite_bridge import ensure_veritas_lite

ensure_veritas_lite()

from veritas_lite._json_strict import strict_json_loads  # noqa: E402
from veritas_lite.stream import VeritasStream, verify_stream  # noqa: E402
from veritas_lite.veritas_ai_bundle import (  # noqa: E402
    build_ai_bundle,
    compute_bundle_digest,
    write_ai_bundle,
)

ANALOG_HOLE_NOTICE = (
    "ANALOG_HOLE_NOTICE: Software capture commits camera/sensor bytes only from RAM/driver entry onward. "
    "It proves post-capture integrity, non-truncation (EOS), and optional Time-Sandwich ordering, "
    "NOT physical scene authenticity or absence of virtual-camera/driver spoofing. "
    "Content verifiability state remains UNVERIFIED (dM_verifiability / dM_irreversibility = 0)."
)

VALID_SOURCE_KINDS = frozenset({"camera_frames", "sensor_telemetry", "audio_chunks", "bci_eeg"})
_HEX64_RE = re.compile(r"^[0-9a-fA-F]{64}$")
_MAX_EMBED_FRAME_BYTES = 2 * 1024 * 1024  # 2 MiB safety cap per embedded frame


@dataclass(frozen=True)
class LiveCaptureResult:
    """Verified output of sealing a live camera or sensor telemetry stream."""

    stream_id: str
    source_kind: str
    stream_path: str
    bundle_path: Optional[str]
    bundle_digest: Optional[str]
    chunk_count: int
    checkpoint_count: int
    tree_root: str
    eos_sealed: bool
    verified_ok: bool
    signer_pubkey: str
    pqc_pubkey: Optional[str]
    pqc_alg: Optional[str]
    anchor_after_block_hash: Optional[str]
    ring_buffer_used: bool
    dropped_ring_items: int
    analog_hole_notice: str = ANALOG_HOLE_NOTICE


def _canonical_json_bytes(obj: Any) -> bytes:
    """Serialize `obj` deterministically (RFC 8785 JCS when available on veritas-lite>=1.3.0)."""
    try:
        from veritas_lite._json_strict import jcs_bytes

        return jcs_bytes(obj)
    except ImportError:
        return json.dumps(
            obj,
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=False,
            allow_nan=False,
        ).encode("utf-8")


def _atomic_write_json(path: Path, doc: Mapping[str, Any], *, overwrite: bool = False) -> str:
    out_abs = path.expanduser().resolve()
    if out_abs.exists():
        if out_abs.is_dir():
            raise IsADirectoryError(f"Ścieżka docelowa jest katalogiem: {out_abs}")
        if not overwrite:
            raise FileExistsError(
                f"Plik docelowy już istnieje (wymagane overwrite=True): {out_abs}"
            )
    out_abs.parent.mkdir(parents=True, exist_ok=True)
    raw = (json.dumps(doc, ensure_ascii=False, indent=2, allow_nan=False) + "\n").encode("utf-8")
    tmp = out_abs.parent / f".{out_abs.name}.{secrets.token_hex(8)}.tmp"
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL
    try:
        fd = os.open(str(tmp), flags, 0o644)
        with os.fdopen(fd, "wb") as handle:
            handle.write(raw)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(str(tmp), str(out_abs))
    except Exception:
        try:
            if tmp.exists():
                tmp.unlink()
        except OSError:
            pass
        raise
    return str(out_abs)


def _utc_iso() -> str:
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%fZ")


class LiveSealedCaptureSession:
    """Seals live camera frames or sensor telemetry into a verified `VERITAS-STREAM-V1` stream."""

    def __init__(
        self,
        stream_id: str,
        *,
        source_kind: str = "camera_frames",
        privkey: bytes,
        pqc_privkey: Optional[bytes] = None,
        pqc_pubkey: Optional[str] = None,
        pqc_alg: Optional[str] = None,
        checkpoint_interval: int = 8,
        anchor_after_block_hash: Optional[str] = None,
        ring_buffer_size: Optional[int] = None,
    ) -> None:
        clean_id = str(stream_id or "").strip()
        if not clean_id:
            raise ValueError("stream_id musi być niepustym napisem.")
        if source_kind not in VALID_SOURCE_KINDS:
            raise ValueError(
                f"Nieobsługiwany source_kind={source_kind!r}; dozwolone: {sorted(VALID_SOURCE_KINDS)}"
            )
        if not isinstance(privkey, (bytes, bytearray)) or len(privkey) != 32:
            raise ValueError("privkey musi mieć dokładnie 32 bajty (BIP-340 untweaked m/8374').")
        if checkpoint_interval < 1:
            raise ValueError("checkpoint_interval musi być >= 1.")

        norm_anchor: Optional[str] = None
        if anchor_after_block_hash is not None and str(anchor_after_block_hash).strip():
            raw_anchor = str(anchor_after_block_hash).strip().lower()
            if not _HEX64_RE.fullmatch(raw_anchor):
                raise ValueError("anchor_after_block_hash musi mieć dokładnie 64 znaki hex.")
            norm_anchor = raw_anchor

        if ring_buffer_size is not None and (isinstance(ring_buffer_size, bool) or ring_buffer_size < 1):
            raise ValueError("ring_buffer_size musi być liczbą całkowitą >= 1.")

        self.stream_id = clean_id
        self.source_kind = source_kind
        self._privkey = bytes(privkey)
        self._pqc_privkey = bytes(pqc_privkey) if pqc_privkey is not None else None
        self._pqc_pubkey = pqc_pubkey
        self._pqc_alg = pqc_alg
        self.checkpoint_interval = int(checkpoint_interval)
        self.anchor_after_block_hash = norm_anchor
        self.ring_buffer_size = int(ring_buffer_size) if ring_buffer_size is not None else None

        self._ring: Optional[Deque[bytes]] = (
            collections.deque(maxlen=self.ring_buffer_size) if self.ring_buffer_size else None
        )
        self._dropped_ring_items = 0
        self._ingested_total = 0
        self._sealed = False

        vs_params = inspect.signature(VeritasStream.__init__).parameters
        vs_kwargs: Dict[str, Any] = {
            "privkey": self._privkey,
            "pqc_privkey": self._pqc_privkey,
            "pqc_pubkey": self._pqc_pubkey,
            "checkpoint_interval": self.checkpoint_interval,
            "anchor_after_block_hash": self.anchor_after_block_hash,
        }
        if self._pqc_alg is not None:
            if "pqc_alg" in vs_params:
                vs_kwargs["pqc_alg"] = self._pqc_alg
            elif self._pqc_alg != "SLH-DSA-SHA2-128s":
                raise ValueError(
                    f"Algorytm {self._pqc_alg!r} dla VERITAS-STREAM-V1 wymaga veritas-lite>=1.3.0."
                )
        self._stream = VeritasStream(self.stream_id, **vs_kwargs)

    @property
    def buffered_count(self) -> int:
        if self._ring is not None:
            return len(self._ring)
        return self._ingested_total

    @property
    def dropped_ring_items(self) -> int:
        return self._dropped_ring_items

    def _push_chunk(self, chunk_bytes: bytes) -> int:
        if self._sealed:
            raise RuntimeError("Sesja przechwytywania została już zamknięta i zapieczętowana (EOS).")
        seq = self._ingested_total
        self._ingested_total += 1
        if self._ring is not None:
            if len(self._ring) == self._ring.maxlen:
                self._dropped_ring_items += 1
            self._ring.append(chunk_bytes)
        else:
            self._stream.append(chunk_bytes)
        return seq

    def ingest_camera_frame(
        self,
        frame_bytes: bytes,
        *,
        mime: str = "image/jpeg",
        width: int = 0,
        height: int = 0,
        embed_payload: bool = False,
        metadata: Optional[Mapping[str, Any]] = None,
    ) -> int:
        """Hash and commit a single camera frame into the stream (or 0-disk RAM ring buffer)."""
        if not isinstance(frame_bytes, (bytes, bytearray, memoryview)) or len(frame_bytes) == 0:
            raise ValueError("Pusta klatka kamery.")
        raw = bytes(frame_bytes)
        if embed_payload and len(raw) > _MAX_EMBED_FRAME_BYTES:
            raise ValueError(
                f"Rozmiar klatki ({len(raw)} B) przekracza limit osadzania ({_MAX_EMBED_FRAME_BYTES} B)."
            )
        chunk_obj: Dict[str, Any] = {
            "kind": "camera_frame",
            "seq": self._ingested_total,
            "captured_at_utc": _utc_iso(),
            "mime": str(mime or "image/jpeg"),
            "width": int(width),
            "height": int(height),
            "byte_length": len(raw),
            "payload_sha256": hashlib.sha256(raw).hexdigest(),
            "payload_blake2b": hashlib.blake2b(raw, digest_size=32).hexdigest(),
            "analog_hole_notice": ANALOG_HOLE_NOTICE,
        }
        if embed_payload:
            chunk_obj["payload_b64"] = base64.b64encode(raw).decode("ascii")
        if metadata:
            chunk_obj["metadata"] = dict(metadata)
        return self._push_chunk(_canonical_json_bytes(chunk_obj))

    def ingest_sensor_sample(
        self,
        sample: Mapping[str, Any],
        *,
        sensor_id: str = "sensor-0",
    ) -> int:
        """Validate and commit a structured external sensor telemetry reading."""
        if not isinstance(sample, Mapping) or not sample:
            raise ValueError("Próbka sensora musi być niepustym słownikiem JSON.")
        clean_sensor = str(sensor_id or "").strip()
        if not clean_sensor:
            raise ValueError("sensor_id musi być niepustym napisem.")
        chunk_obj: Dict[str, Any] = {
            "kind": "sensor_sample",
            "seq": self._ingested_total,
            "captured_at_utc": _utc_iso(),
            "sensor_id": clean_sensor,
            "reading": dict(sample),
            "analog_hole_notice": ANALOG_HOLE_NOTICE,
        }
        # Fail closed on NaN / Infinity / unserializable objects via canonical serializer
        payload = _canonical_json_bytes(chunk_obj)
        return self._push_chunk(payload)

    def freeze_and_seal(
        self,
        out_stream_path: str,
        *,
        also_write_bundle: bool = True,
        ai_claim: str = "",
        overwrite: bool = False,
    ) -> LiveCaptureResult:
        """Flush RAM ring buffer (if active), seal terminal EOS checkpoint, verify fail-closed, and persist."""
        if self._sealed:
            raise RuntimeError("Sesja została już zapieczętowana.")

        if self._ring is not None:
            if not self._ring:
                raise ValueError("Brak klatek lub próbek w buforze do zapieczętowania.")
            for item in self._ring:
                self._stream.append(item)
            self._ring.clear()
        elif self._ingested_total == 0:
            raise ValueError("Brak klatek lub próbek do zapieczętowania.")

        self._stream.close()
        self._sealed = True
        doc = self._stream.to_dict()

        require_pqc = self._pqc_privkey is not None
        ok, errs = verify_stream(
            doc,
            require_eos=True,
            require_pqc=require_pqc,
        )
        if not ok:
            raise RuntimeError(
                f"Wewnętrzna weryfikacja strumienia VERITAS-STREAM-V1 nie powiodła się: {'; '.join(errs)}"
            )

        saved_stream = _atomic_write_json(Path(out_stream_path), doc, overwrite=overwrite)

        checkpoints = doc.get("checkpoints") or []
        last_cp = checkpoints[-1] if checkpoints else {}
        signer_pub = str(last_cp.get("pubkey") or "").strip().lower()
        pqc_pub = last_cp.get("pqc_pubkey") if isinstance(last_cp.get("pqc_pubkey"), str) else None
        pqc_alg = last_cp.get("pqc_alg") if isinstance(last_cp.get("pqc_alg"), str) else None
        tree_root = str(last_cp.get("tree_root") or "")

        bundle_path_str: Optional[str] = None
        bundle_digest_str: Optional[str] = None
        if also_write_bundle:
            s_path = Path(saved_stream)
            b_path = s_path.with_name(s_path.name + ".bundle.json")
            if b_path.exists() and not overwrite:
                raise FileExistsError(f"Plik docelowy już istnieje: {b_path}")
            eff_claim = (
                f"{ai_claim.strip()} | {ANALOG_HOLE_NOTICE}"
                if ai_claim and ai_claim.strip()
                else f"Live sealed {self.source_kind} ({self.stream_id}) | {ANALOG_HOLE_NOTICE}"
            )
            b_kwargs: Dict[str, Any] = {
                "content_path": saved_stream,
                "ai_claim": eff_claim,
                "sign_privkey": self._privkey,
                "sign_pqc_privkey": self._pqc_privkey,
                "pqc_pubkey": self._pqc_pubkey,
            }
            if self._pqc_alg is not None and "pqc_alg" in inspect.signature(build_ai_bundle).parameters:
                b_kwargs["pqc_alg"] = self._pqc_alg
            bundle = build_ai_bundle(**b_kwargs)
            write_ai_bundle(bundle, str(b_path))
            bundle_path_str = str(b_path.resolve())
            bundle_digest_str = compute_bundle_digest(bundle)

        return LiveCaptureResult(
            stream_id=self.stream_id,
            source_kind=self.source_kind,
            stream_path=saved_stream,
            bundle_path=bundle_path_str,
            bundle_digest=bundle_digest_str,
            chunk_count=len(doc.get("chunks") or []),
            checkpoint_count=len(checkpoints),
            tree_root=tree_root,
            eos_sealed=bool(last_cp.get("is_eos")),
            verified_ok=True,
            signer_pubkey=signer_pub,
            pqc_pubkey=pqc_pub,
            pqc_alg=pqc_alg,
            anchor_after_block_hash=self.anchor_after_block_hash,
            ring_buffer_used=self.ring_buffer_size is not None,
            dropped_ring_items=self._dropped_ring_items,
            analog_hole_notice=ANALOG_HOLE_NOTICE,
        )


def capture_camera_frames_cv2(
    *,
    camera_index: int = 0,
    max_frames: int = 5,
    interval_s: float = 0.15,
    jpeg_quality: int = 85,
    frame_provider: Optional[Callable[[], Any]] = None,
) -> List[Tuple[bytes, int, int]]:
    """Capture JPEG-encoded frames from webcam (lazy `cv2`) or injectable `frame_provider`."""
    if max_frames < 1 or max_frames > 1000:
        raise ValueError("max_frames musi należeć do zakresu [1, 1000].")

    try:
        import cv2
    except ImportError as exc:
        raise RuntimeError(
            "Przechwytywanie z kamery wymaga opcjonalnego pakietu opencv-python (`cv2`)."
        ) from exc

    frames_out: List[Tuple[bytes, int, int]] = []
    cap = None
    try:
        if frame_provider is None:
            cap = cv2.VideoCapture(int(camera_index))
            if not cap or not cap.isOpened():
                raise RuntimeError(f"Nie można otworzyć kamery (index={camera_index}).")

        for i in range(max_frames):
            if frame_provider is not None:
                frame = frame_provider()
            else:
                ok, frame = cap.read()
                if not ok:
                    frame = None
            if frame is None:
                break
            h, w = int(frame.shape[0]), int(frame.shape[1])
            ok_enc, buf = cv2.imencode(
                ".jpg", frame, [int(cv2.IMWRITE_JPEG_QUALITY), int(jpeg_quality)]
            )
            if not ok_enc:
                raise RuntimeError("Nie udało się zakodować klatki JPEG.")
            frames_out.append((buf.tobytes(), w, h))
            if interval_s > 0 and i + 1 < max_frames:
                time.sleep(interval_s)
    finally:
        if cap is not None:
            cap.release()

    if not frames_out:
        raise RuntimeError("Kamera nie zwróciła żadnych klatek.")
    return frames_out


def parse_sensor_jsonl_lines(lines: Iterable[str]) -> List[Dict[str, Any]]:
    """Strictly parse sensor telemetry JSONL lines using `veritas_lite._json_strict`."""
    out: List[Dict[str, Any]] = []
    for idx, raw_line in enumerate(lines, start=1):
        stripped = str(raw_line or "").strip()
        if not stripped:
            continue
        try:
            obj = strict_json_loads(stripped)
        except Exception as exc:
            raise ValueError(f"Linia telemetrii #{idx}: błąd ścisłego parsowania JSON: {exc}") from exc
        if not isinstance(obj, dict) or not obj:
            raise ValueError(f"Linia telemetrii #{idx}: oczekiwano niepustego obiektu JSON.")
        out.append(obj)
    if not out:
        raise ValueError("Brak poprawnych próbek telemetrii JSONL.")
    return out


def read_serial_sensor_lines(
    port: str,
    *,
    baudrate: int = 115200,
    max_samples: int = 16,
    timeout_s: float = 2.0,
) -> List[Dict[str, Any]]:
    """Read newline-delimited JSON sensor readings from a Serial/COM port (lazy `pyserial`)."""
    try:
        import serial
    except ImportError as exc:
        raise RuntimeError("Odczyt z portu szeregowego wymaga pakietu `pyserial`.") from exc

    raw_lines: List[str] = []
    with serial.Serial(port=str(port), baudrate=int(baudrate), timeout=float(timeout_s)) as ser:
        for _ in range(int(max_samples)):
            line = ser.readline()
            if not line:
                break
            raw_lines.append(line.decode("utf-8", errors="strict"))
    return parse_sensor_jsonl_lines(raw_lines)
