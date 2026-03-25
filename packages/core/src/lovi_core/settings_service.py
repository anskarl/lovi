"""Persistence of user settings to a local JSON file."""

import json
import logging
from pathlib import Path

from lovi_core.models import AppSettings, FilterMode

logger = logging.getLogger(__name__)

_SETTINGS_FILENAME = "settings.json"


def _default_settings_path() -> Path:
    """Return the platform-appropriate path for the settings file."""
    import os

    xdg = os.environ.get("XDG_CONFIG_HOME")
    base = Path(xdg) if xdg else Path.home() / ".config"
    return base / "lovi" / _SETTINGS_FILENAME


class SettingsService:
    """Load and save persisted :class:`AppSettings`.

    If the settings file is absent or contains invalid data the service
    transparently returns safe defaults so the application never crashes on
    first launch or after corruption.

    Args:
        settings_path: Override the default config file location.  Primarily
            useful in tests.
    """

    def __init__(self, settings_path: Path | None = None) -> None:
        self._path: Path = settings_path or _default_settings_path()

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def load(self) -> AppSettings:
        """Load settings from disk, returning validated defaults on any error.

        Returns:
            The persisted :class:`AppSettings`, or safe defaults when the file
            is missing, empty, or malformed.
        """
        if not self._path.exists():
            logger.debug("Settings file not found at %s; using defaults.", self._path)
            return AppSettings()

        try:
            raw = self._path.read_text(encoding="utf-8")
            data: object = json.loads(raw)
        except (OSError, json.JSONDecodeError) as exc:
            logger.warning("Could not read settings (%s); using defaults.", exc)
            return AppSettings()

        return self._parse(data)

    def save(self, settings: AppSettings) -> None:
        """Persist *settings* to disk.

        Silently logs and returns if the write fails so callers are not
        interrupted by transient filesystem errors.

        Args:
            settings: The settings to persist.
        """
        try:
            self._path.parent.mkdir(parents=True, exist_ok=True)
            payload = {
                "selected_camera_id": settings.selected_camera_id,
                "zoom_level": settings.zoom_level,
                "filter_mode": settings.filter_mode.value,
            }
            self._path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
            logger.debug("Settings saved to %s.", self._path)
        except OSError as exc:
            logger.warning("Could not save settings (%s).", exc)

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _parse(self, data: object) -> AppSettings:
        """Parse raw JSON *data* into :class:`AppSettings` with validation.

        Unknown or invalid keys fall back to defaults individually so a
        partially valid file is still useful.

        Args:
            data: Decoded JSON value (expected to be a mapping).

        Returns:
            Validated :class:`AppSettings`.
        """
        defaults = AppSettings()

        if not isinstance(data, dict):
            logger.warning("Settings file has unexpected format; using defaults.")
            return defaults

        camera_id: str | None = defaults.selected_camera_id
        raw_camera = data.get("selected_camera_id")
        if isinstance(raw_camera, str) or raw_camera is None:
            camera_id = raw_camera

        zoom: float = defaults.zoom_level
        raw_zoom = data.get("zoom_level")
        if isinstance(raw_zoom, (int, float)):
            clamped = float(raw_zoom)
            if defaults.ZOOM_MIN <= clamped <= defaults.ZOOM_MAX:
                zoom = clamped
            else:
                logger.warning(
                    "Persisted zoom %.2f out of range [%.1f, %.1f]; using default.",
                    clamped,
                    defaults.ZOOM_MIN,
                    defaults.ZOOM_MAX,
                )

        filter_mode: FilterMode = defaults.filter_mode
        raw_filter = data.get("filter_mode")
        if isinstance(raw_filter, str):
            try:
                filter_mode = FilterMode(raw_filter)
            except ValueError:
                logger.warning(
                    "Unknown filter mode %r in settings; using default.", raw_filter
                )

        return AppSettings(
            selected_camera_id=camera_id,
            zoom_level=zoom,
            filter_mode=filter_mode,
        )
