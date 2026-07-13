"""
prompt.py
=========

Prompt model for the AI Prompt Management System.

A Prompt is the core entity of the application. It stores the prompt
content, metadata, statistics, version history, and state information.

Business workflows such as CRUD operations, duplicate detection,
searching, exporting, importing, and undo/redo are implemented in
their respective services.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field

from models.version import Version
from utils.constants import (
    DEFAULT_CATEGORY,
    STATUS_ACTIVE,
)
from utils.helpers import Helper


@dataclass(slots=True)
class Prompt:
    """
    Represents a reusable AI prompt.

    Attributes:
        prompt_id:
            Unique UUID.
        title:
            Prompt title.
        content:
            Prompt body.
        category:
            Prompt category.
        tags:
            List of associated tags.
        rating:
            Rating from 1–5.
        is_favourite:
            Whether the prompt is marked as favourite.

        is_pinned:
            Whether the prompt is pinned.
        status:
            Active / Archived / Trash.
        created_by:
            Username of the creator.
        created_at:
            Creation timestamp.
        updated_at:
            Last update timestamp.
        last_viewed:
            Last viewed timestamp.
        usage_count:
            Number of times used.
        view_count:
            Number of times viewed.
        versions:
            Version history.
    """
    title: str
    content: str
    created_by: str
    category: str = DEFAULT_CATEGORY
    tags: list[str] = field(default_factory=list)
    rating: int = 1
    is_favourite: bool = False
    is_pinned: bool = False
    status: str = STATUS_ACTIVE
    prompt_id: str = field(default_factory=Helper.generate_uuid)
    created_at: str = field( default_factory=Helper.current_timestamp )
    updated_at: str = field(default_factory=Helper.current_timestamp)
    last_viewed: str | None = None
    usage_count: int = 0
    view_count: int = 0
    versions: list[Version] = field( default_factory=list)
    def touch(self) -> None:
        """
        Update the modification timestamp.
        """
        self.updated_at = Helper.current_timestamp()
    def rename(self, title: str) -> None:
        """
        Update the prompt title.
        """
        self.title = title.strip()
        self.touch()
    def update_content(self,content: str,) -> None:
        """
        Update prompt content.
        """
        self.content = content
        self.touch()
    def change_category(self,category: str,) -> None:
        """
        Change prompt category.
        """
        self.category = category
        self.touch()
    def add_tag(self, tag: str) -> None:
        """
        Add a tag if it does not already exist.
        """
        if tag not in self.tags:
            self.tags.append(tag)
            self.touch()
    def remove_tag(self, tag: str) -> None:
        """
        Remove a tag.
        """
        if tag in self.tags:
            self.tags.remove(tag)
            self.touch()
    def clear_tags(self) -> None:
        """
        Remove all tags.
        """
        self.tags.clear()
        self.touch()
    def set_rating( self,rating: int, ) -> None:
        """
        Set prompt rating.
        """
        self.rating = rating
        self.touch()
    def mark_favourite(self) -> None:
        """Mark as favourite."""
        self.is_favourite = True
        self.touch()
    def remove_favourite(self) -> None:
        """Remove favourite."""
        self.is_favourite = False
        self.touch()
    def pin(self) -> None:
        """Pin prompt."""
        self.is_pinned = True
        self.touch()
    def unpin(self) -> None:
        """Unpin prompt."""
        self.is_pinned = False
        self.touch()
    def archive(self) -> None:
        """Archive prompt."""
        self.status = "Archived"
        self.touch()
    def restore(self) -> None:
        """Restore archived/trashed prompt."""
        self.status = STATUS_ACTIVE
        self.touch()
    def move_to_trash(self) -> None:
        """Soft delete prompt."""
        self.status = "Trash"
        self.touch()
    def viewed(self) -> None:
        """
        Record a prompt view.
        """
        self.view_count += 1
        self.last_viewed = ( Helper.current_timestamp())
    def used(self) -> None:
        """
        Record prompt usage.
        """
        self.usage_count += 1
    def add_version(self, version: Version,) -> None:
        """
        Append a new immutable version.
        """
        self.versions.append(version)
    @property
    def latest_version(self) -> Version | None:
        """
        Return the newest version.
        """
        if not self.versions:
            return None
        return self.versions[-1]
    def to_dict(self) -> dict:
        """
        Convert prompt to dictionary.
        """
        data = asdict(self)
        data["versions"] = [version.to_dict() for version in self.versions]
        return data
    @classmethod
    def from_dict(cls, data: dict,) -> "Prompt":
        """
        Construct Prompt from dictionary.
        """
        data = data.copy()
        data["versions"] = [Version.from_dict(version) for version in data.get("versions", [],)]
        return cls(**data)
    @property
    def preview(self) -> str:
        """
        Short preview of prompt content.
        """
        return Helper.generate_prompt_preview( self.content)
    @property
    def version_count(self) -> int:
        """
        Number of stored versions.
        """
        return len(self.versions)
    @property
    def is_archived(self) -> bool:
        """
        Whether the prompt is archived.
        """
        return self.status == "Archived"
    @property
    def is_deleted(self) -> bool:
        """
        Whether the prompt is in trash.
        """
        return self.status == "Trash"
    def __str__(self) -> str:
        return (f"{self.title} "  f"[{self.category}]" )
    def __repr__(self) -> str:
        return ( "Prompt(" f"prompt_id={self.prompt_id!r}, " f"title={self.title!r}, " f"category={self.category!r})" )