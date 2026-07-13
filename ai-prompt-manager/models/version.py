"""
version.py
==========

Version model for the AI Prompt Management System.

Every modification to a prompt creates a new immutable version.
The version history enables auditing, comparison, rollback, and
tracking of prompt evolution over time.

Business logic for creating, comparing, and restoring versions
belongs to version_service.py.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field

from utils.helpers import Helper


@dataclass(slots=True, frozen=True)
class Version:
    """
    Immutable snapshot of a prompt.
    Attributes:
        version_id:
            Unique UUID.
        version_number:
            Sequential version number starting at 1.
        prompt_id:
            ID of the prompt this version belongs to.
        title:
            Prompt title.
        content:
            Prompt content.
        category:
            Category name.
        tags:
            Tags assigned to the prompt.
        rating:
            Rating at the time of the snapshot.
        is_favourite:
            Favourite status.
        editor:
            Username of the editor.
        created_at:
            Version creation timestamp.
    """
    version_number: int
    prompt_id: str
    title: str
    content: str
    category: str
    tags: list[str]
    rating: int
    is_favourite: bool
    editor: str
    version_id: str = field(default_factory=Helper.generate_uuid)
    created_at: str = field(default_factory=Helper.current_timestamp)
    def to_dict(self) -> dict:
        """
        Convert the version into a serializable dictionary.
        Returns:
            Dictionary representation.
        """
        return asdict(self)
    @classmethod
    def from_dict(cls,data: dict, ) -> "Version":
        """
        Create a Version object from a dictionary.
        Args:
            data:
                Serialized version data.
        Returns:
            Version instance.
        """
        return cls(**data)
    @property
    def tag_count(self) -> int:
        """
        Number of tags in this version.
        """
        return len(self.tags)
    @property
    def summary(self) -> str:
        """
        Short summary of the version.
        """
        return (f"v{self.version_number} | "  f"{self.title} | " f"{self.editor} | " f"{self.created_at}" )
    def __str__(self) -> str:
        """
        Human-readable representation.
        """
        return (f"Version {self.version_number} " f"({self.created_at})")
    def __repr__(self) -> str:
        """
        Developer-friendly representation.
        """
        return ("Version("f"version_number={self.version_number!r}, "  f"prompt_id={self.prompt_id!r}, " f"editor={self.editor!r})" )   