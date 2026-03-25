"""Formats session state into status-bar text."""

from lovi_core.session_state import CameraStatus, SessionState


class StatusBarPresenter:
    """Converts a :class:`~lovi_core.session_state.SessionState` snapshot into
    a human-readable status bar string.

    Intentionally has no Qt dependency so it is straightforward to test.
    """

    def format(self, state: SessionState) -> str:
        """Return a single-line status string suitable for a QStatusBar.

        Args:
            state: Current session state.

        Returns:
            Formatted status text, e.g.
            ``"Camera: active  |  Filter: normal  |  Zoom: 2.0×"``
        """
        camera_text = self._camera_text(state)
        filter_text = f"Filter: {state.filter_mode.value}"
        zoom_text = f"Zoom: {state.zoom_level:.1f}\u00d7"

        parts = [camera_text, filter_text, zoom_text]
        return "  |  ".join(parts)

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _camera_text(self, state: SessionState) -> str:
        """Format the camera portion of the status string."""
        match state.camera_status:
            case CameraStatus.ACTIVE:
                return "Camera: active"
            case CameraStatus.OPENING:
                return "Camera: opening\u2026"
            case CameraStatus.ERROR:
                msg = state.error_message or "unknown error"
                return f"Camera error: {msg}"
            case CameraStatus.DISCONNECTED:
                return "Camera: disconnected"
            case _:
                return "Camera: unknown"
