"""Unit tests for AppController startup/shutdown/retry logic."""

from unittest.mock import MagicMock

from lovi_core.app_controller import AppController
from lovi_core.models import AppSettings, CameraDevice, FilterMode
from lovi_core.ports import CameraServicePort, DeviceDiscoveryPort
from lovi_core.session_state import CameraStatus
from lovi_core.settings_service import SettingsService

# ---------------------------------------------------------------------------
# Helpers / stubs
# ---------------------------------------------------------------------------


def _make_camera_stub(is_open: bool = False) -> CameraServicePort:
    """Return a mock that satisfies CameraServicePort."""
    stub = MagicMock(spec=CameraServicePort)
    type(stub).is_open = property(lambda self: is_open)  # type: ignore[assignment]
    return stub


def _make_discovery_stub(devices: list[CameraDevice]) -> DeviceDiscoveryPort:
    stub = MagicMock(spec=DeviceDiscoveryPort)
    stub.list_devices.return_value = devices
    return stub


def _make_settings_stub(settings: AppSettings | None = None) -> SettingsService:
    stub = MagicMock(spec=SettingsService)
    stub.load.return_value = settings or AppSettings()
    return stub


_SENTINEL: list[CameraDevice] = []  # distinguished from an explicit empty list


def _make_controller(
    settings: AppSettings | None = None,
    devices: list[CameraDevice] | None = None,
    camera_open_raises: Exception | None = None,
    on_state_changed: "MagicMock | None" = None,
) -> AppController:
    # Default to one working device; callers can pass [] explicitly for "no devices".
    resolved_devices: list[CameraDevice] = (
        [CameraDevice("0", "Camera 0")] if devices is None else devices
    )

    camera_stub = _make_camera_stub()

    # Track is_open: True after open() is called without raising, False after close()
    _open_flag: list[bool] = [False]

    def _open(device_id: str) -> None:
        if camera_open_raises:
            raise camera_open_raises
        _open_flag[0] = True

    def _close() -> None:
        _open_flag[0] = False

    camera_stub.open.side_effect = _open  # type: ignore[union-attr]
    camera_stub.close.side_effect = _close  # type: ignore[union-attr]
    type(camera_stub).is_open = property(lambda self: _open_flag[0])  # type: ignore[assignment]

    return AppController(
        settings_service=_make_settings_stub(settings),
        camera_service=camera_stub,
        discovery_service=_make_discovery_stub(resolved_devices),
        on_state_changed=on_state_changed,
    )


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------


class TestAppControllerStart:
    def test_start_opens_camera_on_success(self) -> None:
        ctrl = _make_controller()
        ctrl.start()
        assert ctrl.state.camera_status is CameraStatus.ACTIVE

    def test_start_sets_selected_camera_id(self) -> None:
        devices = [CameraDevice("1", "Webcam")]
        ctrl = _make_controller(devices=devices)
        ctrl.start()
        assert ctrl.state.selected_camera_id == "1"

    def test_start_prefers_persisted_camera(self) -> None:
        devices = [CameraDevice("0", "Camera 0"), CameraDevice("1", "Camera 1")]
        settings = AppSettings(selected_camera_id="1")
        ctrl = _make_controller(settings=settings, devices=devices)
        ctrl.start()
        assert ctrl.state.selected_camera_id == "1"

    def test_start_falls_back_to_first_device_when_preferred_missing(self) -> None:
        devices = [CameraDevice("0", "Camera 0")]
        settings = AppSettings(selected_camera_id="99")  # not in devices
        ctrl = _make_controller(settings=settings, devices=devices)
        ctrl.start()
        assert ctrl.state.selected_camera_id == "0"

    def test_start_enters_error_state_when_no_devices(self) -> None:
        ctrl = _make_controller(devices=[])
        ctrl.start()
        assert ctrl.state.camera_status is CameraStatus.ERROR
        assert ctrl.state.error_message is not None

    def test_start_enters_error_state_on_camera_failure(self) -> None:
        ctrl = _make_controller(camera_open_raises=RuntimeError("device busy"))
        ctrl.start()
        assert ctrl.state.camera_status is CameraStatus.ERROR
        assert "device busy" in (ctrl.state.error_message or "")

    def test_start_invokes_state_changed_callback(self) -> None:
        cb = MagicMock()
        ctrl = _make_controller(on_state_changed=cb)
        ctrl.start()
        assert cb.called

    def test_start_loads_settings(self) -> None:
        settings = AppSettings(zoom_level=3.0, filter_mode=FilterMode.GRAYSCALE)
        ctrl = _make_controller(settings=settings)
        ctrl.start()
        assert ctrl.state.zoom_level == 3.0
        assert ctrl.state.filter_mode is FilterMode.GRAYSCALE


