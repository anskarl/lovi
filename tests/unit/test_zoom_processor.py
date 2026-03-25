"""Unit tests for ZoomProcessor (FR-13, FR-14)."""

import numpy as np
import pytest

from lovi_core.zoom import ZOOM_MAX, ZOOM_MIN, ZOOM_STEP, clamp_zoom
from lovi_vision.zoom_processor import ZoomProcessor


def _solid_frame(
    h: int = 60, w: int = 80, color: tuple[int, int, int] = (100, 150, 200)
) -> np.ndarray:
    """Return an (H, W, 3) uint8 BGR frame filled with a solid colour."""
    frame = np.zeros((h, w, 3), dtype=np.uint8)
    frame[:] = color
    return frame


class TestZoomProcessorOutputShape:
    def test_output_same_shape_as_input(self) -> None:
        proc = ZoomProcessor()
        frame = _solid_frame(60, 80)
        result = proc.apply(frame, 2.0)
        assert result.shape == frame.shape

    def test_output_same_shape_at_max_zoom(self) -> None:
        proc = ZoomProcessor()
        frame = _solid_frame(60, 80)
        result = proc.apply(frame, ZOOM_MAX)
        assert result.shape == frame.shape

    def test_output_same_shape_at_min_zoom(self) -> None:
        proc = ZoomProcessor()
        frame = _solid_frame(60, 80)
        result = proc.apply(frame, ZOOM_MIN)
        assert result.shape == frame.shape


class TestZoomProcessorAtMinZoom:
    def test_returns_copy_not_original(self) -> None:
        proc = ZoomProcessor()
        frame = _solid_frame()
        result = proc.apply(frame, ZOOM_MIN)
        assert result is not frame

    def test_content_unchanged_at_1x(self) -> None:
        proc = ZoomProcessor()
        frame = _solid_frame(color=(42, 84, 126))
        result = proc.apply(frame, ZOOM_MIN)
        np.testing.assert_array_equal(result, frame)


class TestZoomProcessorDeterminism:
    def test_same_input_same_output(self) -> None:
        """FR-14: deterministic — same frame + level → same result."""
        proc = ZoomProcessor()
        frame = np.random.default_rng(0).integers(0, 255, (60, 80, 3), dtype=np.uint8)
        r1 = proc.apply(frame, 2.0)
        r2 = proc.apply(frame, 2.0)
        np.testing.assert_array_equal(r1, r2)

    def test_different_zoom_different_output(self) -> None:
        proc = ZoomProcessor()
        frame = np.random.default_rng(1).integers(0, 255, (60, 80, 3), dtype=np.uint8)
        r1 = proc.apply(frame, 2.0)
        r2 = proc.apply(frame, 4.0)
        assert not np.array_equal(r1, r2)


class TestZoomProcessorCentredCrop:
    def test_centre_pixel_preserved_at_even_zoom(self) -> None:
        """The centre pixel of the cropped region should dominate after upscale."""
        # Create a frame where the centre cell is distinctly coloured.
        frame = np.full((60, 80, 3), 50, dtype=np.uint8)
        # Paint a bright spot at the exact centre
        cy, cx = 30, 40
        frame[cy - 3 : cy + 3, cx - 3 : cx + 3] = [255, 0, 0]

        proc = ZoomProcessor()
        result = proc.apply(frame, 2.0)

        # The centre of the result should contain a red-ish pixel
        centre_pixel = result[cy, cx]
        assert centre_pixel[0] > 200  # strong red channel


class TestZoomProcessorInvalidInput:
    def test_raises_on_zoom_below_min(self) -> None:
        proc = ZoomProcessor()
        with pytest.raises(ValueError):
            proc.apply(_solid_frame(), 0.5)

    def test_raises_on_zoom_above_max(self) -> None:
        proc = ZoomProcessor()
        with pytest.raises(ValueError):
            proc.apply(_solid_frame(), 9.0)


class TestClampZoom:
    def test_clamp_below_min(self) -> None:
        assert clamp_zoom(0.0) == ZOOM_MIN

    def test_clamp_above_max(self) -> None:
        assert clamp_zoom(99.0) == ZOOM_MAX

    def test_within_range_unchanged(self) -> None:
        assert clamp_zoom(3.5) == 3.5

    def test_exact_min(self) -> None:
        assert clamp_zoom(ZOOM_MIN) == ZOOM_MIN

    def test_exact_max(self) -> None:
        assert clamp_zoom(ZOOM_MAX) == ZOOM_MAX

    def test_zoom_step_value(self) -> None:
        assert ZOOM_STEP == 0.5
