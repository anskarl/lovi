"""Unit tests for DeviceDiscoveryService with mocked OpenCV."""

from unittest.mock import MagicMock, patch

from lovi_vision.device_discovery import DeviceDiscoveryService


def _make_cap(is_opened: bool) -> MagicMock:
    cap = MagicMock()
    cap.isOpened.return_value = is_opened
    return cap


class TestDeviceDiscoveryService:
    def test_returns_empty_when_no_cameras(self) -> None:
        with patch(
            "lovi_vision.device_discovery.cv2.VideoCapture",
            return_value=_make_cap(False),
        ):
            service = DeviceDiscoveryService(max_index=4)
            devices = service.list_devices()
            assert devices == []

    def test_returns_device_for_each_opened_cap(self) -> None:
        # Indices 0 and 2 open successfully; 1 and 3 do not.
        open_map = {0: True, 1: False, 2: True, 3: False}
        calls: list[int] = []

        def fake_cap(index: int, backend: int) -> MagicMock:
            calls.append(index)
            return _make_cap(open_map.get(index, False))

        with patch(
            "lovi_vision.device_discovery.cv2.VideoCapture", side_effect=fake_cap
        ):
            service = DeviceDiscoveryService(max_index=4)
            devices = service.list_devices()

        assert len(devices) == 2
        ids = [d.device_id for d in devices]
        assert "0" in ids
        assert "2" in ids

    def test_device_display_name_includes_index(self) -> None:
        with patch(
            "lovi_vision.device_discovery.cv2.VideoCapture",
            side_effect=[_make_cap(True), *[_make_cap(False)] * 9],
        ):
            service = DeviceDiscoveryService(max_index=10)
            devices = service.list_devices()

        assert devices[0].display_name == "Camera 0"

    def test_all_caps_are_released(self) -> None:
        caps = [_make_cap(i < 2) for i in range(4)]
        cap_iter = iter(caps)

        with patch(
            "lovi_vision.device_discovery.cv2.VideoCapture",
            side_effect=lambda *a: next(cap_iter),
        ):
            service = DeviceDiscoveryService(max_index=4)
            service.list_devices()

        for cap in caps:
            cap.release.assert_called_once()
