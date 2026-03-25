"""Display filter transformations: normal, grayscale, high-contrast."""

import cv2
import numpy as np

from lovi_core.models import FilterMode

# CLAHE parameters for high-contrast mode (FR-19).
# clipLimit caps the amplification to prevent noise blow-up.
# tileGridSize divides the frame into local regions for adaptive equalisation.
_CLAHE_CLIP_LIMIT = 2.0
_CLAHE_TILE_GRID = (8, 8)


class FilterEngine:
    """Apply named display transformations to a BGR frame (FR-17–FR-23).

    Each public method is a pure function of its inputs: same frame + same
    mode → same output, with no mutable state that accumulates across calls
    (FR-23).

    The CLAHE object is created once at construction and reused across frames
    for efficiency.  Its internal state is reset per-tile by OpenCV and does
    not bleed between frames; it satisfies FR-23's bounded-state exception.
    """

    def __init__(self) -> None:
        # A single CLAHE instance is safe to reuse; its per-tile histograms
        # are computed fresh on every apply() call.
        self._clahe = cv2.createCLAHE(
            clipLimit=_CLAHE_CLIP_LIMIT,
            tileGridSize=_CLAHE_TILE_GRID,
        )

    def apply(self, frame: np.ndarray, mode: FilterMode) -> np.ndarray:
        """Apply *mode* to *frame* and return the result (FR-20).

        The filter is applied to *frame* as received — the caller is
        responsible for passing the already-zoomed frame so that the
        enhancement is applied to exactly what the user sees (FR-20).

        Args:
            frame: BGR image array with shape ``(H, W, 3)``.
            mode: One of the three :class:`~lovi_core.models.FilterMode` members.

        Returns:
            Transformed BGR image with the same spatial dimensions as *frame*.
        """
        match mode:
            case FilterMode.NORMAL:
                return self._normal(frame)
            case FilterMode.GRAYSCALE:
                return self._grayscale(frame)
            case FilterMode.HIGH_CONTRAST:
                return self._high_contrast(frame)

    # ------------------------------------------------------------------
    # Filter implementations
    # ------------------------------------------------------------------

    def _normal(self, frame: np.ndarray) -> np.ndarray:
        """Return the frame unchanged (FR-17).

        A copy is returned so the caller always owns an independent buffer.
        """
        return frame.copy()

    def _grayscale(self, frame: np.ndarray) -> np.ndarray:
        """Convert to luminance-preserving greyscale and re-encode as BGR (FR-18).

        Uses the standard BT.601 luma coefficients embedded in cv2.COLOR_BGR2GRAY,
        which weights green most heavily and preserves relative brightness so
        that text/background contrast is retained after the conversion.
        """
        grey = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        return cv2.cvtColor(grey, cv2.COLOR_GRAY2BGR)

    def _high_contrast(self, frame: np.ndarray) -> np.ndarray:
        """Apply CLAHE to the luminance channel for contrast enhancement (FR-19).

        The frame is converted to LAB colour space, CLAHE is applied to the L
        channel only (luminance), then converted back to BGR.  This improves
        the separation between dark and light regions — including both
        dark-on-light and light-on-dark text — while keeping colours plausible.
        The result is deterministic given the same input frame (FR-23).
        """
        lab = cv2.cvtColor(frame, cv2.COLOR_BGR2LAB)
        l_channel, a_channel, b_channel = cv2.split(lab)
        l_eq = self._clahe.apply(l_channel)
        lab_eq = cv2.merge([l_eq, a_channel, b_channel])
        return cv2.cvtColor(lab_eq, cv2.COLOR_LAB2BGR)
