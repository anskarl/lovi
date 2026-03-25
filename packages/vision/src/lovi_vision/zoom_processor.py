"""Centre-crop and scale magnification (FR-13, FR-14)."""

import cv2
import numpy as np

from lovi_core.zoom import ZOOM_MAX, ZOOM_MIN, ZOOM_STEP  # noqa: F401
from lovi_core.zoom import clamp_zoom as clamp_zoom

__all__ = ["ZoomProcessor", "clamp_zoom", "ZOOM_MIN", "ZOOM_MAX", "ZOOM_STEP"]


class ZoomProcessor:
    """Apply magnification by cropping a centred region and scaling it up.

    The implementation is fully deterministic: given the same *frame* and
    *zoom_level* the output is always identical.  No internal state is
    accumulated across calls.

    The crop region is always centred on the frame.  At zoom level 1.0 the
    full frame is returned unchanged (after a copy to satisfy the no-alias
    contract).  At zoom level *z* the crop width is ``frame_width / z`` and
    the crop height is ``frame_height / z``, centred, then scaled back to the
    original frame dimensions using bicubic interpolation.
    """

    def apply(self, frame: np.ndarray, zoom_level: float) -> np.ndarray:
        """Return a magnified copy of *frame* at *zoom_level*.

        Args:
            frame: BGR image array with shape ``(H, W, 3)`` or ``(H, W)``.
            zoom_level: Magnification factor in the range [1.0, 8.0].

        Returns:
            Magnified frame with the same spatial dimensions as *frame*.

        Raises:
            ValueError: If *zoom_level* is outside [ZOOM_MIN, ZOOM_MAX].
        """
        if not (ZOOM_MIN <= zoom_level <= ZOOM_MAX):
            raise ValueError(
                f"zoom_level {zoom_level!r} is outside [{ZOOM_MIN}, {ZOOM_MAX}]."
            )

        h, w = frame.shape[:2]

        if zoom_level == ZOOM_MIN:
            return frame.copy()

        crop_w = max(1, int(round(w / zoom_level)))
        crop_h = max(1, int(round(h / zoom_level)))

        x0 = (w - crop_w) // 2
        y0 = (h - crop_h) // 2

        cropped = frame[y0 : y0 + crop_h, x0 : x0 + crop_w]
        return cv2.resize(cropped, (w, h), interpolation=cv2.INTER_CUBIC)
