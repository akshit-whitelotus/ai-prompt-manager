"""
tag_service.py
==============

Business logic for managing reusable prompt tags.

Responsibilities
----------------
- Create tags
- Rename tags
- Delete tags
- Merge tags
- Track usage counts
- Provide tag suggestions
- Maintain tag statistics

Persistence is handled through JSON using FileHandler.
"""

from __future__ import annotations

from pathlib import Path
from typing import Optional

from models import Tag
from utils.decorators import log_execution
from utils.exceptions import (
    DuplicatePromptError,
    TagNotFoundError,
    ValidationError,
)
from utils.file_handler import FileHandler
from utils.logger import get_logger
from utils.validators import Validator

logger = get_logger(__name__)


class TagService:
    """
    Business service responsible for managing tags.
    """

    def __init__(
        self,
        tags_file: Path,
    ) -> None:
        """
        Initialize the TagService.

        Args:
            tags_file:
                Path to the JSON file storing tags.
        """
        self._tags_file = tags_file
        self._tags: list[Tag] = []

        self._load_tags()

    # ==========================================================
    # Persistence
    # ==========================================================

    def _load_tags(self) -> None:
        """
        Load all tags from disk.
        """
        if not self._tags_file.exists():
            self._tags = []
            self._save_tags()
            return

        data = FileHandler.read_json(
            self._tags_file
        )

        self._tags = [
            Tag.from_dict(item)
            for item in data
        ]

    def _save_tags(self) -> None:
        """
        Save all tags to disk.
        """
        FileHandler.write_json(
            self._tags_file,
            [
                tag.to_dict()
                for tag in self._tags
            ],
        )

    # ==========================================================
    # Lookup Helpers
    # ==========================================================

    def _find_tag(
        self,
        name: str,
    ) -> Optional[Tag]:
        """
        Find a tag by name.

        Search is case-insensitive.
        """
        name = name.strip().lower()

        for tag in self._tags:
            if tag.name.lower() == name:
                return tag

        return None

    @log_execution
    def get_tag(
        self,
        name: str,
    ) -> Tag:
        """
        Retrieve a tag.

        Raises:
            TagNotFoundError
        """
        tag = self._find_tag(name)

        if tag is None:
            raise TagNotFoundError(
                f"Tag '{name}' not found."
            )

        return tag

    def tag_exists(
        self,
        name: str,
    ) -> bool:
        """
        Determine whether a tag exists.
        """
        return self._find_tag(name) is not None

    # ==========================================================
    # Validation
    # ==========================================================

    def _validate_tag(
        self,
        name: str,
    ) -> None:
        """
        Validate a tag name.
        """
        if not Validator.is_valid_tag(name):
            raise ValidationError(
                "Invalid tag name."
            )

    # ==========================================================
    # CRUD
    # ==========================================================

    @log_execution
    def create_tag(
        self,
        name: str,
    ) -> Tag:
        """
        Create a new tag.

        Args:
            name:
                Tag name.

        Returns:
            Newly created Tag.

        Raises:
            ValidationError
            DuplicatePromptError
        """
        name = name.strip()

        self._validate_tag(name)

        if self.tag_exists(name):
            raise DuplicatePromptError(
                f"Tag '{name}' already exists."
            )

        tag = Tag(name=name)

        self._tags.append(tag)

        self._save_tags()

        logger.info(
            "Created tag '%s'.",
            name,
        )

        return tag

    @log_execution
    def list_tags(
        self,
    ) -> list[Tag]:
        """
        Return all tags sorted alphabetically.
        """
        return sorted(
            self._tags,
            key=lambda tag: tag.name.lower(),
        )

    @log_execution
    def total_tags(self) -> int:
        """
        Return the total number of tags.
        """
        return len(self._tags)

    @log_execution
    def active_tags(
        self,
    ) -> list[Tag]:
        """
        Return all active tags.
        """
        return [
            tag
            for tag in self._tags
            if tag.is_active
        ]

    @log_execution
    def inactive_tags(
        self,
    ) -> list[Tag]:
        """
        Return all inactive tags.
        """
        return [
            tag
            for tag in self._tags
            if not tag.is_active
        ]

    # ==========================================================
    # Usage Statistics
    # ==========================================================

    @log_execution
    def increment_usage(
        self,
        tag_name: str,
    ) -> None:
        """
        Increase a tag's usage count.
        """
        tag = self.get_tag(tag_name)

        tag.increment_usage()

        self._save_tags()

    @log_execution
    def decrement_usage(
        self,
        tag_name: str,
    ) -> None:
        """
        Decrease a tag's usage count.
        """
        tag = self.get_tag(tag_name)

        tag.decrement_usage()

        self._save_tags()

    @log_execution
    def reset_usage(
        self,
        tag_name: str,
    ) -> None:
        """
        Reset a tag's usage count.
        """
        tag = self.get_tag(tag_name)

        tag.reset_usage()

        self._save_tags()
        # ==========================================================
    # Update Operations
    # ==========================================================

    @log_execution
    def rename_tag(
        self,
        old_name: str,
        new_name: str,
    ) -> Tag:
        """
        Rename an existing tag.

        Args:
            old_name:
                Current tag name.

            new_name:
                New tag name.

        Returns:
            Updated Tag.

        Raises:
            TagNotFoundError
            ValidationError
            DuplicatePromptError
        """
        tag = self.get_tag(old_name)

        new_name = new_name.strip()

        self._validate_tag(new_name)

        existing = self._find_tag(new_name)

        if (
            existing is not None
            and existing.tag_id != tag.tag_id
        ):
            raise DuplicatePromptError(
                f"Tag '{new_name}' already exists."
            )

        tag.rename(new_name)

        self._save_tags()

        logger.info(
            "Renamed tag '%s' to '%s'.",
            old_name,
            new_name,
        )

        return tag

    # ==========================================================
    # Delete Operations
    # ==========================================================

    @log_execution
    def delete_tag(
        self,
        tag_name: str,
        force: bool = False,
    ) -> None:
        """
        Delete a tag.

        Args:
            tag_name:
                Tag to delete.

            force:
                If False, tags currently in use
                cannot be deleted.
        """
        tag = self.get_tag(tag_name)

        if tag.usage_count > 0 and not force:
            raise ValidationError(
                "Tag is currently in use."
            )

        self._tags.remove(tag)

        self._save_tags()

        logger.info(
            "Deleted tag '%s'.",
            tag_name,
        )

    # ==========================================================
    # Activation
    # ==========================================================

    @log_execution
    def activate_tag(
        self,
        tag_name: str,
    ) -> None:
        """
        Activate a tag.
        """
        tag = self.get_tag(tag_name)

        tag.activate()

        self._save_tags()

    @log_execution
    def deactivate_tag(
        self,
        tag_name: str,
    ) -> None:
        """
        Deactivate a tag.
        """
        tag = self.get_tag(tag_name)

        tag.deactivate()

        self._save_tags()

    # ==========================================================
    # Query Operations
    # ==========================================================

    @log_execution
    def search_tags(
        self,
        keyword: str,
    ) -> list[Tag]:
        """
        Search tags by partial match.
        """
        keyword = keyword.lower().strip()

        return [
            tag
            for tag in self._tags
            if keyword in tag.name.lower()
        ]

    @log_execution
    def popular_tags(
        self,
        minimum_usage: int = 10,
    ) -> list[Tag]:
        """
        Return tags whose usage count is at least
        'minimum_usage'.

        Results are ordered by descending usage.
        """
        return sorted(
            (
                tag
                for tag in self._tags
                if tag.usage_count >= minimum_usage
            ),
            key=lambda tag: tag.usage_count,
            reverse=True,
        )

    @log_execution
    def unused_tags(self) -> list[Tag]:
        """
        Return tags that are not assigned
        to any prompt.
        """
        return [
            tag
            for tag in self._tags
            if tag.is_unused
        ]

    @log_execution
    def tag_names(self) -> list[str]:
        """
        Return all tag names sorted alphabetically.
        """
        return sorted(
            (
                tag.name
                for tag in self._tags
            ),
            key=str.lower,
        )

    # ==========================================================
    # Suggestions
    # ==========================================================

    @log_execution
    def suggest_tags(
        self,
        prefix: str,
        limit: int = 10,
    ) -> list[str]:
        """
        Suggest tag names that start with
        the given prefix.

        Search is case-insensitive.
        """
        prefix = prefix.strip().lower()

        suggestions = [
            tag.name
            for tag in self._tags
            if tag.name.lower().startswith(prefix)
        ]

        suggestions.sort(key=str.lower)

        return suggestions[:limit]

    @log_execution
    def top_tags(
        self,
        limit: int = 10,
    ) -> list[Tag]:
        """
        Return the most frequently used tags.
        """
        return sorted(
            self._tags,
            key=lambda tag: tag.usage_count,
            reverse=True,
        )[:limit]
        # ==========================================================
    # Merge Operations
    # ==========================================================

    @log_execution
    def merge_tags(
        self,
        source_tag: str,
        destination_tag: str,
        prompt_service,
    ) -> Tag:
        """
        Merge one tag into another.

        All prompts containing the source tag are updated
        to use the destination tag.

        Args:
            source_tag:
                Tag to merge from.

            destination_tag:
                Tag to merge into.

            prompt_service:
                PromptService instance.

        Returns:
            Destination Tag.

        Raises:
            ValidationError:
                If the source and destination are the same.
        """
        if source_tag.strip().lower() == destination_tag.strip().lower():
            raise ValidationError(
                "Source and destination tags must be different."
            )

        source = self.get_tag(source_tag)
        destination = self.get_tag(destination_tag)

        updated_count = prompt_service.replace_tag(
            old_tag=source.name,
            new_tag=destination.name,
        )

        destination.usage_count += updated_count
        source.usage_count = 0

        self._tags.remove(source)

        self._save_tags()

        logger.info(
            "Merged tag '%s' into '%s'. Updated %d prompts.",
            source_tag,
            destination_tag,
            updated_count,
        )

        return destination

    # ==========================================================
    # Statistics
    # ==========================================================

    @log_execution
    def most_used_tag(self) -> Tag | None:
        """
        Return the tag with the highest usage count.
        """
        if not self._tags:
            return None

        return max(
            self._tags,
            key=lambda tag: tag.usage_count,
        )

    @log_execution
    def least_used_tag(self) -> Tag | None:
        """
        Return the tag with the lowest usage count.
        """
        if not self._tags:
            return None

        return min(
            self._tags,
            key=lambda tag: tag.usage_count,
        )

    @log_execution
    def tag_statistics(self) -> dict[str, object]:
        """
        Return summary statistics for all tags.
        """
        total = len(self._tags)

        active = sum(
            1
            for tag in self._tags
            if tag.is_active
        )

        inactive = total - active

        used = sum(
            1
            for tag in self._tags
            if tag.usage_count > 0
        )

        unused = total - used

        total_usage = sum(
            tag.usage_count
            for tag in self._tags
        )

        average_usage = (
            total_usage / total
            if total > 0
            else 0.0
        )

        return {
            "total_tags": total,
            "active_tags": active,
            "inactive_tags": inactive,
            "used_tags": used,
            "unused_tags": unused,
            "total_usage": total_usage,
            "average_usage": round(average_usage, 2),
            "most_used": self.most_used_tag(),
            "least_used": self.least_used_tag(),
        }

    # ==========================================================
    # Bulk Operations
    # ==========================================================

    @log_execution
    def create_tags(
        self,
        tags: list[str],
    ) -> list[Tag]:
        """
        Create multiple tags.

        Existing tags are ignored.

        Returns:
            List of newly created Tag objects.
        """
        created: list[Tag] = []

        for tag_name in tags:
            if self.tag_exists(tag_name):
                continue

            created.append(
                self.create_tag(tag_name)
            )

        return created

    # ==========================================================
    # Persistence Helpers
    # ==========================================================

    @log_execution
    def reload(self) -> None:
        """
        Reload tags from disk.
        """
        self._load_tags()

    @log_execution
    def save(self) -> None:
        """
        Persist tags to disk.
        """
        self._save_tags()

    # ==========================================================
    # Utility Methods
    # ==========================================================

    @log_execution
    def clear_unused_tags(self) -> int:
        """
        Permanently remove all unused tags.

        Returns:
            Number of removed tags.
        """
        unused = [
            tag
            for tag in self._tags
            if tag.is_unused
        ]

        for tag in unused:
            self._tags.remove(tag)

        if unused:
            self._save_tags()

        logger.info(
            "Removed %d unused tags.",
            len(unused),
        )

        return len(unused)

    @log_execution
    def has_tags(self) -> bool:
        """
        Determine whether any tags exist.
        """
        return bool(self._tags)