"""
search_service.py
==================

Business logic for searching prompts and maintaining search history.

Responsibilities
----------------
- Keyword search across title, content and tags
- Regular-expression search
- Filtering by category, tag, rating, status and favourite/pinned
- Persisting and retrieving search history

Persistence for search history is handled through JSON using
FileHandler.
"""

from __future__ import annotations

import re
from pathlib import Path

from models import Prompt
from utils.constants import DEFAULT_HISTORY_LIMIT
from utils.decorators import benchmark, log_execution
from utils.exceptions import InvalidRegexError
from utils.file_handler import FileHandler
from utils.helpers import Helper
from utils.logger import get_logger

logger = get_logger(__name__)


class SearchService:
    """
    Service responsible for searching prompts and tracking search
    history.
    """

    def __init__(
        self,
        history_file: Path,
        *,
        save_history: bool = True,
        history_limit: int = DEFAULT_HISTORY_LIMIT,
    ) -> None:
        """
        Initialize the SearchService.

        Args:
            history_file:
                Path to the search_history.json file.
            save_history:
                Whether searches should be recorded.
            history_limit:
                Maximum number of history entries retained.
        """
        self._history_file = history_file
        self._save_history = save_history
        self._history_limit = history_limit
        self._history: list[dict[str, object]] = []
        self._load_history()

    def _load_history(self) -> None:
        """
        Load search history from disk.
        """
        if not self._history_file.exists():
            self._history = []
            self._save_history_to_disk()
            return
        self._history = FileHandler.read_json(self._history_file)

    def _save_history_to_disk(self) -> None:
        """
        Persist search history to disk.
        """
        FileHandler.write_json(self._history_file, self._history)

    def _record(self, query: str, result_count: int, username: str) -> None:
        """
        Record a search in the history log, respecting the
        configured history limit.
        """
        if not self._save_history:
            return
        entry = {
            "query": query,
            "result_count": result_count,
            "username": username,
            "timestamp": Helper.current_timestamp(),
        }
        self._history.append(entry)
        if len(self._history) > self._history_limit:
            self._history = self._history[-self._history_limit :]
        self._save_history_to_disk()

    @benchmark
    @log_execution
    def search(
        self,
        prompts: list[Prompt],
        query: str,
        *,
        case_sensitive: bool = False,
        username: str = "system",
    ) -> list[Prompt]:
        """
        Perform a keyword search across title, content and tags.

        Args:
            prompts:
                Prompts to search over.
            query:
                Search keyword(s).
            case_sensitive:
                Whether the match should be case-sensitive.
            username:
                User performing the search, recorded in history.

        Returns:
            Matching prompts, most recently updated first.
        """
        needle = query if case_sensitive else query.lower()
        matches: list[Prompt] = []
        for prompt in prompts:
            haystack = " ".join(
                [prompt.title, prompt.content, " ".join(prompt.tags), prompt.category]
            )
            if not case_sensitive:
                haystack = haystack.lower()
            if needle in haystack:
                matches.append(prompt)
        matches.sort(key=lambda item: item.updated_at, reverse=True)
        self._record(query, len(matches), username)
        return matches

    @log_execution
    def regex_search(
        self,
        prompts: list[Prompt],
        pattern: str,
        *,
        username: str = "system",
    ) -> list[Prompt]:
        """
        Search prompt content using a regular expression.

        Raises:
            InvalidRegexError
        """
        try:
            compiled = re.compile(pattern, re.IGNORECASE)
        except re.error as exc:
            raise InvalidRegexError(f"Invalid regular expression: {exc}") from exc
        matches = [
            prompt
            for prompt in prompts
            if compiled.search(prompt.content) or compiled.search(prompt.title)
        ]
        self._record(pattern, len(matches), username)
        return matches

    @log_execution
    def filter_by_category(self, prompts: list[Prompt], category: str) -> list[Prompt]:
        """
        Filter prompts by category (case-insensitive).
        """
        category = category.lower()
        return [prompt for prompt in prompts if prompt.category.lower() == category]

    @log_execution
    def filter_by_tag(self, prompts: list[Prompt], tag: str) -> list[Prompt]:
        """
        Filter prompts containing a specific tag (case-insensitive).
        """
        tag = tag.lower()
        return [
            prompt
            for prompt in prompts
            if tag in (existing.lower() for existing in prompt.tags)
        ]

    @log_execution
    def filter_by_rating(
        self, prompts: list[Prompt], minimum_rating: int
    ) -> list[Prompt]:
        """
        Filter prompts with a rating greater than or equal to
        `minimum_rating`.
        """
        return [prompt for prompt in prompts if prompt.rating >= minimum_rating]

    @log_execution
    def filter_by_status(self, prompts: list[Prompt], status: str) -> list[Prompt]:
        """
        Filter prompts by status (Active / Archived / Trash).
        """
        return [prompt for prompt in prompts if prompt.status == status]

    @log_execution
    def favourites(self, prompts: list[Prompt]) -> list[Prompt]:
        """
        Return favourite prompts.
        """
        return [prompt for prompt in prompts if prompt.is_favourite]

    @log_execution
    def pinned(self, prompts: list[Prompt]) -> list[Prompt]:
        """
        Return pinned prompts.
        """
        return [prompt for prompt in prompts if prompt.is_pinned]

    @log_execution
    def advanced_search(
        self,
        prompts: list[Prompt],
        *,
        keyword: str | None = None,
        category: str | None = None,
        tag: str | None = None,
        minimum_rating: int | None = None,
        status: str | None = None,
        favourites_only: bool = False,
        username: str = "system",
    ) -> list[Prompt]:
        """
        Combine multiple filters into a single search operation.
        """
        results = prompts
        if keyword:
            results = self.search(results, keyword, username=username)
        if category:
            results = self.filter_by_category(results, category)
        if tag:
            results = self.filter_by_tag(results, tag)
        if minimum_rating is not None:
            results = self.filter_by_rating(results, minimum_rating)
        if status:
            results = self.filter_by_status(results, status)
        if favourites_only:
            results = self.favourites(results)
        return results

    @log_execution
    def recent_searches(self, limit: int = 10) -> list[dict[str, object]]:
        """
        Return the most recent search history entries.
        """
        return list(reversed(self._history[-limit:]))

    @log_execution
    def popular_queries(self, limit: int = 10) -> list[tuple[str, int]]:
        """
        Return the most frequently searched queries.
        """
        counts: dict[str, int] = {}
        for entry in self._history:
            query = str(entry.get("query", ""))
            counts[query] = counts.get(query, 0) + 1
        ordered = sorted(counts.items(), key=lambda item: item[1], reverse=True)
        return ordered[:limit]

    @log_execution
    def clear_history(self) -> None:
        """
        Clear all search history.
        """
        self._history = []
        self._save_history_to_disk()
        logger.info("Search history cleared.")

    @log_execution
    def total_searches(self) -> int:
        """
        Return the total number of recorded searches.
        """
        return len(self._history)