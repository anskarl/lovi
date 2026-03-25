"""Capture + processing worker thread (FR-04, FR-08, FR-11, FR-12, FR-20)."""

import logging
import threading
import time
from collections.abc import Callable

import cv2
import numpy as np

from lovi_core.models import FilterMode
from lovi_vision.filter_engine import FilterEngine
from lovi_vision.frame_dispatcher import FrameDispatcher
from lovi_vision.zoom_processor import ZoomProcessor

logger = logging.getLogger(__name__)

# Number of consecutive read failures before the pipeline declares a
# disconnection and transitions to the error state (FR-08).
_MAX_CONSECUTIVE_FAILURES = 5


class FramePipeline:
    """Runs the capture + processing loop on a dedicated daemon thread (FR-04).

    Processing stages per frame (FR-20):
    1. Read raw BGR frame from ``cv2.VideoCapture``.
    2. Apply zoom crop-and-scale (:class:`~lovi_vision.zoom_processor.ZoomProcessor`).
    3. Apply the active filter (:class:`~lovi_vision.filter_engine.FilterEngine`).
    4. Convert to QImage-compatible RGB format.
    5. Post to :class:`~lovi_vision.frame_dispatcher.FrameDispatcher`.

    Camera disconnection is detected when ``cap.read()`` fails
    :data:`_MAX_CONSECUTIVE_FAILURES` times in a row (FR-08).

    Args:
        dispatcher: Receives every processed frame.
        on_error: Called on the worker thread when a camera failure is detected.
            Receives a plain-language error string.  The UI should marshal this
            to the main thread before acting on it.
    """

    def __init__(
        self,
        dispatcher: FrameDispatcher,
        on_error: Callable[[str], None] | None = None,
    ) -> None:
        self._dispatcher = dispatcher
        self._on_error = on_error

        self._zoom_processor = ZoomProcessor()
        self._filter_engine = FilterEngine()

        self._cap: cv2.VideoCapture | None = None
        self._zoom_level: float = 1.0
        self._filter_mode: FilterMode = FilterMode.NORMAL

        self._lock = threading.Lock()
        self._thread: threading.Thread | None = None
        self._stop_event = threading.Event()

    # ------------------------------------------------------------------
    # Public control API (called from the UI / application thread)
    # ------------------------------------------------------------------

    def start(self, cap: cv2.VideoCapture) -> None:
        """Start the processing loop using the already-open *cap* handle.

        Args:
            cap: An open ``cv2.VideoCapture`` instance.  The pipeline does not
                own this handle — the caller (``CameraService``) remains
                responsible for its lifecycle.
        """
        self._stop()  # ensure any previous loop is finished

        with self._lock:
            self._cap = cap

        self._stop_event.clear()
        self._thread = threading.Thread(
            target=self._loop,
            name="lovi-frame-pipeline",
            daemon=True,
        )
        self._thread.start()
        logger.debug("FramePipeline started.")

    def stop(self) -> None:
        """Signal the processing loop to stop and wait for it to finish."""
        self._stop()

    def set_zoom(self, level: float) -> None:
        """Update the zoom level applied to subsequent frames.

        Args:
            level: Magnification factor in [1.0, 8.0].
        """
        with self._lock:
            self._zoom_level = level

    def set_filter(self, mode: FilterMode) -> None:
        """Update the filter mode applied to subsequent frames.

        Args:
            mode: One of the :class:`~lovi_core.models.FilterMode` members.
        """
        with self._lock:
            self._filter_mode = mode

    @property
    def is_running(self) -> bool:
        """``True`` when the processing thread is alive."""
        return self._thread is not None and self._thread.is_alive()

    # ------------------------------------------------------------------
    # Worker loop (runs on the dedicated thread)
    # ------------------------------------------------------------------

    def _loop(self) -> None:
        """Main processing loop — reads frames and pushes processed output."""
        consecutive_failures = 0

        while not self._stop_event.is_set():
            with self._lock:
                cap = self._cap
                zoom = self._zoom_level
                mode = self._filter_mode

            if cap is None:
                break

            ret, raw = cap.read()

            if not ret or raw is None:
                consecutive_failures += 1
                logger.debug(
                    "Frame read failed (%d/%d).",
                    consecutive_failures,
                    _MAX_CONSECUTIVE_FAILURES,
                )
                if consecutive_failures >= _MAX_CONSECUTIVE_FAILURES:
                    logger.error("Camera disconnected — stopping pipeline.")
                    self._stop_event.set()
                    if self._on_error is not None:
                        self._on_error(
                            "Camera disconnected. Connect the camera and retry."
                        )
                    break
                # Short back-off before retrying to avoid a busy-wait
                time.sleep(0.05)
                continue

            consecutive_failures = 0

            try:
                processed = self._process(raw, zoom, mode)
                self._dispatcher.post(processed)
            except Exception:
                logger.exception("Unexpected error during frame processing.")

        logger.debug("FramePipeline loop exited.")

    def _process(
        self,
        raw: np.ndarray,
        zoom: float,
        mode: FilterMode,
    ) -> np.ndarray:
        """Apply zoom, filter, then colour-convert for display.

        Args:
            raw: Raw BGR frame from OpenCV.
            zoom: Current zoom level.
            mode: Current filter mode.

        Returns:
            RGB image ready for :class:`~lovi_ui.preview_widget.PreviewWidget`.
        """
        zoomed = self._zoom_processor.apply(raw, zoom)
        filtered = self._filter_engine.apply(zoomed, mode)
        # Convert BGR → RGB for Qt (QImage expects RGB by default)
        return cv2.cvtColor(filtered, cv2.COLOR_BGR2RGB)

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _stop(self) -> None:
        """Signal the worker thread to stop and block until it exits."""
        self._stop_event.set()
        if self._thread is not None and self._thread.is_alive():
            self._thread.join(timeout=2.0)
        self._thread = None
        with self._lock:
            self._cap = None
