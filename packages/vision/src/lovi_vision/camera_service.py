"""OpenCV-backed camera lifecycle management."""

import logging

import cv2

logger = logging.getLogger(__name__)

# Map the string tokens returned by PlatformAdapter to cv2 backend constants.
_BACKEND_MAP: dict[str, int] = {
    "v4l2": cv2.CAP_V4L2,
    "any": cv2.CAP_ANY,
}


class CameraService:
    """Opens, reads from, and closes a webcam via OpenCV.

    Implements :class:`~lovi_core.ports.CameraServicePort`.

    The service is intentionally thin: it owns only the raw OpenCV handle and
    the open/close lifecycle.  Frame reading and processing live in
    ``FramePipeline`` (future increment).

    Args:
        backend: Camera backend token as returned by
            :meth:`~lovi_platform.platform_adapter.PlatformAdapter.preferred_camera_backend`.
        width: Requested capture width in pixels.
        height: Requested capture height in pixels.
    """

    def __init__(
        self,
        backend: str = "any",
        width: int = 640,
        height: int = 480,
    ) -> None:
        self._backend_token = backend
        self._width = width
        self._height = height
        self._cap: cv2.VideoCapture | None = None

    # ------------------------------------------------------------------
    # CameraServicePort implementation
    # ------------------------------------------------------------------

    def open(self, device_id: str) -> None:
        """Open the camera identified by *device_id*.

        Args:
            device_id: Integer index as a string (``"0"``, ``"1"``, …) or a
                device path such as ``"/dev/video0"``.

        Raises:
            RuntimeError: If the device cannot be opened or does not deliver
                frames.
        """
        if self._cap is not None:
            self.close()

        backend = _BACKEND_MAP.get(self._backend_token, cv2.CAP_ANY)
        index = _parse_device_id(device_id)

        logger.debug(
            "Opening camera %r (backend=%s, requested=%dx%d).",
            device_id,
            self._backend_token,
            self._width,
            self._height,
        )

        cap = cv2.VideoCapture(index, backend)

        if not cap.isOpened():
            cap.release()
            raise RuntimeError(
                f"Could not open camera {device_id!r}. "
                "Check that the device is connected and not in use."
            )

        cap.set(cv2.CAP_PROP_FRAME_WIDTH, self._width)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, self._height)

        self._cap = cap
        logger.info(
            "Camera %r opened at %dx%d.",
            device_id,
            int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)),
            int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT)),
        )

    def close(self) -> None:
        """Release the camera and all associated resources."""
        if self._cap is not None:
            self._cap.release()
            self._cap = None
            logger.debug("Camera released.")

    @property
    def is_open(self) -> bool:
        """``True`` when a camera handle is currently held."""
        return self._cap is not None and self._cap.isOpened()

    @property
    def capture(self) -> cv2.VideoCapture | None:
        """The underlying ``cv2.VideoCapture`` handle, or ``None`` when closed.

        Used by :class:`~lovi_vision.frame_pipeline.FramePipeline` to read
        frames directly.  The pipeline must not call ``release()`` on this
        handle; lifecycle management stays with :class:`CameraService`.
        """
        return self._cap


# ------------------------------------------------------------------
# Helpers
# ------------------------------------------------------------------


def _parse_device_id(device_id: str) -> int | str:
    """Convert a device id string to the form expected by ``cv2.VideoCapture``.

    Pure integer strings (``"0"``, ``"1"``) are converted to ``int`` so that
    OpenCV treats them as index-based device identifiers.  All other strings
    (e.g. ``"/dev/video0"``) are passed through unchanged.

    Args:
        device_id: Raw device id string.

    Returns:
        Integer index or path string.
    """
    try:
        return int(device_id)
    except ValueError:
        return device_id
