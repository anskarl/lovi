"""Bounded latest-frame delivery from the worker thread to the UI thread (FR-11)."""

import threading
from collections.abc import Callable

import numpy as np


class FrameDispatcher:
    """Holds the single most-recent processed frame and notifies the UI thread.

    The worker thread calls :meth:`post` after processing each frame.  The UI
    thread calls :meth:`take` to retrieve the latest frame when it is ready to
    render.  Frames posted while the UI is busy are silently replaced by the
    next post, so only the newest frame is ever delivered (FR-11).

    Thread safety: ``post`` and ``take`` may be called from different threads.
    A :class:`threading.Lock` protects the shared slot.

    Args:
        on_frame_ready: Optional zero-argument callback invoked on the worker
            thread each time a new frame is posted.  Typically used to
            schedule a UI repaint (e.g. ``QMetaObject.invokeMethod``).
    """

    def __init__(
        self,
        on_frame_ready: Callable[[], None] | None = None,
    ) -> None:
        self._lock = threading.Lock()
        self._latest: np.ndarray | None = None
        self._on_frame_ready = on_frame_ready

    def post(self, frame: np.ndarray) -> None:
        """Store *frame* as the latest available frame.

        Any previously stored frame that has not yet been taken is discarded.
        This is the desired behaviour: stale frames are less useful than timely
        ones for an assistive reading application (FR-11).

        Args:
            frame: Processed BGR image ready for display.
        """
        with self._lock:
            self._latest = frame

        if self._on_frame_ready is not None:
            self._on_frame_ready()

    def take(self) -> np.ndarray | None:
        """Return and clear the latest frame, or ``None`` if none is available.

        Returns:
            The most recently posted frame, or ``None`` when no frame has been
            posted since the last call to :meth:`take`.
        """
        with self._lock:
            frame = self._latest
            self._latest = None
            return frame

    @property
    def has_frame(self) -> bool:
        """``True`` when a frame is waiting to be taken."""
        with self._lock:
            return self._latest is not None
