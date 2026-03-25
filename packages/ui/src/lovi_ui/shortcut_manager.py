"""Centralised keyboard shortcut registration (FR-26)."""

import logging

from PySide6.QtGui import QKeySequence, QShortcut
from PySide6.QtWidgets import QWidget

from lovi_core.app_controller import AppController
from lovi_core.models import FilterMode

logger = logging.getLogger(__name__)

# The full shortcut table from FR-26.  Defined here as a module-level constant
# so the complete set can be inspected and modified in one place without
# searching across widget code (FR-26).
SHORTCUT_TABLE: dict[str, str] = {
    "zoom_in_plus": "+",
    "zoom_in_equal": "=",
    "zoom_out": "-",
    "zoom_reset": "0",
    "filter_normal": "1",
    "filter_grayscale": "2",
    "filter_high_contrast": "3",
    "exit": "Ctrl+Q",
}


class ShortcutManager:
    """Registers all application shortcuts on a parent widget (FR-26).

    All shortcuts are active whenever *parent* has window focus.  They do not
    require the control panel to be visible or focused (FR-26).

    Args:
        parent: The main window widget that owns the shortcut scope.
        controller: Application controller that executes the actions.
    """

    def __init__(self, parent: QWidget, controller: AppController) -> None:
        self._parent = parent
        self._controller = controller
        self._shortcuts: list[QShortcut] = []
        self._register_all()

    # ------------------------------------------------------------------
    # Internal setup
    # ------------------------------------------------------------------

    def _register_all(self) -> None:
        """Create and register every shortcut from SHORTCUT_TABLE."""
        bindings: list[tuple[str, object]] = [
            (SHORTCUT_TABLE["zoom_in_plus"], self._controller.zoom_in),
            (SHORTCUT_TABLE["zoom_in_equal"], self._controller.zoom_in),
            (SHORTCUT_TABLE["zoom_out"], self._controller.zoom_out),
            (SHORTCUT_TABLE["zoom_reset"], self._controller.zoom_reset),
            (
                SHORTCUT_TABLE["filter_normal"],
                lambda: self._controller.set_filter(FilterMode.NORMAL),
            ),
            (
                SHORTCUT_TABLE["filter_grayscale"],
                lambda: self._controller.set_filter(FilterMode.GRAYSCALE),
            ),
            (
                SHORTCUT_TABLE["filter_high_contrast"],
                lambda: self._controller.set_filter(FilterMode.HIGH_CONTRAST),
            ),
            # Exit is registered on the window via QAction in MainWindow;
            # we register it here too so it is documented in one place.
            (SHORTCUT_TABLE["exit"], self._parent.close),
        ]

        for key_str, slot in bindings:
            shortcut = QShortcut(QKeySequence(key_str), self._parent)
            shortcut.activated.connect(slot)
            self._shortcuts.append(shortcut)
            logger.debug("Registered shortcut %r.", key_str)
