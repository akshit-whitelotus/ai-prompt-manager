"""
export_service.py
==================

Business logic for exporting prompts to various file formats.

Supported formats
------------------
- json  : Full fidelity export, optionally including version history.
- csv   : Tabular export suitable for spreadsheets.
- md    : Human-readable Markdown document.
- txt   : Plain-text document.
"""

from __future__ import annotations

from pathlib import Path

from models import Prompt
from utils.constants import EXPORT_CSV, EXPORT_JSON, EXPORT_MARKDOWN, EXPORT_TEXT
from utils.decorators import log_execution
from utils.exceptions import ExportError
from utils.file_handler import FileHandler
from utils.helpers import Helper
from utils.logger import get_logger

logger = get_logger(__name__)


class ExportService:
    """
    Service responsible for exporting prompts to disk in a variety of
    formats.
    """

    def __init__(self, export_dir: Path, *, include_versions: bool = True) -> None:
        """
        Initialize the ExportService.

        Args:
            export_dir:
                Directory where exported files are written.
            include_versions:
                Whether JSON exports include full version history.
        """
        self._export_dir = export_dir
        self._include_versions = include_versions
        FileHandler.ensure_directory(self._export_dir)

    def _resolve_path(self, filename: str) -> Path:
        """
        Resolve an export filename to a full path inside the export
        directory.
        """
        return self._export_dir / filename

    @log_execution
    def export_json(self, prompts: list[Prompt], filename: str) -> Path:
        """
        Export prompts as a JSON array.
        """
        path = self._resolve_path(filename)
        data = []
        for prompt in prompts:
            record = prompt.to_dict()
            if not self._include_versions:
                record.pop("versions", None)
            data.append(record)
        try:
            FileHandler.write_json(path, data)
        except Exception as exc:
            raise ExportError(str(exc)) from exc
        logger.info("Exported %d prompts to '%s'.", len(prompts), path)
        return path

    @log_execution
    def export_csv(self, prompts: list[Prompt], filename: str) -> Path:
        """
        Export prompts as CSV.

        Raises:
            ExportError:
                If there are no prompts to export.
        """
        if not prompts:
            raise ExportError("No prompts available to export.")
        path = self._resolve_path(filename)
        rows = [
            {
                "prompt_id": prompt.prompt_id,
                "title": prompt.title,
                "content": prompt.content,
                "category": prompt.category,
                "tags": ", ".join(prompt.tags),
                "rating": prompt.rating,
                "status": prompt.status,
                "is_favourite": Helper.yes_no(prompt.is_favourite),
                "is_pinned": Helper.yes_no(prompt.is_pinned),
                "created_by": prompt.created_by,
                "created_at": prompt.created_at,
                "updated_at": prompt.updated_at,
                "usage_count": prompt.usage_count,
                "view_count": prompt.view_count,
            }
            for prompt in prompts
        ]
        try:
            FileHandler.write_csv(path, rows)
        except Exception as exc:
            raise ExportError(str(exc)) from exc
        logger.info("Exported %d prompts to '%s'.", len(prompts), path)
        return path

    @log_execution
    def export_markdown(self, prompts: list[Prompt], filename: str) -> Path:
        """
        Export prompts as a Markdown document.
        """
        path = self._resolve_path(filename)
        lines = ["# Prompt Export", ""]
        for prompt in prompts:
            lines.append(f"## {prompt.title}")
            lines.append("")
            lines.append(f"- **Category:** {prompt.category}")
            lines.append(f"- **Tags:** {', '.join(prompt.tags) or 'None'}")
            lines.append(f"- **Rating:** {prompt.rating}/5")
            lines.append(f"- **Status:** {prompt.status}")
            lines.append(f"- **Created by:** {prompt.created_by}")
            lines.append(f"- **Created at:** {prompt.created_at}")
            lines.append("")
            lines.append("```")
            lines.append(prompt.content)
            lines.append("```")
            lines.append("")
        content = "\n".join(lines)
        try:
            FileHandler.write_text(path, content)
        except Exception as exc:
            raise ExportError(str(exc)) from exc
        logger.info("Exported %d prompts to '%s'.", len(prompts), path)
        return path

    @log_execution
    def export_text(self, prompts: list[Prompt], filename: str) -> Path:
        """
        Export prompts as a plain-text document.
        """
        path = self._resolve_path(filename)
        blocks = []
        for prompt in prompts:
            blocks.append(
                "\n".join(
                    [
                        f"Title: {prompt.title}",
                        f"Category: {prompt.category}",
                        f"Tags: {', '.join(prompt.tags) or 'None'}",
                        f"Rating: {prompt.rating}/5",
                        "Content:",
                        prompt.content,
                        "-" * 40,
                    ]
                )
            )
        content = "\n\n".join(blocks)
        try:
            FileHandler.write_text(path, content)
        except Exception as exc:
            raise ExportError(str(exc)) from exc
        logger.info("Exported %d prompts to '%s'.", len(prompts), path)
        return path

    @log_execution
    def export(self, prompts: list[Prompt], filename: str, export_format: str) -> Path:
        """
        Export prompts using the given format.

        Args:
            prompts:
                Prompts to export.
            filename:
                Destination filename (without directory).
            export_format:
                One of "json", "csv", "md", "txt".

        Raises:
            ExportError:
                If the format is unsupported.
        """
        handlers = {
            EXPORT_JSON: self.export_json,
            EXPORT_CSV: self.export_csv,
            EXPORT_MARKDOWN: self.export_markdown,
            EXPORT_TEXT: self.export_text,
        }
        handler = handlers.get(export_format)
        if handler is None:
            raise ExportError(f"Unsupported export format: {export_format}")
        return handler(prompts, filename)