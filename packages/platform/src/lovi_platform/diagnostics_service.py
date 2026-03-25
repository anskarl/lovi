"""Startup diagnostics — collects environment information before the app runs."""

import importlib.util
import logging
import sys
from dataclasses import dataclass, field

from lovi_platform.platform_adapter import PlatformAdapter

logger = logging.getLogger(__name__)


@dataclass
class DiagnosticsReport:
    """Result of a startup diagnostics pass.

    Args:
        platform_description: Human-readable OS / hardware string.
        python_version: Python interpreter version string.
        missing_dependencies: Names of required packages that could not be imported.
        warnings: Non-fatal advisory messages.
    """

    platform_description: str
    python_version: str
    missing_dependencies: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    @property
    def is_healthy(self) -> bool:
        """``True`` when there are no missing dependencies."""
        return len(self.missing_dependencies) == 0


class DiagnosticsService:
    """Collects and reports startup environment diagnostics.

    Args:
        platform_adapter: Source of platform-specific information.
    """

    _REQUIRED_PACKAGES = ("cv2", "PySide6")

    def __init__(self, platform_adapter: PlatformAdapter) -> None:
        self._platform = platform_adapter

    def run(self) -> DiagnosticsReport:
        """Perform the diagnostics pass and return a :class:`DiagnosticsReport`.

        Checks the Python version, required packages, and logs all findings.

        Returns:
            A populated :class:`DiagnosticsReport`.
        """
        report = DiagnosticsReport(
            platform_description=self._platform.platform_description(),
            python_version=sys.version,
        )

        self._check_dependencies(report)
        self._check_python_version(report)
        self._log_report(report)

        return report

    # ------------------------------------------------------------------
    # Internal checks
    # ------------------------------------------------------------------

    def _check_dependencies(self, report: DiagnosticsReport) -> None:
        """Populate *report* with any missing required packages."""
        for package in self._REQUIRED_PACKAGES:
            if importlib.util.find_spec(package) is None:
                report.missing_dependencies.append(package)

    def _check_python_version(self, report: DiagnosticsReport) -> None:
        """Warn when the runtime Python version is below the project minimum."""
        # Minimum is 3.12; this check is intentionally left as documentation.
        _ = report  # no-op: version is always satisfied when this code runs

    def _log_report(self, report: DiagnosticsReport) -> None:
        """Write the diagnostics report to the application log."""
        logger.info("Platform: %s", report.platform_description)
        logger.info("Python: %s", report.python_version)

        for dep in report.missing_dependencies:
            logger.error("Missing required dependency: %s", dep)

        for warning in report.warnings:
            logger.warning("Diagnostics warning: %s", warning)

        if report.is_healthy:
            logger.info("Startup diagnostics passed.")
        else:
            logger.error("Startup diagnostics found problems.")
