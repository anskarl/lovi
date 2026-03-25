"""Unit tests for SessionState."""

from lovi_core.models import AppSettings, FilterMode
from lovi_core.session_state import CameraStatus, SessionState


class TestSessionStateDefaults:
    def test_default_values(self) -> None:
        state = SessionState()
        assert state.selected_camera_id is None
        assert state.zoom_level == 1.0
        assert state.filter_mode is FilterMode.NORMAL
        assert state.camera_status is CameraStatus.DISCONNECTED
        assert state.error_message is None

    def test_from_settings(self) -> None:
        settings = AppSettings(
            selected_camera_id="3",
            zoom_level=2.0,
            filter_mode=FilterMode.GRAYSCALE,
        )
        state = SessionState.from_settings(settings)
        assert state.selected_camera_id == "3"
        assert state.zoom_level == 2.0
        assert state.filter_mode is FilterMode.GRAYSCALE
        assert state.camera_status is CameraStatus.DISCONNECTED


class TestSessionStateTransitions:
    def test_set_error(self) -> None:
        state = SessionState()
        state.set_error("Camera not found")
        assert state.camera_status is CameraStatus.ERROR
        assert state.error_message == "Camera not found"

    def test_clear_error_preserves_status(self) -> None:
        state = SessionState()
        state.set_error("some error")
        state.camera_status = CameraStatus.ACTIVE
        state.clear_error()
        assert state.camera_status is CameraStatus.ACTIVE
        assert state.error_message is None

    def test_is_camera_active_true(self) -> None:
        state = SessionState()
        state.camera_status = CameraStatus.ACTIVE
        assert state.is_camera_active is True

    def test_is_camera_active_false(self) -> None:
        state = SessionState()
        assert state.is_camera_active is False

    def test_has_error_true(self) -> None:
        state = SessionState()
        state.set_error("boom")
        assert state.has_error is True

    def test_has_error_false(self) -> None:
        state = SessionState()
        assert state.has_error is False
