"""Runtime session state owned by AppController."""

from dataclasses import dataclass, field
from enum import StrEnum

from lovi_core.models import AppSettings, FilterMode


class CameraStatus(StrEnum):
    """Camera availability as seen by the application layer."""

    DISCONNECTED = "disconnected"
    """No camera is open."""

    OPENING = "opening"
    """A camera open request is in progress."""

    ACTIVE = "active"
    """Camera is open and delivering frames."""

    ERROR = "error"
    """The last open or read attempt failed."""


@dataclass
class SessionState:
    """Mutable runtime state for the current Lovi session.

    Holds everything the UI needs to render status and control state.
    :class:`~lovi_core.app_controller.AppController` is the sole writer;
    UI components are readers only.

    Args:
        selected_camera_id: Device id of the currently selected camera, or
            ``None`` when none is selected.
        zoom_level: Current magnification factor.
        filter_mode: Currently active display filter.
        camera_status: Lifecycle state of the camera connection.
        error_message: Human-readable description of the last error, or
            ``None`` when the system is healthy.
    """

    selected_camera_id: str | None = None
    zoom_level: float = 1.0
    filter_mode: FilterMode = FilterMode.NORMAL
    camera_status: CameraStatus = CameraStatus.DISCONNECTED
    error_message: str | None = None

    # ------------------------------------------------------------------
    # Convenience factory
    # ------------------------------------------------------------------

    @classmethod
    def from_settings(cls, settings: AppSettings) -> "SessionState":
        """Initialise session state from persisted *settings*.

        Args:
            settings: Loaded application settings.

        Returns:
            A new :class:`SessionState` reflecting the persisted preferences.
        """
        return cls(
            selected_camera_id=settings.selected_camera_id,
            zoom_level=settings.zoom_level,
            filter_mode=settings.filter_mode,
        )

    # ------------------------------------------------------------------
    # Convenience helpers
    # ------------------------------------------------------------------

    def set_error(self, message: str) -> None:
        """Transition into the error state with a user-facing *message*.

        Args:
            message: Short, actionable description of the failure.
        """
        self.camera_status = CameraStatus.ERROR
        self.error_message = message

    def clear_error(self) -> None:
        """Clear any recorded error without changing the camera status."""
        self.error_message = None

    @property
    def is_camera_active(self) -> bool:
        """``True`` when the camera is open and delivering frames."""
        return self.camera_status is CameraStatus.ACTIVE

    @property
    def has_error(self) -> bool:
        """``True`` when the last camera operation encountered an error."""
        return self.camera_status is CameraStatus.ERROR

    # Keep zoom constants accessible for validation without importing models
    _ZOOM_MIN: float = field(default=1.0, init=False, repr=False, compare=False)
    _ZOOM_MAX: float = field(default=8.0, init=False, repr=False, compare=False)
