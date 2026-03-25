"""Unit tests for lovi_core domain models."""

import pytest

from lovi_core.models import AppSettings, CameraDevice, FilterMode, FrameMetadata


class TestFilterMode:
    def test_values_are_strings(self) -> None:
        assert FilterMode.NORMAL.value == "normal"
        assert FilterMode.GRAYSCALE.value == "grayscale"
        assert FilterMode.HIGH_CONTRAST.value == "high_contrast"

    def test_members_are_strings(self) -> None:
        assert isinstance(FilterMode.NORMAL, str)

    def test_round_trip_from_value(self) -> None:
        for member in FilterMode:
            assert FilterMode(member.value) is member


class TestCameraDevice:
    def test_frozen(self) -> None:
        device = CameraDevice(device_id="0", display_name="Camera 0")
        with pytest.raises((AttributeError, TypeError)):
            device.device_id = "1"  # type: ignore[misc]

    def test_equality(self) -> None:
        a = CameraDevice("0", "Camera 0")
        b = CameraDevice("0", "Camera 0")
        assert a == b


class TestAppSettings:
    def test_defaults(self) -> None:
        s = AppSettings()
        assert s.selected_camera_id is None
        assert s.zoom_level == 1.0
        assert s.filter_mode is FilterMode.NORMAL

    def test_zoom_bounds_constants(self) -> None:
        s = AppSettings()
        assert s.ZOOM_MIN == 1.0
        assert s.ZOOM_MAX == 8.0

    def test_custom_values(self) -> None:
        s = AppSettings(
            selected_camera_id="2",
            zoom_level=3.5,
            filter_mode=FilterMode.HIGH_CONTRAST,
        )
        assert s.selected_camera_id == "2"
        assert s.zoom_level == 3.5
        assert s.filter_mode is FilterMode.HIGH_CONTRAST


class TestFrameMetadata:
    def test_frozen(self) -> None:
        meta = FrameMetadata(width=640, height=480, timestamp_ms=1000)
        with pytest.raises((AttributeError, TypeError)):
            meta.width = 1280  # type: ignore[misc]

    def test_fields(self) -> None:
        meta = FrameMetadata(width=1280, height=720, timestamp_ms=42)
        assert meta.width == 1280
        assert meta.height == 720
        assert meta.timestamp_ms == 42
