"""Main application window (FR-10, FR-12, FR-25 to FR-28)."""

import logging
from typing import Protocol

import numpy as np
from PySide6.QtCore import QTimer, Slot
from PySide6.QtGui import QAction, QCloseEvent, QKeySequence
from PySide6.QtWidgets import (
    QMainWindow,
    QMessageBox,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from lovi_core.app_controller import AppController
from lovi_core.session_state import CameraStatus
from lovi_ui.control_panel import ControlPanel
from lovi_ui.preview_widget import PreviewWidget
from lovi_ui.shortcut_manager import ShortcutManager
from lovi_ui.status_bar_presenter import StatusBarPresenter


class _DispatcherProtocol(Protocol):
    """Minimal interface used by MainWindow to receive frames."""

    def take(self) -> np.ndarray | None:
        """Return and clear the latest frame, or ``None``."""
        ...


logger = logging.getLogger(__name__)

_WINDOW_TITLE = "Lovi"
_MIN_WIDTH = 900
_MIN_HEIGHT = 620
# Interval in milliseconds at which the UI polls the FrameDispatcher for new
# frames (FR-12).  30 ms ≈ 33 fps — hardware is the actual ceiling.
_FRAME_POLL_MS = 30


class MainWindow(QMainWindow):
    """Main application shell (FR-10, FR-25–FR-28).

    Responsibilities:
    - Arrange PreviewWidget and ControlPanel.
    - Start the controller after the window is shown.
    - Stop the controller and release resources on close.
    - Poll the FrameDispatcher and render new frames at ~33 fps.
    - Reflect session state changes in the status bar immediately.
    - Show error dialogs with retry / dismiss, with de-duplication (FR-28).

    Args:
        controller: Application controller that owns the runtime state machine.
        dispatcher: Optional frame dispatcher.  When provided, frames are
            polled from it on every timer tick.
    """

    def __init__(
        self,
        controller: AppController,
        dispatcher: _DispatcherProtocol | None = None,
    ) -> None:
        super().__init__()
        self._controller = controller
        self._dispatcher = dispatcher
        self._status_presenter = StatusBarPresenter()

        # Error de-duplication (FR-28): track the last error message shown
        # so that repeated identical failures don't spawn multiple dialogs.
        self._last_error_shown: str | None = None

        self._setup_window()
        self._setup_central_widget()
        self._setup_menu()
        self._shortcuts = ShortcutManager(self, controller)

        # Wire state-change notifications to the UI refresh slot.
        # The pipeline worker may call handle_pipeline_error from its thread;
        # we use invokeMethod to marshal it safely to the main thread.
        self._controller._on_state_changed = self._schedule_state_refresh

        # Frame poll timer (FR-12)
        self._frame_timer = QTimer(self)
        self._frame_timer.setInterval(_FRAME_POLL_MS)
        self._frame_timer.timeout.connect(self._poll_frame)

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def launch(self) -> None:
        """Show the window and start the application controller."""
        self.show()
        self._frame_timer.start()
        self._controller.start()
        self._control_panel.refresh(self._controller.available_devices)

    # ------------------------------------------------------------------
    # Qt overrides
    # ------------------------------------------------------------------

    def closeEvent(self, event: QCloseEvent) -> None:  # noqa: N802
        """Execute a clean shutdown on window close (FR-03)."""
        logger.info("Close event received — stopping controller.")
        self._frame_timer.stop()
        self._controller.stop()
        event.accept()

    # ------------------------------------------------------------------
    # Internal setup
    # ------------------------------------------------------------------

    def _setup_window(self) -> None:
        self.setWindowTitle(_WINDOW_TITLE)
        self.setMinimumSize(_MIN_WIDTH, _MIN_HEIGHT)
        self.resize(_MIN_WIDTH, _MIN_HEIGHT)

    def _setup_central_widget(self) -> None:
        central = QWidget()
        root_layout = QVBoxLayout(central)
        root_layout.setContentsMargins(8, 8, 8, 4)
        root_layout.setSpacing(6)

        # Preview area fills all available vertical space (FR-10).
        self._preview = PreviewWidget()
        root_layout.addWidget(self._preview, stretch=1)

        # Control panel sits below the preview and is always visible (FR-25).
        self._control_panel = ControlPanel(self._controller)
        self._control_panel.setSizePolicy(
            QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed
        )
        root_layout.addWidget(self._control_panel)

        self.setCentralWidget(central)

    def _setup_menu(self) -> None:
        menu_bar = self.menuBar()
        if menu_bar is None:
            return
        file_menu = menu_bar.addMenu("&File")
        if file_menu is None:
            return
        exit_action = QAction("E&xit", self)
        exit_action.setShortcut(QKeySequence("Ctrl+Q"))
        exit_action.setStatusTip("Exit Lovi")
        exit_action.triggered.connect(self.close)
        file_menu.addAction(exit_action)

    # ------------------------------------------------------------------
    # Frame polling (FR-11, FR-12)
    # ------------------------------------------------------------------

    @Slot()
    def _poll_frame(self) -> None:
        """Called by the frame timer; renders the latest frame if available."""
        if self._dispatcher is None:
            return
        frame = self._dispatcher.take()
        if frame is not None:
            self._preview.render_frame(frame)

    # ------------------------------------------------------------------
    # State-change handling (FR-27, FR-28)
    # ------------------------------------------------------------------

    def _schedule_state_refresh(self) -> None:
        """Marshal a state-change notification to the Qt main thread.

        This method may be called from the pipeline worker thread.
        ``QTimer.singleShot(0, ...)`` safely posts the call to the Qt event
        loop and is always executed on the main thread.
        """
        QTimer.singleShot(0, self._on_state_changed)

    @Slot()
    def _on_state_changed(self) -> None:
        """Refresh all UI elements that depend on session state (FR-27)."""
        state = self._controller.state

        # Status bar — immediate update (FR-27)
        status_text = self._status_presenter.format(state)
        self.statusBar().showMessage(status_text)

        # Preview placeholder when camera is not active (FR-10)
        if not state.is_camera_active:
            self._preview.update_placeholder(state)

        # Control panel filter highlight (FR-22)
        self._control_panel.sync_filter(state.filter_mode)

        # Repopulate camera list when devices may have changed
        self._control_panel.refresh(self._controller.available_devices)

        # Error dialog with de-duplication (FR-28)
        if state.camera_status is CameraStatus.ERROR and state.error_message:
            if state.error_message != self._last_error_shown:
                self._last_error_shown = state.error_message
                self._show_camera_error(state.error_message)
        else:
            # Reset de-dup guard when the error clears so a new error is shown
            self._last_error_shown = None

    def _show_camera_error(self, message: str) -> None:
        """Non-blocking error dialog with Retry / Dismiss (FR-28).

        The dialog does not block the preview of a still-active stream
        because camera errors mean no stream is active at this point.

        Args:
            message: Plain-language error description (FR-28).
        """
        dialog = QMessageBox(self)
        dialog.setWindowTitle("Camera Error")
        dialog.setText(message)
        dialog.setInformativeText(
            "Check that the camera is connected and not in use by another application."
        )
        dialog.setIcon(QMessageBox.Icon.Warning)
        retry_btn = dialog.addButton("Retry", QMessageBox.ButtonRole.AcceptRole)
        dialog.addButton("Dismiss", QMessageBox.ButtonRole.RejectRole)
        dialog.exec()

        if dialog.clickedButton() is retry_btn:
            self._last_error_shown = None  # allow the retry result to surface
            self._controller.retry_camera()
