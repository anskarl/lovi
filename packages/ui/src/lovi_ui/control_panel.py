"""Always-visible control panel (FR-25)."""

import logging

from PySide6.QtWidgets import (
    QComboBox,
    QGroupBox,
    QHBoxLayout,
    QPushButton,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from lovi_core.app_controller import AppController
from lovi_core.models import CameraDevice, FilterMode

logger = logging.getLogger(__name__)

# Minimum button dimensions ensure comfortable use for low-vision users (FR-25).
_BTN_MIN_HEIGHT = 44
_BTN_MIN_WIDTH = 80


def _make_button(label: str) -> QPushButton:
    btn = QPushButton(label)
    btn.setMinimumHeight(_BTN_MIN_HEIGHT)
    btn.setMinimumWidth(_BTN_MIN_WIDTH)
    btn.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Fixed)
    return btn


class ControlPanel(QWidget):
    """Labelled controls for zoom, filter, and camera selection (FR-25).

    All controls delegate immediately to ``AppController``.
    No local state is maintained.

    Args:
        controller: Application controller that executes the user actions.
    """

    def __init__(
        self, controller: AppController, parent: QWidget | None = None
    ) -> None:
        super().__init__(parent)
        self._controller = controller
        self._setup_ui()

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def refresh(self, devices: list[CameraDevice]) -> None:
        """Repopulate the camera selector with *devices* (FR-06, FR-25).

        Preserves the currently selected item when the device id still exists
        in the updated list.

        Args:
            devices: Current list of discovered camera devices.
        """
        current_id = self._camera_combo.currentData()
        self._camera_combo.blockSignals(True)
        self._camera_combo.clear()
        for device in devices:
            self._camera_combo.addItem(device.display_name, userData=device.device_id)
        # Restore previously selected item if it's still present
        if current_id is not None:
            idx = self._camera_combo.findData(current_id)
            if idx >= 0:
                self._camera_combo.setCurrentIndex(idx)
        self._camera_combo.blockSignals(False)

    def sync_filter(self, mode: FilterMode) -> None:
        """Update button styles to reflect the currently active filter (FR-22).

        Args:
            mode: The filter mode now active.
        """
        self._btn_normal.setProperty("active", mode is FilterMode.NORMAL)
        self._btn_grayscale.setProperty("active", mode is FilterMode.GRAYSCALE)
        self._btn_high_contrast.setProperty("active", mode is FilterMode.HIGH_CONTRAST)
        for btn in (self._btn_normal, self._btn_grayscale, self._btn_high_contrast):
            btn.style().unpolish(btn)
            btn.style().polish(btn)

    # ------------------------------------------------------------------
    # Internal setup
    # ------------------------------------------------------------------

    def _setup_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(4, 4, 4, 4)
        root.setSpacing(6)
        root.addWidget(self._build_zoom_group())
        root.addWidget(self._build_filter_group())
        root.addWidget(self._build_camera_group())
        root.addStretch()

    def _build_zoom_group(self) -> QGroupBox:
        group = QGroupBox("Zoom")
        layout = QHBoxLayout(group)
        layout.setSpacing(4)

        self._btn_zoom_in = _make_button("Zoom In  +")
        self._btn_zoom_out = _make_button("Zoom Out  −")
        self._btn_zoom_reset = _make_button("Reset  1×")

        self._btn_zoom_in.clicked.connect(self._controller.zoom_in)
        self._btn_zoom_out.clicked.connect(self._controller.zoom_out)
        self._btn_zoom_reset.clicked.connect(self._controller.zoom_reset)

        layout.addWidget(self._btn_zoom_in)
        layout.addWidget(self._btn_zoom_out)
        layout.addWidget(self._btn_zoom_reset)
        return group

    def _build_filter_group(self) -> QGroupBox:
        group = QGroupBox("Filter")
        layout = QHBoxLayout(group)
        layout.setSpacing(4)

        self._btn_normal = _make_button("Normal")
        self._btn_grayscale = _make_button("Grayscale")
        self._btn_high_contrast = _make_button("High Contrast")

        self._btn_normal.clicked.connect(
            lambda: self._controller.set_filter(FilterMode.NORMAL)
        )
        self._btn_grayscale.clicked.connect(
            lambda: self._controller.set_filter(FilterMode.GRAYSCALE)
        )
        self._btn_high_contrast.clicked.connect(
            lambda: self._controller.set_filter(FilterMode.HIGH_CONTRAST)
        )

        layout.addWidget(self._btn_normal)
        layout.addWidget(self._btn_grayscale)
        layout.addWidget(self._btn_high_contrast)
        self.sync_filter(FilterMode.NORMAL)
        return group

    def _build_camera_group(self) -> QGroupBox:
        group = QGroupBox("Camera")
        layout = QHBoxLayout(group)
        layout.setSpacing(4)

        self._camera_combo = QComboBox()
        self._camera_combo.setMinimumHeight(_BTN_MIN_HEIGHT)
        self._camera_combo.setSizePolicy(
            QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed
        )
        self._camera_combo.currentIndexChanged.connect(self._on_camera_selected)

        layout.addWidget(self._camera_combo, stretch=1)
        return group

    # ------------------------------------------------------------------
    # Slots
    # ------------------------------------------------------------------

    def _on_camera_selected(self, index: int) -> None:
        device_id: str | None = self._camera_combo.itemData(index)
        if device_id is None:
            return
        if device_id != self._controller.state.selected_camera_id:
            logger.debug("User selected camera %r.", device_id)
            self._controller.select_camera(device_id)
