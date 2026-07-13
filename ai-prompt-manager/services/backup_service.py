"""
backup_service.py
==================

Business logic for backing up and restoring application data.

A backup is a timestamped folder under the backup directory
containing a copy of every file in the data directory. Backups can be
listed, restored, and pruned according to a configurable retention
limit.
"""

from __future__ import annotations

import shutil
from pathlib import Path

from utils.decorators import log_execution
from utils.exceptions import BackupError, RestoreError
from utils.file_handler import FileHandler
from utils.helpers import Helper
from utils.logger import get_logger

logger = get_logger(__name__)


class BackupService:
    """
    Service responsible for creating, listing, restoring and pruning
    application backups.
    """

    def __init__(
        self,
        data_dir: Path,
        backup_dir: Path,
        *,
        max_backups: int = 20,
    ) -> None:
        """
        Initialize the BackupService.

        Args:
            data_dir:
                Directory containing the live application data.
            backup_dir:
                Directory where backups are stored.
            max_backups:
                Maximum number of backups retained.
        """
        self._data_dir = data_dir
        self._backup_dir = backup_dir
        self._max_backups = max_backups
        FileHandler.ensure_directory(self._backup_dir)

    @log_execution
    def create_backup(self, label: str | None = None) -> Path:
        """
        Create a new backup of the data directory.

        Args:
            label:
                Optional human-readable label appended to the backup
                folder name.

        Returns:
            Path to the newly created backup folder.

        Raises:
            BackupError
        """
        timestamp = Helper.current_timestamp().replace(":", "-").replace(" ", "_")
        folder_name = f"backup_{timestamp}" + (f"_{label}" if label else "")
        destination = self._backup_dir / folder_name
        try:
            if not self._data_dir.exists():
                raise BackupError(f"Data directory '{self._data_dir}' does not exist.")
            shutil.copytree(self._data_dir, destination)
        except OSError as exc:
            raise BackupError(str(exc)) from exc
        logger.info("Created backup at '%s'.", destination)
        self._prune_backups()
        return destination

    def _prune_backups(self) -> None:
        """
        Remove the oldest backups once the retention limit is
        exceeded.
        """
        backups = self.list_backups()
        if len(backups) <= self._max_backups:
            return
        overflow = backups[: len(backups) - self._max_backups]
        for backup in overflow:
            shutil.rmtree(backup, ignore_errors=True)
            logger.info("Pruned old backup '%s'.", backup)

    @log_execution
    def list_backups(self) -> list[Path]:
        """
        Return all backup folders, oldest first.
        """
        if not self._backup_dir.exists():
            return []
        return sorted(
            (item for item in self._backup_dir.iterdir() if item.is_dir()),
            key=lambda item: item.name,
        )

    @log_execution
    def restore_backup(self, backup_path: Path) -> None:
        """
        Restore application data from a backup folder.

        The existing data directory is completely replaced.

        Args:
            backup_path:
                Backup folder to restore from.

        Raises:
            RestoreError
        """
        if not backup_path.exists() or not backup_path.is_dir():
            raise RestoreError(f"Backup '{backup_path}' does not exist.")
        try:
            if self._data_dir.exists():
                shutil.rmtree(self._data_dir)
            shutil.copytree(backup_path, self._data_dir)
        except OSError as exc:
            raise RestoreError(str(exc)) from exc
        logger.info("Restored data from backup '%s'.", backup_path)

    @log_execution
    def delete_backup(self, backup_path: Path) -> None:
        """
        Permanently delete a backup folder.
        """
        if not backup_path.exists():
            raise BackupError(f"Backup '{backup_path}' does not exist.")
        shutil.rmtree(backup_path, ignore_errors=True)
        logger.info("Deleted backup '%s'.", backup_path)

    @log_execution
    def latest_backup(self) -> Path | None:
        """
        Return the most recent backup, if any.
        """
        backups = self.list_backups()
        return backups[-1] if backups else None

    @log_execution
    def total_backups(self) -> int:
        """
        Return the total number of stored backups.
        """
        return len(self.list_backups())