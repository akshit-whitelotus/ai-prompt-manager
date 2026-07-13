"""
settings_service.py
====================

Business logic for reading and updating user-facing application
settings.

Settings are seeded from ``config.json`` on first run and then
persisted independently to ``data/settings.json`` so that user
overrides survive without mutating the shipped configuration file.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from utils.constants import CONFIG_FILE
from utils.decorators import log_execution
from utils.exceptions import InvalidConfigurationError
from utils.file_handler import FileHandler
from utils.helpers import Helper
from utils.logger import get_logger

logger = get_logger(__name__)


class SettingsService:
    """
    Service responsible for reading, updating and resetting
    application settings.
    """

    def __init__(self, settings_file: Path, config_file: Path = CONFIG_FILE) -> None:
        """
        Initialize the SettingsService.

        Args:
            settings_file:
                Path to data/settings.json (user overrides).
            config_file:
                Path to config.json (shipped defaults).
        """
        self._settings_file = settings_file
        self._config_file = config_file
        self._settings: dict[str, Any] = {}
        self._load()

    def _defaults(self) -> dict[str, Any]:
        """
        Load the default configuration shipped with the application.
        """
        if not self._config_file.exists():
            return {}
        with self._config_file.open("r", encoding="utf-8") as file:
            return json.load(file)

    def _load(self) -> None:
        """
        Load settings, seeding from defaults if no override file
        exists yet.
        """
        if not self._settings_file.exists() or FileHandler.read_json(
            self._settings_file
        ) in ({}, []):
            self._settings = self._defaults()
            self._save()
            return
        self._settings = FileHandler.read_json(self._settings_file)

    def _save(self) -> None:
        """
        Persist the current settings to disk.
        """
        FileHandler.write_json(self._settings_file, self._settings)

    @log_execution
    def all_settings(self) -> dict[str, Any]:
        """
        Return a copy of all settings.
        """
        return dict(self._settings)

    @log_execution
    def get(self, dotted_key: str, default: Any = None) -> Any:
        """
        Retrieve a setting value using dot-notation.

        Example:
            settings_service.get("prompt.default_category")
        """
        node: Any = self._settings
        for part in dotted_key.split("."):
            if not isinstance(node, dict) or part not in node:
                return default
            node = node[part]
        return node

    @log_execution
    def set(self, dotted_key: str, value: Any) -> None:
        """
        Update a setting value using dot-notation, creating
        intermediate dictionaries as needed.

        Raises:
            InvalidConfigurationError
        """
        parts = dotted_key.split(".")
        if not parts or not all(parts):
            raise InvalidConfigurationError(f"Invalid setting key: {dotted_key!r}")
        node = self._settings
        for part in parts[:-1]:
            node = node.setdefault(part, {})
            if not isinstance(node, dict):
                raise InvalidConfigurationError(
                    f"Cannot set nested key under non-dict value: {dotted_key!r}"
                )
        node[parts[-1]] = value
        self._save()
        logger.info("Setting '%s' updated to %r.", dotted_key, value)

    @log_execution
    def update(self, updates: dict[str, Any]) -> None:
        """
        Merge a dictionary of updates into the current settings.
        """
        self._settings = Helper.deep_merge(self._settings, updates)
        self._save()
        logger.info("Settings updated in bulk.")

    @log_execution
    def reset_to_defaults(self) -> None:
        """
        Discard all overrides and reload settings from config.json.
        """
        self._settings = self._defaults()
        self._save()
        logger.info("Settings reset to defaults.")

    @log_execution
    def reload(self) -> None:
        """
        Reload settings from disk.
        """
        self._load()

    @log_execution
    def save(self) -> None:
        """
        Force persistence of settings to disk.
        """
        self._save()