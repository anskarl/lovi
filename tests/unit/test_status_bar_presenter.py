"""Unit tests for StatusBarPresenter."""

from lovi_core.models import FilterMode
from lovi_core.session_state import CameraStatus, SessionState
from lovi_ui.status_bar_presenter import StatusBarPresenter


class TestStatusBarPresenter:
    def setup_method(self) -> None:
        self.presenter = StatusBarPresenter()

    def _make_state(
        self,
        status: CameraStatus = CameraStatus.ACTIVE,
        filter_mode: FilterMode = FilterMode.NORMAL,
        zoom: float = 1.0,
        error: str | None = None,
    ) -> SessionState:
        state = SessionState(
            camera_status=status,
            filter_mode=filter_mode,
            zoom_level=zoom,
            error_message=error,
        )
        return state

    def test_active_camera_text(self) -> None:
        text = self.presenter.format(self._make_state(status=CameraStatus.ACTIVE))
        assert "active" in text

    def test_disconnected_camera_text(self) -> None:
        text = self.presenter.format(self._make_state(status=CameraStatus.DISCONNECTED))
        assert "disconnected" in text

    def test_opening_camera_text(self) -> None:
        text = self.presenter.format(self._make_state(status=CameraStatus.OPENING))
        assert "opening" in text

    def test_error_camera_text_includes_message(self) -> None:
        text = self.presenter.format(
            self._make_state(status=CameraStatus.ERROR, error="No device found")
        )
        assert "No device found" in text

    def test_filter_name_shown(self) -> None:
        text = self.presenter.format(
            self._make_state(filter_mode=FilterMode.HIGH_CONTRAST)
        )
        assert "high_contrast" in text

    def test_zoom_shown(self) -> None:
        text = self.presenter.format(self._make_state(zoom=3.0))
        assert "3.0" in text

    def test_separator_present(self) -> None:
        text = self.presenter.format(self._make_state())
        assert "|" in text
