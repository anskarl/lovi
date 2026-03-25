"""Application entry point — bootstraps all components and starts the Qt event loop."""

import logging
import sys

from PySide6.QtWidgets import QApplication

from lovi_core.app_controller import AppController
from lovi_core.settings_service import SettingsService
from lovi_platform.diagnostics_service import DiagnosticsService
from lovi_platform.platform_adapter import PlatformAdapter
from lovi_ui.main_window import MainWindow
from lovi_vision.camera_service import CameraService
from lovi_vision.device_discovery import DeviceDiscoveryService
from lovi_vision.frame_dispatcher import FrameDispatcher
from lovi_vision.frame_pipeline import FramePipeline

logging.basicConfig(
    level=logging.DEBUG,
    format="%(asctime)s %(levelname)-8s %(name)s — %(message)s",
    datefmt="%H:%M:%S",
)

logger = logging.getLogger(__name__)


def main() -> None:
    """Compose all components and launch the Lovi desktop application.

    Wiring order:
    1. Run startup diagnostics; abort on fatal failures.
    2. Construct platform services, domain services, pipeline.
    3. Construct the application controller.
    4. Construct the main window and hand it the controller + dispatcher.
    5. Enter the Qt event loop.
    """
    # ---- Platform and diagnostics ----------------------------------------
    platform = PlatformAdapter()
    diagnostics = DiagnosticsService(platform)
    report = diagnostics.run()

    if not report.is_healthy:
        missing = ", ".join(report.missing_dependencies)
        logger.critical("Cannot start: missing required packages: %s", missing)
        sys.exit(1)

    # ---- Qt application --------------------------------------------------
    app = QApplication(sys.argv)
    app.setApplicationName("Lovi")
    app.setApplicationVersion("0.1.0")

    # ---- Domain services -------------------------------------------------
    settings_service = SettingsService()
    camera_service = CameraService(
        backend=platform.preferred_camera_backend(),
        width=platform.default_capture_resolution()[0],
        height=platform.default_capture_resolution()[1],
    )
    discovery_service = DeviceDiscoveryService(
        backend=platform.preferred_camera_backend(),
    )

    # ---- Frame pipeline --------------------------------------------------
    dispatcher = FrameDispatcher()

    def _pipeline_error_handler(message: str) -> None:
        # Called on the worker thread — marshal to the main thread via the
        # controller's handle_pipeline_error, which calls _on_state_changed,
        # which uses QMetaObject.invokeMethod internally.
        controller.handle_pipeline_error(message)

    pipeline = FramePipeline(
        dispatcher=dispatcher,
        on_error=_pipeline_error_handler,
    )

    # ---- Application controller ------------------------------------------
    controller = AppController(
        settings_service=settings_service,
        camera_service=camera_service,
        discovery_service=discovery_service,
        pipeline=pipeline,
    )

    # ---- UI --------------------------------------------------------------
    window = MainWindow(controller, dispatcher=dispatcher)
    window.launch()

    # ---- Event loop ------------------------------------------------------
    exit_code = app.exec()
    logger.info("Qt event loop exited with code %d.", exit_code)
    sys.exit(exit_code)
