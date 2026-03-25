"""Domain models shared across all Lovi packages."""

from dataclasses import dataclass, field
from enum import StrEnum


class FilterMode(StrEnum):
    """Available display filter modes.

    Members are mutually exclusive; exactly one is active at a time.
    """

    NORMAL = "normal"
    GRAYSCALE = "grayscale"
    HIGH_CONTRAST = "high_contrast"


@dataclass(frozen=True)
class CameraDevice:
    """Metadata for a discovered camera device.

    Args:
        device_id: Opaque identifier used to open the device (e.g. "0", "/dev/video0").
        display_name: Human-readable label shown in the UI.
    """

    device_id: str
    display_name: str


@dataclass
class AppSettings:
    """Persisted user preferences.

    Defaults represent a safe, usable starting state for first launch.

    Args:
        selected_camera_id: Last-used camera device id, or None if unknown.
        zoom_level: Magnification factor in the range [1.0, 8.0].
        filter_mode: Active display filter.
    """

    selected_camera_id: str | None = None
    zoom_level: float = 1.0
    filter_mode: FilterMode = FilterMode.NORMAL

    # Constants for validation
    ZOOM_MIN: float = field(default=1.0, init=False, repr=False, compare=False)
    ZOOM_MAX: float = field(default=8.0, init=False, repr=False, compare=False)


@dataclass(frozen=True)
class FrameMetadata:
    """Metadata attached to a processed video frame.

    Args:
        width: Frame width in pixels.
        height: Frame height in pixels.
        timestamp_ms: Capture timestamp in milliseconds since epoch.
    """

    width: int
    height: int
    timestamp_ms: int
