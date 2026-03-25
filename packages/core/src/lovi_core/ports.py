"""Structural interfaces (Protocols) that the application layer depends on.

Concrete implementations live in ``lovi_vision`` and ``lovi_platform``.
Defining the interfaces here keeps ``lovi_core`` free of heavy dependencies
and makes every adapter independently testable with simple stubs.
"""

from typing import Protocol, runtime_checkable

from lovi_core.models import CameraDevice, FilterMode


@runtime_checkable
class CameraServicePort(Protocol):
    """Minimal camera lifecycle interface required by ``AppController``."""

    def open(self, device_id: str) -> None:
        """Open the camera identified by *device_id*.

        Args:
            device_id: Opaque device identifier (e.g. ``"0"`` or ``"/dev/video0"``).

        Raises:
            RuntimeError: If the device cannot be opened.
        """
        ...

    def close(self) -> None:
        """Release the camera and free all associated resources."""
        ...

    @property
    def is_open(self) -> bool:
        """``True`` when a camera is currently open."""
        ...


@runtime_checkable
class DeviceDiscoveryPort(Protocol):
    """Interface for enumerating available camera devices."""

    def list_devices(self) -> list[CameraDevice]:
        """Return a list of discovered camera devices.

        Returns:
            Possibly empty list of :class:`~lovi_core.models.CameraDevice`.
        """
        ...


@runtime_checkable
class FramePipelinePort(Protocol):
    """Interface for the frame capture and processing pipeline."""

    def set_zoom(self, level: float) -> None:
        """Update the zoom level applied to subsequent frames.

        Args:
            level: Magnification factor in [1.0, 8.0].
        """
        ...

    def set_filter(self, mode: FilterMode) -> None:
        """Update the filter mode applied to subsequent frames.

        Args:
            mode: One of the :class:`~lovi_core.models.FilterMode` members.
        """
        ...

    def stop(self) -> None:
        """Stop the pipeline and release its worker thread."""
        ...
