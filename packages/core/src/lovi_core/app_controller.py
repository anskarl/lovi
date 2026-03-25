"""Application controller — orchestrates startup, shutdown, and camera lifecycle."""

import logging
from collections.abc import Callable

from lovi_core.models import AppSettings, CameraDevice, FilterMode
from lovi_core.ports import CameraServicePort, DeviceDiscoveryPort, FramePipelinePort
from lovi_core.session_state import CameraStatus, SessionState
from lovi_core.settings_service import SettingsService
from lovi_core.zoom import ZOOM_STEP, clamp_zoom

logger = logging.getLogger(__name__)


class AppController:
    """Coordinates application lifecycle and translates UI actions into use cases.

    This is the sole writer of :class:`~lovi_core.session_state.SessionState`.
    UI components read state; they never mutate it directly.

    Args:
        settings_service: Persistence adapter for user preferences.
        camera_service: Camera lifecycle adapter.
        discovery_service: Device enumeration adapter.
        pipeline: Frame processing pipeline adapter.  When ``None`` the
            controller operates without live preview (useful in tests).
        on_state_changed: Callback invoked whenever session state changes.
            The UI connects its refresh logic here.
    """

    def __init__(
        self,
        settings_service: SettingsService,
        camera_service: CameraServicePort,
        discovery_service: DeviceDiscoveryPort,
        pipeline: FramePipelinePort | None = None,
        on_state_changed: Callable[[], None] | None = None,
    ) -> None:
        self._settings_service = settings_service
        self._camera_service = camera_service
        self._discovery_service = discovery_service
        self._pipeline = pipeline
        self._on_state_changed: Callable[[], None] | None = on_state_changed

        self._settings: AppSettings = AppSettings()
        self._state: SessionState = SessionState()
        self._devices: list[CameraDevice] = []

    # ------------------------------------------------------------------
    # Public read-only accessors
    # ------------------------------------------------------------------

    @property
    def state(self) -> SessionState:
        """Current read-only session state snapshot."""
        return self._state

    @property
    def available_devices(self) -> list[CameraDevice]:
        """Devices discovered during the last :meth:`start` call."""
        return list(self._devices)

    # ------------------------------------------------------------------
    # Lifecycle
    # ------------------------------------------------------------------

    def start(self) -> None:
        """Execute the startup sequence (FR-01).

        Steps:
        1. Load persisted settings (FR-29–33).
        2. Enumerate available cameras (FR-05).
        3. Open the preferred camera (FR-06).
        4. Start the frame pipeline (FR-04, FR-12).
        5. Notify the UI of the resulting state (FR-27).
        """
        logger.info("AppController.start() called.")

        self._settings = self._settings_service.load()
        self._state = SessionState.from_settings(self._settings)

        self._devices = self._discovery_service.list_devices()
        logger.debug("Discovered %d camera device(s).", len(self._devices))

        device_id = self._resolve_preferred_device()
        if device_id is None:
            self._state.set_error("No camera found. Connect a camera and retry.")
            logger.warning("No camera devices discovered.")
            self._notify()
            return

        self._open_camera(device_id)

    def stop(self) -> None:
        """Execute the shutdown sequence (FR-03, FR-09, FR-29).

        Saves current settings, stops the pipeline, and releases the camera.
        Safe to call more than once or when the camera is already closed.
        """
        logger.info("AppController.stop() called.")

        self._settings_service.save(self._build_settings_snapshot())

        if self._pipeline is not None:
            self._pipeline.stop()

        if self._camera_service.is_open:
            self._camera_service.close()
            logger.debug("Camera closed.")

        self._state.camera_status = CameraStatus.DISCONNECTED
        self._notify()

    def retry_camera(self) -> None:
        """Re-discover devices and attempt to open again after a failure (FR-08)."""
        logger.info("AppController.retry_camera() called.")

        self._devices = self._discovery_service.list_devices()
        self._state.clear_error()

        device_id = self._resolve_preferred_device()
        if device_id is None:
            self._state.set_error("No camera found. Connect a camera and retry.")
            self._notify()
            return

        self._open_camera(device_id)

    # ------------------------------------------------------------------
    # Use-case methods
    # ------------------------------------------------------------------

    def select_camera(self, device_id: str) -> None:
        """Switch to the camera identified by *device_id* (FR-06).

        Args:
            device_id: Device identifier from :attr:`available_devices`.
        """
        if self._pipeline is not None:
            self._pipeline.stop()
        if self._camera_service.is_open:
            self._camera_service.close()

        self._state.selected_camera_id = device_id
        self._open_camera(device_id)

    def set_zoom(self, level: float) -> None:
        """Update the zoom level (FR-13, FR-15).

        The value is clamped silently to [1.0, 8.0] rather than raising, which
        matches FR-13's requirement that limit violations have no visible effect.

        Args:
            level: Requested magnification factor.
        """
        clamped = clamp_zoom(level)
        self._state.zoom_level = clamped
        if self._pipeline is not None:
            self._pipeline.set_zoom(clamped)
        self._notify()

    def zoom_in(self) -> None:
        """Increase zoom by one step, clamping at the maximum (FR-13, FR-15)."""
        self.set_zoom(self._state.zoom_level + ZOOM_STEP)

    def zoom_out(self) -> None:
        """Decrease zoom by one step, clamping at the minimum (FR-13, FR-15)."""
        self.set_zoom(self._state.zoom_level - ZOOM_STEP)

    def zoom_reset(self) -> None:
        """Reset zoom to 1× (FR-15)."""
        self.set_zoom(1.0)

    def set_filter(self, filter_mode: FilterMode) -> None:
        """Change the active display filter (FR-21, FR-22).

        Selecting the already-active mode is a no-op (FR-21).

        Args:
            filter_mode: One of the members of :class:`~lovi_core.models.FilterMode`.
        """
        if filter_mode == self._state.filter_mode:
            return
        self._state.filter_mode = filter_mode
        if self._pipeline is not None:
            self._pipeline.set_filter(filter_mode)
        self._notify()

    def handle_pipeline_error(self, message: str) -> None:
        """Receive a camera failure notification from the pipeline thread (FR-08).

        The pipeline calls this on its worker thread; the UI is expected to
        marshal the resulting state update to the Qt main thread via the
        ``on_state_changed`` callback.

        Args:
            message: Plain-language error description.
        """
        logger.error("Pipeline reported error: %s", message)
        self._state.set_error(message)
        self._notify()

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _resolve_preferred_device(self) -> str | None:
        """Return the device id to open, or ``None`` when none are available.

        Preference order:
        1. Previously persisted camera id, if still present.
        2. First device in the discovery list.
        """
        if not self._devices:
            return None

        preferred = self._state.selected_camera_id
        if preferred and any(d.device_id == preferred for d in self._devices):
            return preferred

        first = self._devices[0].device_id
        logger.debug(
            "Preferred camera %r not available; falling back to %r.",
            preferred,
            first,
        )
        return first

    def _open_camera(self, device_id: str) -> None:
        """Attempt to open *device_id*, starting the pipeline on success (FR-04).

        Args:
            device_id: Device identifier to open.
        """
        self._state.camera_status = CameraStatus.OPENING
        self._notify()

        try:
            self._camera_service.open(device_id)
            self._state.selected_camera_id = device_id
            self._state.camera_status = CameraStatus.ACTIVE
            self._state.clear_error()
            logger.info("Camera %r opened successfully.", device_id)
            self._start_pipeline()
        except RuntimeError as exc:
            self._state.set_error(str(exc))
            logger.error("Failed to open camera %r: %s", device_id, exc)

        self._notify()

    def _start_pipeline(self) -> None:
        """Start the frame pipeline if one is wired and the camera is open."""
        if self._pipeline is None:
            return

        # Import here to avoid a circular dependency: lovi_core must not
        # import from lovi_vision at module level.
        from lovi_vision.camera_service import CameraService
        from lovi_vision.frame_pipeline import FramePipeline

        if isinstance(self._camera_service, CameraService):
            cap = self._camera_service.capture
            if cap is not None and isinstance(self._pipeline, FramePipeline):
                self._pipeline.set_zoom(self._state.zoom_level)
                self._pipeline.set_filter(self._state.filter_mode)
                self._pipeline.start(cap)

    def _build_settings_snapshot(self) -> AppSettings:
        """Build an :class:`AppSettings` from current session state for persistence."""
        return AppSettings(
            selected_camera_id=self._state.selected_camera_id,
            zoom_level=self._state.zoom_level,
            filter_mode=self._state.filter_mode,
        )

    def _notify(self) -> None:
        """Invoke the state-changed callback if one is registered."""
        if self._on_state_changed is not None:
            self._on_state_changed()
