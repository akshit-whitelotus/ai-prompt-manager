"""
version_service.py
===================

Business logic for managing prompt version history.

Every time a prompt's content, title, category, tags, rating or
favourite status changes, a new immutable Version snapshot can be
recorded against that prompt. This allows auditing, comparison, and
rollback of prompt changes over time.

Version history is stored directly on the Prompt object
(``Prompt.versions``) and is therefore persisted whenever the owning
PromptService saves prompts to disk. VersionService contains the
business rules for creating, comparing and restoring versions.
"""

from __future__ import annotations

from models import Prompt, Version
from utils.constants import MAX_VERSION_HISTORY
from utils.decorators import log_execution
from utils.exceptions import VersionError
from utils.logger import get_logger

logger = get_logger(__name__)


class VersionService:
    """
    Service responsible for creating and managing prompt version
    history.
    """

    def __init__(self, history_limit: int = MAX_VERSION_HISTORY) -> None:
        """
        Initialize the VersionService.

        Args:
            history_limit:
                Maximum number of versions retained per prompt.
                Oldest versions are discarded once the limit is
                exceeded.
        """
        self._history_limit = history_limit

    @log_execution
    def snapshot(self, prompt: Prompt, editor: str) -> Version:
        """
        Create a new version snapshot from the prompt's current state.
        """
        next_number = prompt.version_count + 1
        version = Version(
            version_number=next_number,
            prompt_id=prompt.prompt_id,
            title=prompt.title,
            content=prompt.content,
            category=prompt.category,
            tags=list(prompt.tags),
            rating=prompt.rating,
            is_favourite=prompt.is_favourite,
            editor=editor,
        )
        prompt.add_version(version)
        self._trim_history(prompt)
        logger.info(
            "Created version %d for prompt '%s'.",
            next_number,
            prompt.prompt_id,
        )
        return version

    def _trim_history(self, prompt: Prompt) -> None:
        """
        Discard the oldest versions once the history limit is
        exceeded.
        """
        if len(prompt.versions) > self._history_limit:
            overflow = len(prompt.versions) - self._history_limit
            del prompt.versions[:overflow]

    @log_execution
    def list_versions(self, prompt: Prompt) -> list[Version]:
        """
        Return all versions for a prompt, oldest first.
        """
        return list(prompt.versions)

    @log_execution
    def get_version(self, prompt: Prompt, version_number: int) -> Version:
        """
        Retrieve a specific version by number.

        Raises:
            VersionError
        """
        for version in prompt.versions:
            if version.version_number == version_number:
                return version
        raise VersionError(
            f"Version {version_number} not found for prompt "
            f"'{prompt.prompt_id}'."
        )

    @log_execution
    def restore_version(
        self, prompt: Prompt, version_number: int, editor: str
    ) -> Prompt:
        """
        Restore a prompt to a previous version.

        A new version snapshot of the *current* state is taken before
        the restore happens, and another snapshot is taken after the
        restore completes, so the operation is fully auditable and
        can itself be undone by restoring the newer version again.
        """
        target = self.get_version(prompt, version_number)
        self.snapshot(prompt, editor)
        prompt.title = target.title
        prompt.content = target.content
        prompt.category = target.category
        prompt.tags = list(target.tags)
        prompt.rating = target.rating
        prompt.is_favourite = target.is_favourite
        prompt.touch()
        self.snapshot(prompt, editor)
        logger.info(
            "Restored prompt '%s' to version %d.",
            prompt.prompt_id,
            version_number,
        )
        return prompt

    @log_execution
    def compare_versions(
        self, prompt: Prompt, first: int, second: int
    ) -> dict[str, tuple[object, object]]:
        """
        Compare two versions of a prompt field by field.

        Returns:
            Dictionary mapping field name to a tuple of
            (first_value, second_value) for every field that differs.
        """
        version_a = self.get_version(prompt, first)
        version_b = self.get_version(prompt, second)
        fields = ("title", "content", "category", "tags", "rating", "is_favourite")
        differences: dict[str, tuple[object, object]] = {}
        for field_name in fields:
            value_a = getattr(version_a, field_name)
            value_b = getattr(version_b, field_name)
            if value_a != value_b:
                differences[field_name] = (value_a, value_b)
        return differences

    @log_execution
    def latest_version(self, prompt: Prompt) -> Version | None:
        """
        Return the most recent version for a prompt, if any.
        """
        return prompt.latest_version

    @log_execution
    def version_count(self, prompt: Prompt) -> int:
        """
        Return the number of versions stored for a prompt.
        """
        return prompt.version_count

    @log_execution
    def clear_history(self, prompt: Prompt) -> int:
        """
        Remove all version history for a prompt.

        Returns:
            Number of versions removed.
        """
        removed = len(prompt.versions)
        prompt.versions.clear()
        return removed