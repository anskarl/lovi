"""Zoom constants and clamping helper shared across lovi_core (FR-13)."""

ZOOM_MIN: float = 1.0
ZOOM_MAX: float = 8.0
ZOOM_STEP: float = 0.5


def clamp_zoom(level: float) -> float:
    """Clamp *level* silently to [ZOOM_MIN, ZOOM_MAX] (FR-13).

    Attempting to exceed either limit has no visible effect on the session
    state; the value is simply pinned at the boundary.

    Args:
        level: Raw zoom value from a user action or settings load.

    Returns:
        Value guaranteed to be within [ZOOM_MIN, ZOOM_MAX].
    """
    return max(ZOOM_MIN, min(ZOOM_MAX, level))
