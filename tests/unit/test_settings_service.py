"""Unit tests for SettingsService."""

import json
from pathlib import Path

import pytest

from lovi_core.models import AppSettings, FilterMode
from lovi_core.settings_service import SettingsService


@pytest.fixture()
def settings_path(tmp_path: Path) -> Path:
    return tmp_path / "settings.json"


@pytest.fixture()
def service(settings_path: Path) -> SettingsService:
    return SettingsService(settings_path=settings_path)


class TestSettingsServiceLoad:
    def test_returns_defaults_when_file_missing(self, service: SettingsService) -> None:
        result = service.load()
        assert result == AppSettings()

    def test_returns_defaults_on_invalid_json(
        self, service: SettingsService, settings_path: Path
    ) -> None:
        settings_path.write_text("not json", encoding="utf-8")
        result = service.load()
        assert result == AppSettings()

    def test_returns_defaults_on_non_dict_json(
        self, service: SettingsService, settings_path: Path
    ) -> None:
        settings_path.write_text("[1, 2, 3]", encoding="utf-8")
        result = service.load()
        assert result == AppSettings()

    def test_loads_valid_settings(
        self, service: SettingsService, settings_path: Path
    ) -> None:
        payload = {
            "selected_camera_id": "1",
            "zoom_level": 2.5,
            "filter_mode": "grayscale",
        }
        settings_path.write_text(json.dumps(payload), encoding="utf-8")
        result = service.load()
        assert result.selected_camera_id == "1"
        assert result.zoom_level == 2.5
        assert result.filter_mode is FilterMode.GRAYSCALE

    def test_clamps_zoom_out_of_range(
        self, service: SettingsService, settings_path: Path
    ) -> None:
        payload = {"zoom_level": 999.0}
        settings_path.write_text(json.dumps(payload), encoding="utf-8")
        result = service.load()
        assert result.zoom_level == AppSettings().zoom_level  # default

    def test_falls_back_on_unknown_filter(
        self, service: SettingsService, settings_path: Path
    ) -> None:
        payload = {"filter_mode": "unknown_mode"}
        settings_path.write_text(json.dumps(payload), encoding="utf-8")
        result = service.load()
        assert result.filter_mode is FilterMode.NORMAL

    def test_null_camera_id_is_accepted(
        self, service: SettingsService, settings_path: Path
    ) -> None:
        payload = {"selected_camera_id": None}
        settings_path.write_text(json.dumps(payload), encoding="utf-8")
        result = service.load()
        assert result.selected_camera_id is None


class TestSettingsServiceSave:
    def test_round_trip(self, service: SettingsService, settings_path: Path) -> None:
        original = AppSettings(
            selected_camera_id="2",
            zoom_level=4.0,
            filter_mode=FilterMode.HIGH_CONTRAST,
        )
        service.save(original)
        loaded = service.load()
        assert loaded.selected_camera_id == original.selected_camera_id
        assert loaded.zoom_level == original.zoom_level
        assert loaded.filter_mode is original.filter_mode

    def test_creates_parent_directories(
        self, service: SettingsService, settings_path: Path
    ) -> None:
        deep_path = settings_path.parent / "nested" / "dir" / "settings.json"
        deep_service = SettingsService(settings_path=deep_path)
        deep_service.save(AppSettings())
        assert deep_path.exists()

    def test_save_does_not_raise_on_os_error(
        self, service: SettingsService, settings_path: Path
    ) -> None:
        # Make the path a directory so writing fails silently.
        settings_path.mkdir(parents=True, exist_ok=True)
        service.save(AppSettings())  # must not raise
