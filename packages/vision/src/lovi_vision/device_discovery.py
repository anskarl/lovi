"""Camera device enumeration via OpenCV index probing."""

import logging

import cv2

from lovi_core.models import CameraDevice

logger = logging.getLogger(__name__)

# Maximum number of device indices to probe.
_MAX_PROBE_INDEX = 10


class DeviceDiscoveryService:
    """Enumerates available camera devices by probing OpenCV capture indices.

    Implements :class:`~lovi_core.ports.DeviceDiscoveryPort`.

    OpenCV does not provide a device-listing API on all platforms.  The
    standard workaround is to attempt ``VideoCapture(index)`` for a range of
    indices and collect the ones that open successfully.

    Args:
        max_index: Highest device index to probe (exclusive).  Defaults to
            :data:`_MAX_PROBE_INDEX`.
        backend: OpenCV backend token (see ``CameraService``).
    """

    def __init__(
        self,
        max_index: int = _MAX_PROBE_INDEX,
        backend: str = "any",
    ) -> None:
        self._max_index = max_index
        self._backend_token = backend

    def list_devices(self) -> list[CameraDevice]:
        """Probe candidate indices and return all that open successfully.

        Returns:
            List of :class:`~lovi_core.models.CameraDevice`, one per working
            index.  Returns an empty list when no cameras are available.
        """
        from lovi_vision.camera_service import (
            _BACKEND_MAP,
        )  # avoid circular at module level

        backend = _BACKEND_MAP.get(self._backend_token, cv2.CAP_ANY)
        devices: list[CameraDevice] = []

        for index in range(self._max_index):
            cap = cv2.VideoCapture(index, backend)
            if cap.isOpened():
                device_id = str(index)
                display_name = f"Camera {index}"
                devices.append(
                    CameraDevice(device_id=device_id, display_name=display_name)
                )
                logger.debug("Found camera at index %d.", index)
            cap.release()

        logger.info("Device discovery found %d camera(s).", len(devices))
        return devices
