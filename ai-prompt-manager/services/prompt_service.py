"""
prompt_service.py
==================

Core business logic for managing prompts.

Responsibilities
----------------
- Create, read, update and delete prompts
- Maintain category and tag usage counts in sync with prompt state
- Record version snapshots on every meaningful change
- Track favourites, pinning, ratings, views and usage
- Support archive / restore / trash / permanent-delete lifecycle
- Provide undo support for create and delete operations

PromptService coordinates CategoryService, TagService and
VersionService so that the rest of the application never has to
manually keep prompt counts and version history in sync.
"""

from __future__ import annotations

from pathlib import Path
from typing import Optional

from models import Prompt
from utils.constants import DEFAULT_CATEGORY, STATUS_ACTIVE, STATUS_ARCHIVED, STATUS_TRASH
from utils.decorators import log_execution
from utils.exceptions import (
    PromptArchivedError,
    PromptNotFoundError,
    ValidationError,
)
from utils.file_handler import FileHandler
from utils.logger import get_logger
from utils.validators import Validator

logger = get_logger(__name__)


class PromptService:
    """
    Service responsible for the full lifecycle of prompts.
    """

    def __init__(
        self,
        prompts_file: Path,
        category_service,
        tag_service,
        version_service,
        undo_service=None,
        *,
        max_tags_per_prompt: int = 20,
    ) -> None:
        """
        Initialize the PromptService.

        Args:
            prompts_file:
                Path to prompts.json.
            category_service:
                CategoryService instance.
            tag_service:
                TagService instance.
            version_service:
                VersionService instance.
            undo_service:
                Optional UndoService instance. When provided, create
                and delete operations are recorded for undo/redo.
            max_tags_per_prompt:
                Maximum number of tags allowed per prompt.
        """
        self._prompts_file = prompts_file
        self._category_service = category_service
        self._tag_service = tag_service
        self._version_service = version_service
        self._undo_service = undo_service
        self._max_tags_per_prompt = max_tags_per_prompt
        self._prompts: list[Prompt] = []
        self._load_prompts()

    # ------------------------------------------------------------
    # Persistence
    # ------------------------------------------------------------

    def _load_prompts(self) -> None:
        """
        Load all prompts from disk.
        """
        if not self._prompts_file.exists():
            self._prompts = []
            self._save_prompts()
            return
        data = FileHandler.read_json(self._prompts_file)
        self._prompts = [Prompt.from_dict(item) for item in data]

    def _save_prompts(self) -> None:
        """
        Persist all prompts to disk.
        """
        FileHandler.write_json(
            self._prompts_file, [prompt.to_dict() for prompt in self._prompts]
        )

    # ------------------------------------------------------------
    # Lookup helpers
    # ------------------------------------------------------------

    def _find_prompt(self, prompt_id: str) -> Optional[Prompt]:
        """
        Find a prompt by ID.
        """
        for prompt in self._prompts:
            if prompt.prompt_id == prompt_id:
                return prompt
        return None

    @log_execution
    def get_prompt(self, prompt_id: str) -> Prompt:
        """
        Retrieve a prompt by ID.

        Raises:
            PromptNotFoundError
        """
        prompt = self._find_prompt(prompt_id)
        if prompt is None:
            raise PromptNotFoundError(f"Prompt '{prompt_id}' not found.")
        return prompt

    @log_execution
    def title_exists(self, title: str) -> bool:
        """
        Determine whether a prompt with the given title already
        exists (case-insensitive, active prompts only).
        """
        title = title.strip().lower()
        return any(
            prompt.title.strip().lower() == title
            for prompt in self._prompts
            if prompt.status != STATUS_TRASH
        )

    # ------------------------------------------------------------
    # Category / tag bookkeeping
    # ------------------------------------------------------------

    def _ensure_category(self, category: str) -> None:
        """
        Ensure a category exists, creating it if necessary, then
        increment its prompt count.
        """
        from utils.exceptions import CategoryNotFoundError

        try:
            self._category_service.get_category(category)
        except CategoryNotFoundError:
            self._category_service.create_category(category)
        self._category_service.increment_prompt_count(category)

    def _release_category(self, category: str) -> None:
        """
        Decrement a category's prompt count if the category exists.
        """
        from utils.exceptions import CategoryNotFoundError

        try:
            self._category_service.decrement_prompt_count(category)
        except CategoryNotFoundError:
            pass

    def _ensure_tags(self, tags: list[str]) -> None:
        """
        Ensure every tag exists, creating it if necessary, then
        increment its usage count.
        """
        from utils.exceptions import TagNotFoundError

        for tag in tags:
            try:
                self._tag_service.get_tag(tag)
            except TagNotFoundError:
                self._tag_service.create_tag(tag)
            self._tag_service.increment_usage(tag)

    def _release_tags(self, tags: list[str]) -> None:
        """
        Decrement usage counts for the given tags, if they exist.
        """
        from utils.exceptions import TagNotFoundError

        for tag in tags:
            try:
                self._tag_service.decrement_usage(tag)
            except TagNotFoundError:
                pass

    # ------------------------------------------------------------
    # Validation
    # ------------------------------------------------------------

    def _validate_new_prompt(
        self, title: str, content: str, category: str, tags: list[str], rating: int
    ) -> None:
        """
        Validate all fields required to create or fully update a
        prompt.
        """
        if not title or not title.strip():
            raise ValidationError("Title cannot be empty.")
        if not content or not content.strip():
            raise ValidationError("Content cannot be empty.")
        if not Validator.is_valid_category(category):
            raise ValidationError(f"Invalid category name: {category!r}")
        if len(tags) > self._max_tags_per_prompt:
            raise ValidationError(
                f"A prompt may have at most {self._max_tags_per_prompt} tags."
            )
        for tag in tags:
            if not Validator.is_valid_tag(tag):
                raise ValidationError(f"Invalid tag name: {tag!r}")
        if not Validator.is_valid_rating(rating):
            raise ValidationError("Rating must be between 1 and 5.")

    # ------------------------------------------------------------
    # CRUD
    # ------------------------------------------------------------

    @log_execution
    def create_prompt(
        self,
        title: str,
        content: str,
        created_by: str,
        category: str = DEFAULT_CATEGORY,
        tags: Optional[list[str]] = None,
        rating: int = 1,
    ) -> Prompt:
        """
        Create a new prompt.

        Returns:
            The newly created Prompt.

        Raises:
            ValidationError
        """
        tags = Validator.validate_tags(tags or [])
        self._validate_new_prompt(title, content, category, tags, rating)

        prompt = Prompt(
            title=title.strip(),
            content=content,
            created_by=created_by,
            category=category.strip(),
            tags=tags,
            rating=rating,
        )
        self._prompts.append(prompt)
        self._ensure_category(prompt.category)
        self._ensure_tags(prompt.tags)
        self._version_service.snapshot(prompt, created_by)
        self._save_prompts()

        if self._undo_service is not None:
            prompt_id = prompt.prompt_id

            def _undo() -> None:
                self._delete_permanently(prompt_id, release_counts=True)

            def _redo() -> None:
                self._prompts.append(prompt)
                self._ensure_category(prompt.category)
                self._ensure_tags(prompt.tags)
                self._save_prompts()

            self._undo_service.push(f"Create prompt '{prompt.title}'", _undo, _redo)

        logger.info("Created prompt '%s' (%s).", prompt.title, prompt.prompt_id)
        return prompt

    @log_execution
    def update_prompt(
        self,
        prompt_id: str,
        editor: str,
        *,
        title: Optional[str] = None,
        content: Optional[str] = None,
        category: Optional[str] = None,
        tags: Optional[list[str]] = None,
        rating: Optional[int] = None,
    ) -> Prompt:
        """
        Update an existing prompt. Only fields that are supplied are
        changed. A version snapshot of the prior state is recorded
        before any changes are applied.

        Raises:
            PromptNotFoundError
            PromptArchivedError
            ValidationError
        """
        prompt = self.get_prompt(prompt_id)
        if prompt.is_deleted:
            raise PromptArchivedError("Cannot update a prompt in the trash.")

        self._version_service.snapshot(prompt, editor)

        if title is not None:
            if not Validator.is_valid_title(title):
                raise ValidationError(f"Invalid title: {title!r}")
            prompt.rename(title)

        if content is not None:
            if not content.strip():
                raise ValidationError("Content cannot be empty.")
            prompt.update_content(content)

        if category is not None and category != prompt.category:
            if not Validator.is_valid_category(category):
                raise ValidationError(f"Invalid category name: {category!r}")
            old_category = prompt.category
            prompt.change_category(category.strip())
            self._release_category(old_category)
            self._ensure_category(prompt.category)

        if tags is not None:
            new_tags = Validator.validate_tags(tags)
            if len(new_tags) > self._max_tags_per_prompt:
                raise ValidationError(
                    f"A prompt may have at most {self._max_tags_per_prompt} tags."
                )
            old_tags = list(prompt.tags)
            prompt.tags = new_tags
            prompt.touch()
            self._release_tags([t for t in old_tags if t not in new_tags])
            self._ensure_tags([t for t in new_tags if t not in old_tags])

        if rating is not None:
            if not Validator.is_valid_rating(rating):
                raise ValidationError("Rating must be between 1 and 5.")
            prompt.set_rating(rating)

        self._save_prompts()
        logger.info("Updated prompt '%s'.", prompt_id)
        return prompt

    def _delete_permanently(self, prompt_id: str, *, release_counts: bool) -> None:
        """
        Remove a prompt from the collection without going through
        the trash. Used internally by undo/redo.
        """
        prompt = self._find_prompt(prompt_id)
        if prompt is None:
            return
        self._prompts.remove(prompt)
        if release_counts:
            self._release_category(prompt.category)
            self._release_tags(prompt.tags)
        self._save_prompts()

    @log_execution
    def delete_prompt(self, prompt_id: str) -> None:
        """
        Move a prompt to the trash (soft delete).
        """
        prompt = self.get_prompt(prompt_id)
        prompt.move_to_trash()
        self._save_prompts()
        logger.info("Moved prompt '%s' to trash.", prompt_id)

    @log_execution
    def permanently_delete_prompt(self, prompt_id: str) -> None:
        """
        Permanently remove a prompt, releasing its category and tag
        usage counts. Supports undo (re-creates the prompt on undo).
        """
        prompt = self.get_prompt(prompt_id)
        snapshot = prompt.to_dict()

        self._prompts.remove(prompt)
        self._release_category(prompt.category)
        self._release_tags(prompt.tags)
        self._save_prompts()

        if self._undo_service is not None:

            def _undo() -> None:
                restored = Prompt.from_dict(snapshot)
                self._prompts.append(restored)
                self._ensure_category(restored.category)
                self._ensure_tags(restored.tags)
                self._save_prompts()

            def _redo() -> None:
                self._delete_permanently(prompt_id, release_counts=True)

            self._undo_service.push(
                f"Permanently delete prompt '{prompt.title}'", _undo, _redo
            )

        logger.info("Permanently deleted prompt '%s'.", prompt_id)

    # ------------------------------------------------------------
    # Lifecycle transitions
    # ------------------------------------------------------------

    @log_execution
    def archive_prompt(self, prompt_id: str) -> Prompt:
        """
        Archive a prompt.
        """
        prompt = self.get_prompt(prompt_id)
        prompt.archive()
        self._save_prompts()
        return prompt

    @log_execution
    def restore_prompt(self, prompt_id: str) -> Prompt:
        """
        Restore an archived or trashed prompt to Active status.
        """
        prompt = self.get_prompt(prompt_id)
        prompt.restore()
        self._save_prompts()
        return prompt

    @log_execution
    def empty_trash(self) -> int:
        """
        Permanently delete all prompts currently in the trash.

        Returns:
            Number of prompts permanently removed.
        """
        trashed = [p for p in self._prompts if p.status == STATUS_TRASH]
        for prompt in trashed:
            self._prompts.remove(prompt)
            self._release_category(prompt.category)
            self._release_tags(prompt.tags)
        if trashed:
            self._save_prompts()
        logger.info("Emptied trash: %d prompt(s) removed.", len(trashed))
        return len(trashed)

    # ------------------------------------------------------------
    # Favourite / pin / rating / usage tracking
    # ------------------------------------------------------------

    @log_execution
    def mark_favourite(self, prompt_id: str) -> Prompt:
        """Mark a prompt as favourite."""
        prompt = self.get_prompt(prompt_id)
        prompt.mark_favourite()
        self._save_prompts()
        return prompt

    @log_execution
    def unmark_favourite(self, prompt_id: str) -> Prompt:
        """Remove favourite status from a prompt."""
        prompt = self.get_prompt(prompt_id)
        prompt.remove_favourite()
        self._save_prompts()
        return prompt

    @log_execution
    def pin_prompt(self, prompt_id: str) -> Prompt:
        """Pin a prompt."""
        prompt = self.get_prompt(prompt_id)
        prompt.pin()
        self._save_prompts()
        return prompt

    @log_execution
    def unpin_prompt(self, prompt_id: str) -> Prompt:
        """Unpin a prompt."""
        prompt = self.get_prompt(prompt_id)
        prompt.unpin()
        self._save_prompts()
        return prompt

    @log_execution
    def rate_prompt(self, prompt_id: str, rating: int) -> Prompt:
        """Set a prompt's rating."""
        if not Validator.is_valid_rating(rating):
            raise ValidationError("Rating must be between 1 and 5.")
        prompt = self.get_prompt(prompt_id)
        prompt.set_rating(rating)
        self._save_prompts()
        return prompt

    @log_execution
    def record_view(self, prompt_id: str) -> Prompt:
        """Record that a prompt was viewed."""
        prompt = self.get_prompt(prompt_id)
        prompt.viewed()
        self._save_prompts()
        return prompt

    @log_execution
    def record_usage(self, prompt_id: str) -> Prompt:
        """Record that a prompt was used."""
        prompt = self.get_prompt(prompt_id)
        prompt.used()
        self._save_prompts()
        return prompt

    # ------------------------------------------------------------
    # Bulk category / tag operations (used by CategoryService /
    # TagService when merging or moving prompts in bulk).
    # ------------------------------------------------------------

    @log_execution
    def move_category(self, old_category: str, new_category: str) -> int:
        """
        Move every prompt from one category to another.

        Returns:
            Number of prompts moved.
        """
        moved = 0
        for prompt in self._prompts:
            if prompt.category.lower() == old_category.lower():
                prompt.change_category(new_category)
                moved += 1
        if moved:
            self._save_prompts()
        return moved

    @log_execution
    def replace_tag(self, old_tag: str, new_tag: str) -> int:
        """
        Replace one tag with another across every prompt.

        Returns:
            Number of prompts updated.
        """
        updated = 0
        for prompt in self._prompts:
            lowered = [t.lower() for t in prompt.tags]
            if old_tag.lower() in lowered:
                prompt.remove_tag(
                    next(t for t in prompt.tags if t.lower() == old_tag.lower())
                )
                prompt.add_tag(new_tag)
                updated += 1
        if updated:
            self._save_prompts()
        return updated

    # ------------------------------------------------------------
    # Queries
    # ------------------------------------------------------------

    @log_execution
    def list_prompts(
        self, *, include_all: bool = False, status: Optional[str] = None
    ) -> list[Prompt]:
        """
        List prompts.

        Args:
            include_all:
                If True, prompts of every status are returned. If
                False (default), only Active prompts are returned
                unless `status` is provided.
            status:
                Optional explicit status filter.
        """
        if status is not None:
            return [p for p in self._prompts if p.status == status]
        if include_all:
            return list(self._prompts)
        return [p for p in self._prompts if p.status == STATUS_ACTIVE]

    @log_execution
    def prompts_by_category(self, category: str) -> list[Prompt]:
        """Return active prompts belonging to a category."""
        category = category.lower()
        return [
            p
            for p in self._prompts
            if p.category.lower() == category and p.status == STATUS_ACTIVE
        ]

    @log_execution
    def prompts_by_tag(self, tag: str) -> list[Prompt]:
        """Return active prompts containing a specific tag."""
        tag = tag.lower()
        return [
            p
            for p in self._prompts
            if tag in (t.lower() for t in p.tags) and p.status == STATUS_ACTIVE
        ]

    @log_execution
    def total_prompts(self) -> int:
        """Return the total number of prompts (all statuses)."""
        return len(self._prompts)

    @log_execution
    def statistics(self) -> dict[str, object]:
        """
        Return summary statistics for all prompts.
        """
        total = len(self._prompts)
        active = sum(1 for p in self._prompts if p.status == STATUS_ACTIVE)
        archived = sum(1 for p in self._prompts if p.status == STATUS_ARCHIVED)
        trashed = sum(1 for p in self._prompts if p.status == STATUS_TRASH)
        favourites = sum(1 for p in self._prompts if p.is_favourite)
        pinned = sum(1 for p in self._prompts if p.is_pinned)
        ratings = [p.rating for p in self._prompts]
        return {
            "total": total,
            "active": active,
            "archived": archived,
            "trashed": trashed,
            "favourites": favourites,
            "pinned": pinned,
            "average_rating": (
                round(sum(ratings) / len(ratings), 2) if ratings else 0.0
            ),
        }

    @log_execution
    def save(self) -> None:
        """Force persistence of all prompts."""
        self._save_prompts()

    @log_execution
    def reload(self) -> None:
        """Reload prompts from disk."""
        self._load_prompts()