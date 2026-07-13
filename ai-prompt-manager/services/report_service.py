"""
report_service.py
==================

Business logic for generating human-readable text/Markdown reports
summarizing application state, built on top of DashboardService.
"""

from __future__ import annotations

from pathlib import Path

from utils.decorators import log_execution
from utils.exceptions import ExportError
from utils.file_handler import FileHandler
from utils.helpers import Helper
from utils.logger import get_logger

logger = get_logger(__name__)


class ReportService:
    """
    Service responsible for generating summary reports.
    """

    def __init__(self, dashboard_service, report_dir: Path) -> None:
        """
        Initialize the ReportService.

        Args:
            dashboard_service:
                DashboardService instance used to gather statistics.
            report_dir:
                Directory where generated reports are written.
        """
        self._dashboard_service = dashboard_service
        self._report_dir = report_dir
        FileHandler.ensure_directory(self._report_dir)

    @log_execution
    def build_summary_text(self) -> str:
        """
        Build a plain-text summary report as a string.
        """
        overview = self._dashboard_service.overview()
        top_categories = self._dashboard_service.top_categories()
        top_tags = self._dashboard_service.top_tags()
        distribution = self._dashboard_service.rating_distribution()

        lines: list[str] = []
        lines.append("AI PROMPT MANAGEMENT SYSTEM - SUMMARY REPORT")
        lines.append(f"Generated: {Helper.current_timestamp()}")
        lines.append("=" * 50)
        lines.append("")
        lines.append("OVERVIEW")
        lines.append("-" * 50)
        for key, value in overview.items():
            label = key.replace("_", " ").title()
            lines.append(f"{label}: {value}")
        lines.append("")
        lines.append("TOP CATEGORIES")
        lines.append("-" * 50)
        for name, count in top_categories:
            lines.append(f"{name}: {count} prompt(s)")
        lines.append("")
        lines.append("TOP TAGS")
        lines.append("-" * 50)
        for name, count in top_tags:
            lines.append(f"{name}: {count} use(s)")
        lines.append("")
        lines.append("RATING DISTRIBUTION")
        lines.append("-" * 50)
        for rating, count in sorted(distribution.items()):
            lines.append(f"{rating} star(s): {count}")
        return "\n".join(lines)

    @log_execution
    def generate_text_report(self, filename: str = "summary_report.txt") -> Path:
        """
        Generate and save a plain-text summary report.
        """
        path = self._report_dir / filename
        try:
            FileHandler.write_text(path, self.build_summary_text())
        except Exception as exc:
            raise ExportError(str(exc)) from exc
        logger.info("Generated report at '%s'.", path)
        return path

    @log_execution
    def generate_markdown_report(self, filename: str = "summary_report.md") -> Path:
        """
        Generate and save a Markdown summary report.
        """
        overview = self._dashboard_service.overview()
        top_categories = self._dashboard_service.top_categories()
        top_tags = self._dashboard_service.top_tags()
        distribution = self._dashboard_service.rating_distribution()

        lines: list[str] = ["# Summary Report", "", f"_Generated: {Helper.current_timestamp()}_", ""]
        lines.append("## Overview")
        for key, value in overview.items():
            label = key.replace("_", " ").title()
            lines.append(f"- **{label}:** {value}")
        lines.append("")
        lines.append("## Top Categories")
        for name, count in top_categories:
            lines.append(f"- {name}: {count} prompt(s)")
        lines.append("")
        lines.append("## Top Tags")
        for name, count in top_tags:
            lines.append(f"- {name}: {count} use(s)")
        lines.append("")
        lines.append("## Rating Distribution")
        for rating, count in sorted(distribution.items()):
            lines.append(f"- {rating} star(s): {count}")

        path = self._report_dir / filename
        try:
            FileHandler.write_text(path, "\n".join(lines))
        except Exception as exc:
            raise ExportError(str(exc)) from exc
        logger.info("Generated report at '%s'.", path)
        return path 