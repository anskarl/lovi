"""Environment-aware platform defaults for Linux / Raspberry Pi."""

import platform
import sys


class PlatformAdapter:
    """Provides environment-aware defaults for camera backend selection and tuning.

    Encapsulates all Linux / Raspberry Pi-specific choices so the rest of the
    application can remain platform-agnostic.
    """

    # OpenCV VideoCapture backend identifiers
    _BACKEND_V4L2 = "v4l2"
    _BACKEND_ANY = "any"

    def preferred_camera_backend(self) -> str:
        """Return the recommended OpenCV capture backend for this platform.

        On Linux (including Raspberry Pi) the V4L2 backend gives the most
        reliable behaviour.  On other platforms (e.g. developer macOS machines)
        the generic ``"any"`` value lets OpenCV choose automatically.

        Returns:
            A string token understood by ``CameraService``.
        """
        if sys.platform.startswith("linux"):
            return self._BACKEND_V4L2
        return self._BACKEND_ANY

    def is_raspberry_pi(self) -> bool:
        """Return ``True`` when running on a Raspberry Pi.

        Detection is heuristic: it checks ``/proc/cpuinfo`` for the
        ``Raspberry Pi`` marker present on all official Pi models.
        """
        try:
            cpuinfo = _read_cpuinfo()
            return "raspberry pi" in cpuinfo.lower()
        except OSError:
            return False

    def default_capture_resolution(self) -> tuple[int, int]:
        """Return a sensible default capture resolution for this platform.

        Raspberry Pi performs best at lower resolutions; development machines
        can comfortably handle 1280×720.

        Returns:
            ``(width, height)`` tuple.
        """
        if self.is_raspberry_pi():
            return (640, 480)
        return (1280, 720)

    def platform_description(self) -> str:
        """Return a human-readable platform description for diagnostics.

        Returns:
            String such as ``"Linux-6.1.0 aarch64"`` or ``"macOS-14.0 arm64"``.
        """
        return f"{platform.system()}-{platform.release()} {platform.machine()}"


def _read_cpuinfo() -> str:
    """Read ``/proc/cpuinfo`` and return its content."""
    with open("/proc/cpuinfo", encoding="utf-8") as fh:
        return fh.read()
