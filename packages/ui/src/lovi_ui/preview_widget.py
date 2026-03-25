"""Live preview display widget (FR-10, FR-11)."""

import logging

import numpy as np
from PySide6.QtCore import Qt
from PySide6.QtGui import QImage, QPixmap
from PySide6.QtWidgets import QLabel, QSizePolicy, QWidget

from lovi_core.session_state import CameraStatus, SessionState

logger = logging.getLogger(__name__)


class PreviewWidget(QLabel):
    """Displays the latest processed frame, scaled to fit while preserving aspect ratio.

    The widget expects RGB frames (numpy ``uint8`` arrays with shape ``(H, W, 3)``).
    When no camera is active it shows a text placeholder that reflects the
    current camera status (FR-10).

    Frame delivery: the UI thread calls :meth:`render_frame` each time the
    ``FrameDispatcher`` posts a new frame — typically triggered by a
    ``QTimer`` or a ``QMetaObject.invokeMethod`` call from the worker thread
    (FR-11).
    """

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setSizePolicy(
            QSizePolicy.Policy.Expanding,
            QSizePolicy.Policy.Expanding,
        )
        self.setMinimumSize(320, 240)
        self._show_placeholder("Camera: disconnected")

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def render_frame(self, frame: np.ndarray) -> None:
        """Display *frame* scaled to the current widget size.

        The frame is scaled with ``Qt.KeepAspectRatio`` so no part of the
        processed output is cropped during display scaling (FR-10).

        Args:
            frame: RGB image array with shape ``(H, W, 3)``, dtype ``uint8``.
        """
        h, w = frame.shape[:2]
        bytes_per_line = 3 * w
        image = QImage(
            frame.data,
            w,
            h,
            bytes_per_line,
            QImage.Format.Format_RGB888,
        )
        pixmap = QPixmap.fromImage(image)
        scaled = pixmap.scaled(
            self.size(),
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation,
        )
        self.setPixmap(scaled)

    def update_placeholder(self, state: SessionState) -> None:
        """Show a status-aware placeholder when no live frame is available (FR-10).

        Args:
            state: Current session state from the controller.
        """
        match state.camera_status:
            case CameraStatus.DISCONNECTED:
                self._show_placeholder("Camera: disconnected")
            case CameraStatus.OPENING:
                self._show_placeholder("Opening camera\u2026")
            case CameraStatus.ERROR:
                msg = state.error_message or "Camera error"
                self._show_placeholder(f"Camera error: {msg}")
            case _:
                pass  # active — frames arrive via render_frame

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _show_placeholder(self, text: str) -> None:
        self.clear()
        self.setText(text)
        self.setStyleSheet("background: #1a1a1a; color: #aaaaaa; font-size: 18px;")
