"""Unit tests for CameraService with mocked OpenCV."""

from unittest.mock import MagicMock, patch

import pytest

from lovi_vision.camera_service import CameraService, _parse_device_id


class TestParseDeviceId:
    def test_integer_string_returns_int(self) -> None:
        assert _parse_device_id("0") == 0
        assert _parse_device_id("3") == 3

    def test_path_string_returned_unchanged(self) -> None:
        assert _parse_device_id("/dev/video0") == "/dev/video0"


class TestCameraServiceOpen:
    def _make_mock_cap(self, is_opened: bool = True) -> MagicMock:
        cap = MagicMock()
        cap.isOpened.return_value = is_opened
        cap.get.return_value = 640.0
        return cap

    def test_open_succeeds(self) -> None:
        mock_cap = self._make_mock_cap(is_opened=True)
        with patch(
            "lovi_vision.camera_service.cv2.VideoCapture", return_value=mock_cap
        ):
            service = CameraService()
            service.open("0")
            assert service.is_open

    def test_open_raises_when_camera_not_opened(self) -> None:
        mock_cap = self._make_mock_cap(is_opened=False)
        with patch(
            "lovi_vision.camera_service.cv2.VideoCapture", return_value=mock_cap
        ):
            service = CameraService()
            with pytest.raises(RuntimeError, match="Could not open camera"):
                service.open("0")
            assert not service.is_open

    def test_open_releases_failed_cap(self) -> None:
        mock_cap = self._make_mock_cap(is_opened=False)
        with patch(
            "lovi_vision.camera_service.cv2.VideoCapture", return_value=mock_cap
        ):
            service = CameraService()
            with pytest.raises(RuntimeError):
                service.open("0")
            mock_cap.release.assert_called_once()

    def test_open_closes_existing_before_reopening(self) -> None:
        first_cap = self._make_mock_cap(is_opened=True)
        second_cap = self._make_mock_cap(is_opened=True)
        caps = [second_cap, first_cap]  # reversed for pop()

        with patch(
            "lovi_vision.camera_service.cv2.VideoCapture",
            side_effect=lambda *a, **kw: caps.pop(),
        ):
            service = CameraService()
            service.open("0")
            service.open("1")
            first_cap.release.assert_called_once()


class TestCameraServiceClose:
    def test_close_releases_cap(self) -> None:
        mock_cap = MagicMock()
        mock_cap.isOpened.return_value = True
        mock_cap.get.return_value = 640.0
        with patch(
            "lovi_vision.camera_service.cv2.VideoCapture", return_value=mock_cap
        ):
            service = CameraService()
            service.open("0")
            service.close()
            mock_cap.release.assert_called_once()
            assert not service.is_open

    def test_close_is_safe_when_not_open(self) -> None:
        service = CameraService()
        service.close()  # must not raise


class TestCameraServiceIsOpen:
    def test_not_open_initially(self) -> None:
        service = CameraService()
        assert not service.is_open
