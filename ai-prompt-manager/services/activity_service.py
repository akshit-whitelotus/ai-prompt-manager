"""
activity_service.py
====================

Business logic for recording and querying user activity.

Every meaningful action performed in the application (login, prompt
creation, deletion, export, etc.) can be recorded through this
service, producing an auditable activity log persisted as JSON.
"""

from __future__ import annotations

from pathlib import Path

from utils.decorators import log_execution
from utils.exceptions import ActivityLogError
from utils.file_handler import FileHandler
from utils.helpers import Helper
from utils.logger import get_logger

logger = get_logger(__name__)


class ActivityService:
    """
    Service responsible for recording and querying activity log
    entries.
    """

    def __init__(self, activity_file: Path, *, max_entries: int = 5000) -> None:
        """
        Initialize the ActivityService.

        Args:
            activity_file:
                Path to activity_log.json.
            max_entries:
                Maximum number of entries retained. Oldest entries
                are discarded once the limit is exceeded.
        """
        self._activity_file = activity_file
        self._max_entries = max_entries
        self._entries: list[dict[str, object]] = []
        self._load()

    def _load(self) -> None:
        """
        Load activity entries from disk.
        """
        if not self._activity_file.exists():
            self._entries = []
            self._save()
            return
        try:
            self._entries = FileHandler.read_json(self._activity_file)
        except Exception as exc:  # pragma: no cover - defensive
            raise ActivityLogError(str(exc)) from exc

    def _save(self) -> None:
        """
        Persist activity entries to disk.
        """
        FileHandler.write_json(self._activity_file, self._entries)

    @log_execution
    def log(
        self,
        username: str,
        action: str,
        details: str = "",
    ) -> dict[str, object]:
        """
        Record a new activity entry.

        Args:
            username:
                User performing the action.
            action:
                Short action identifier, e.g. "PROMPT_CREATED".
            details:
                Optional free-text description.

        Returns:
            The newly created entry.
        """
        entry: dict[str, object] = {
            "username": username,
            "action": action,
            "details": details,
            "timestamp": Helper.current_timestamp(),
        }
        self._entries.append(entry)
        if len(self._entries) > self._max_entries:
            self._entries = self._entries[-self._max_entries :]
        self._save()
        return entry

    @log_execution
    def all_entries(self) -> list[dict[str, object]]:
        """
        Return all activity entries, oldest first.
        """
        return list(self._entries)

    @log_execution
    def recent(self, limit: int = 20) -> list[dict[str, object]]:
        """
        Return the most recent activity entries, newest first.
        """
        return list(reversed(self._entries[-limit:]))

    @log_execution
    def for_user(self, username: str) -> list[dict[str, object]]:
        """
        Return all activity entries for a specific user.
        """
        return [entry for entry in self._entries if entry.get("username") == username]

    @log_execution
    def for_action(self, action: str) -> list[dict[str, object]]:
        """
        Return all activity entries matching a specific action.
        """
        return [entry for entry in self._entries if entry.get("action") == action]

    @log_execution
    def total_entries(self) -> int:
        """
        Return the total number of activity entries.
        """
        return len(self._entries)

    @log_execution
    def action_counts(self) -> dict[str, int]:
        """
        Return a count of entries grouped by action type.
        """
        counts: dict[str, int] = {}
        for entry in self._entries:
            action = str(entry.get("action", "UNKNOWN"))
            counts[action] = counts.get(action, 0) + 1
        return counts

    @log_execution
    def clear(self) -> None:
        """
        Remove all activity entries.
        """
        self._entries = []
        self._save()
        logger.info("Activity log cleared.")

    @log_execution
    def reload(self) -> None:
        """
        Reload activity entries from disk.
        """
        self._load()