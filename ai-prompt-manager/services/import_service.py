"""
import_service.py
==================

Business logic for importing prompts from external JSON files.

The import service reads a JSON file containing a list of prompt
dictionaries and creates prompts through the PromptService, so all of
the normal validation, category/tag bookkeeping and versioning rules
are applied consistently.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from utils.decorators import log_execution
from utils.exceptions import ImportErrorCustom, ValidationError
from utils.file_handler import FileHandler
from utils.logger import get_logger
from utils.validators import Validator

logger = get_logger(__name__)


class ImportService:
    """
    Service responsible for importing prompts from JSON files.
    """

    REQUIRED_FIELDS = ("title", "content")

    def __init__(self, prompt_service) -> None:
        """
        Initialize the ImportService.

        Args:
            prompt_service:
                PromptService instance used to create imported
                prompts.
        """
        self._prompt_service = prompt_service

    @staticmethod
    def _validate_json_source(path: Path) -> None:
        """
        Validate that the supplied path points to a JSON file.

        Raises:
            ImportErrorCustom
        """
        if not Validator.is_valid_json_filename(path.name):
            raise ImportErrorCustom(f"'{path.name}' is not a JSON file.")
        if not path.exists():
            raise ImportErrorCustom(f"Import file '{path}' does not exist.")

    @log_execution
    def import_from_json(
        self,
        path: Path,
        username: str,
        *,
        skip_duplicates: bool = True,
    ) -> dict[str, Any]:
        """
        Import prompts from a JSON file.

        Args:
            path:
                Source JSON file. Must contain a list of prompt-like
                dictionaries with at least "title" and "content".
            username:
                Username to attribute imported prompts to.
            skip_duplicates:
                If True, prompts whose title already exists are
                skipped rather than raising an error.

        Returns:
            Summary dictionary with counts of imported, skipped and
            failed records, plus a list of error messages.

        Raises:
            ImportErrorCustom
        """
        self._validate_json_source(path)
        try:
            raw_data = FileHandler.read_json(path)
        except Exception as exc:
            raise ImportErrorCustom(f"Unable to read import file: {exc}") from exc

        if not isinstance(raw_data, list):
            raise ImportErrorCustom("Import file must contain a JSON array of prompts.")

        imported = 0
        skipped = 0
        failed = 0
        errors: list[str] = []

        for index, record in enumerate(raw_data):
            try:
                self._import_record(record, username, skip_duplicates)
                imported += 1
            except _SkippedRecord:
                skipped += 1
            except (ValidationError, ImportErrorCustom) as exc:
                failed += 1
                errors.append(f"Record {index}: {exc}")

        logger.info(
            "Import complete: %d imported, %d skipped, %d failed.",
            imported,
            skipped,
            failed,
        )

        return {
            "imported": imported,
            "skipped": skipped,
            "failed": failed,
            "errors": errors,
        }

    def _import_record(
        self, record: dict[str, Any], username: str, skip_duplicates: bool
    ) -> None:
        """
        Import a single prompt record.

        Raises:
            _SkippedRecord:
                If the record is a duplicate and skip_duplicates is
                True.
            ValidationError:
                If required fields are missing or invalid.
        """
        if not isinstance(record, dict):
            raise ValidationError("Prompt record must be an object.")

        for field_name in self.REQUIRED_FIELDS:
            if not record.get(field_name):
                raise ValidationError(f"Missing required field '{field_name}'.")

        title = str(record["title"]).strip()

        if skip_duplicates and self._prompt_service.title_exists(title):
            raise _SkippedRecord()

        self._prompt_service.create_prompt(
            title=title,
            content=str(record["content"]),
            created_by=username,
            category=str(record.get("category", "General")),
            tags=list(record.get("tags", [])),
            rating=int(record.get("rating", 1)),
        )

    @log_execution
    def preview_import(self, path: Path) -> list[dict[str, Any]]:
        """
        Read and return the raw contents of an import file without
        creating any prompts. Useful for previewing before import.
        """
        self._validate_json_source(path)
        data = FileHandler.read_json(path)
        if not isinstance(data, list):
            raise ImportErrorCustom("Import file must contain a JSON array of prompts.")
        return data


class _SkippedRecord(Exception):
    """
    Internal sentinel used to signal that a record was intentionally
    skipped (e.g. it was a duplicate).
    """