class TestAppControllerStop:
    def test_stop_closes_open_camera(self) -> None:
        ctrl = _make_controller()
        ctrl.start()
        assert ctrl.state.camera_status is CameraStatus.ACTIVE
        ctrl.stop()
        assert ctrl.state.camera_status is CameraStatus.DISCONNECTED

    def test_stop_saves_settings(self) -> None:
        settings_stub = _make_settings_stub()
        camera_stub = _make_camera_stub()
        type(camera_stub).is_open = property(lambda self: False)  # type: ignore[assignment]
        ctrl = AppController(
            settings_service=settings_stub,
            camera_service=camera_stub,
            discovery_service=_make_discovery_stub([]),
        )
        ctrl.stop()
        settings_stub.save.assert_called_once()  # type: ignore[union-attr]

    def test_stop_is_idempotent(self) -> None:
        ctrl = _make_controller()
        ctrl.start()
        ctrl.stop()
        ctrl.stop()  # must not raise


class TestAppControllerRetryCamera:
    def test_retry_opens_camera_after_initial_failure(self) -> None:
        # First start fails (no devices), then a device appears on retry.
        fail_discovery = _make_discovery_stub([])
        succeed_discovery = _make_discovery_stub([CameraDevice("0", "Camera 0")])

        camera_stub = _make_camera_stub()
        _open_flag: list[bool] = [False]

        def _open(device_id: str) -> None:
            _open_flag[0] = True

        def _close() -> None:
            _open_flag[0] = False

        camera_stub.open.side_effect = _open  # type: ignore[union-attr]
        camera_stub.close.side_effect = _close  # type: ignore[union-attr]
        type(camera_stub).is_open = property(lambda self: _open_flag[0])  # type: ignore[assignment]

        ctrl = AppController(
            settings_service=_make_settings_stub(),
            camera_service=camera_stub,
            discovery_service=fail_discovery,
        )
        ctrl.start()
        assert ctrl.state.camera_status is CameraStatus.ERROR

        # Swap in the discovery that finds a device
        ctrl._discovery_service = succeed_discovery  # type: ignore[assignment]
        ctrl.retry_camera()
        assert ctrl.state.camera_status is CameraStatus.ACTIVE

    def test_retry_stays_in_error_when_still_no_devices(self) -> None:
        ctrl = _make_controller(devices=[])
        ctrl.start()
        ctrl.retry_camera()
        assert ctrl.state.camera_status is CameraStatus.ERROR


class TestAppControllerSetZoom:
    def test_valid_zoom(self) -> None:
        ctrl = _make_controller()
        ctrl.start()
        ctrl.set_zoom(4.0)
        assert ctrl.state.zoom_level == 4.0

    def test_zoom_below_min_clamped_silently(self) -> None:
        """FR-13: out-of-range zoom clamps silently, no error."""
        ctrl = _make_controller()
        ctrl.start()
        ctrl.set_zoom(0.0)
        assert ctrl.state.zoom_level == 1.0

    def test_zoom_above_max_clamped_silently(self) -> None:
        ctrl = _make_controller()
        ctrl.start()
        ctrl.set_zoom(99.0)
        assert ctrl.state.zoom_level == 8.0

    def test_zoom_in_increments_by_step(self) -> None:
        ctrl = _make_controller()
        ctrl.start()
        ctrl.set_zoom(2.0)
        ctrl.zoom_in()
        assert ctrl.state.zoom_level == 2.5

    def test_zoom_out_decrements_by_step(self) -> None:
        ctrl = _make_controller()
        ctrl.start()
        ctrl.set_zoom(3.0)
        ctrl.zoom_out()
        assert ctrl.state.zoom_level == 2.5

    def test_zoom_in_clamps_at_max(self) -> None:
        ctrl = _make_controller()
        ctrl.start()
        ctrl.set_zoom(8.0)
        ctrl.zoom_in()
        assert ctrl.state.zoom_level == 8.0

    def test_zoom_out_clamps_at_min(self) -> None:
        ctrl = _make_controller()
        ctrl.start()
        ctrl.set_zoom(1.0)
        ctrl.zoom_out()
        assert ctrl.state.zoom_level == 1.0

    def test_zoom_reset_returns_to_1x(self) -> None:
        ctrl = _make_controller()
        ctrl.start()
        ctrl.set_zoom(5.0)
        ctrl.zoom_reset()
        assert ctrl.state.zoom_level == 1.0


class TestAppControllerSetFilter:
    def test_set_filter(self) -> None:
        ctrl = _make_controller()
        ctrl.start()
        ctrl.set_filter(FilterMode.HIGH_CONTRAST)
        assert ctrl.state.filter_mode is FilterMode.HIGH_CONTRAST

    def test_set_same_filter_is_noop(self) -> None:
        """FR-21: selecting the already-active mode has no effect."""
        cb = MagicMock()
        ctrl = _make_controller(on_state_changed=cb)
        ctrl.start()
        cb.reset_mock()
        ctrl.set_filter(FilterMode.NORMAL)  # NORMAL is the default
        cb.assert_not_called()

    def test_handle_pipeline_error_sets_error_state(self) -> None:
        ctrl = _make_controller()
        ctrl.start()
        ctrl.handle_pipeline_error("Camera disconnected.")
        assert ctrl.state.camera_status is CameraStatus.ERROR
        assert "disconnected" in (ctrl.state.error_message or "")
