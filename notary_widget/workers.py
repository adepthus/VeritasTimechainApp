# -*- coding: utf-8 -*-
"""Non-blocking background worker runner (`QThread` + cancellation) for Veritas Notary Widget.

License: Apache-2.0 (see LICENSE and NOTICE).
"""
from __future__ import annotations

import threading
from typing import Any, Callable, Dict, Optional, Tuple

from qt_compat import QThread, pyqtSignal

from .controller import OperationCancelledError


class TaskWorker(QThread):
    """Execute a controller callable off the UI thread with clean error & cancel handling."""

    succeeded = pyqtSignal(object)
    failed = pyqtSignal(str, str)  # (error_type, clean_message)
    cancelled = pyqtSignal(str)
    finished_clean = pyqtSignal()

    def __init__(
        self,
        fn: Callable[..., Any],
        args: Tuple[Any, ...] = (),
        kwargs: Optional[Dict[str, Any]] = None,
        *,
        pass_cancel_event: bool = True,
        parent=None,
    ) -> None:
        super().__init__(parent)
        self._fn = fn
        self._args = args
        self._kwargs = dict(kwargs or {})
        self._cancel_event = threading.Event()
        if pass_cancel_event:
            self._kwargs["cancel_event"] = self._cancel_event

    @property
    def cancel_event(self) -> threading.Event:
        return self._cancel_event

    def request_cancel(self) -> None:
        """Signal cooperative cancellation to the running controller task."""
        self._cancel_event.set()

    def run(self) -> None:  # noqa: D401
        try:
            result = self._fn(*self._args, **self._kwargs)
            if self._cancel_event.is_set():
                self.cancelled.emit("Operacja została anulowana.")
            else:
                self.succeeded.emit(result)
        except OperationCancelledError as exc:
            self.cancelled.emit(str(exc))
        except FileExistsError as exc:
            self.failed.emit("FileExistsError", str(exc))
        except (OSError, ValueError, TypeError, RuntimeError) as exc:
            self.failed.emit(type(exc).__name__, str(exc))
        except Exception as exc:  # pragma: no cover - defensive last-resort UI shield
            self.failed.emit(type(exc).__name__, f"Nieoczekiwany błąd operacji: {exc}")
        finally:
            self.finished_clean.emit()
