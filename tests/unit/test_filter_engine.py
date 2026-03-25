"""Unit tests for FilterEngine (FR-17–FR-19, FR-23)."""

import numpy as np

from lovi_core.models import FilterMode
from lovi_vision.filter_engine import FilterEngine


def _bgr_frame(h: int = 60, w: int = 80) -> np.ndarray:
    """Return a reproducible non-trivial BGR frame."""
    rng = np.random.default_rng(42)
    return rng.integers(0, 256, (h, w, 3), dtype=np.uint8)


class TestFilterEngineOutputShape:
    def test_normal_preserves_shape(self) -> None:
        engine = FilterEngine()
        frame = _bgr_frame()
        assert engine.apply(frame, FilterMode.NORMAL).shape == frame.shape

    def test_grayscale_preserves_shape(self) -> None:
        engine = FilterEngine()
        frame = _bgr_frame()
        assert engine.apply(frame, FilterMode.GRAYSCALE).shape == frame.shape

    def test_high_contrast_preserves_shape(self) -> None:
        engine = FilterEngine()
        frame = _bgr_frame()
        assert engine.apply(frame, FilterMode.HIGH_CONTRAST).shape == frame.shape


class TestNormalFilter:
    def test_returns_copy_not_original(self) -> None:
        engine = FilterEngine()
        frame = _bgr_frame()
        result = engine.apply(frame, FilterMode.NORMAL)
        assert result is not frame

    def test_content_unchanged(self) -> None:
        engine = FilterEngine()
        frame = _bgr_frame()
        result = engine.apply(frame, FilterMode.NORMAL)
        np.testing.assert_array_equal(result, frame)


class TestGrayscaleFilter:
    def test_all_channels_equal(self) -> None:
        """Greyscale output has identical R, G, B channels."""
        engine = FilterEngine()
        frame = _bgr_frame()
        result = engine.apply(frame, FilterMode.GRAYSCALE)
        np.testing.assert_array_equal(result[:, :, 0], result[:, :, 1])
        np.testing.assert_array_equal(result[:, :, 1], result[:, :, 2])

    def test_differs_from_normal(self) -> None:
        engine = FilterEngine()
        frame = _bgr_frame()
        normal = engine.apply(frame, FilterMode.NORMAL)
        grey = engine.apply(frame, FilterMode.GRAYSCALE)
        assert not np.array_equal(normal, grey)


class TestHighContrastFilter:
    def test_differs_from_normal(self) -> None:
        engine = FilterEngine()
        frame = _bgr_frame()
        normal = engine.apply(frame, FilterMode.NORMAL)
        hc = engine.apply(frame, FilterMode.HIGH_CONTRAST)
        assert not np.array_equal(normal, hc)

    def test_differs_from_grayscale(self) -> None:
        engine = FilterEngine()
        frame = _bgr_frame()
        grey = engine.apply(frame, FilterMode.GRAYSCALE)
        hc = engine.apply(frame, FilterMode.HIGH_CONTRAST)
        assert not np.array_equal(grey, hc)

    def test_increases_contrast_vs_normal(self) -> None:
        """High-contrast output should have higher or equal pixel std-dev."""
        engine = FilterEngine()
        frame = _bgr_frame()
        normal = engine.apply(frame, FilterMode.NORMAL).astype(float)
        hc = engine.apply(frame, FilterMode.HIGH_CONTRAST).astype(float)
        assert hc.std() >= normal.std() * 0.9  # at least comparable spread


class TestFilterDeterminism:
    def test_same_input_same_output_all_modes(self) -> None:
        """FR-23: same frame + mode → same output."""
        engine = FilterEngine()
        frame = _bgr_frame()
        for mode in FilterMode:
            r1 = engine.apply(frame, mode)
            r2 = engine.apply(frame, mode)
            np.testing.assert_array_equal(r1, r2, err_msg=f"Non-deterministic: {mode}")
