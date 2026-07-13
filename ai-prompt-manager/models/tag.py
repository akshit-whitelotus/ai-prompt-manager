"""
tag.py
======

Tag model for the AI Prompt Management System.

A Tag is a reusable label that can be assigned to one or more prompts
to improve organization and searching.

Examples:
    - python
    - ai
    - interview
    - fastapi

Business operations such as creating, renaming, merging, deleting,
and suggesting tags are implemented in tag_service.py.
"""

from __future__ import annotations
from dataclasses import asdict, dataclass, field
from utils.helpers import Helper

@dataclass(slots=True)
class Tag:
    """
    Represents a reusable prompt tag.
    Attributes:
        tag_id:
            Unique UUID.
        name:
            Tag name.
        created_at:
            Creation timestamp.
        updated_at:
            Last update timestamp.
        usage_count:
            Number of prompts currently using this tag.
        is_active:
            Whether the tag is active.
    """
    name: str
    tag_id: str = field(default_factory=Helper.generate_uuid)
    created_at: str = field(default_factory=Helper.current_timestamp)
    updated_at: str = field(default_factory=Helper.current_timestamp)
    usage_count: int = 0
    is_active: bool = True
    def increment_usage(self) -> None:
        """
        Increase the tag usage count.
        """
        self.usage_count += 1
        self.touch()
    def decrement_usage(self) -> None:
        """
        Decrease the tag usage count.
        The usage count will never become negative.
        """
        if self.usage_count > 0:
            self.usage_count -= 1
        self.touch()

    def reset_usage(self) -> None:
        """
        Reset the usage count to zero.
        """
        self.usage_count = 0
        self.touch()
    def rename(self, new_name: str) -> None:
        """
        Rename the tag.
        Args:
            new_name:
                New tag name.
        """
        self.name = new_name.strip()
        self.touch()
    def activate(self) -> None:
        """
        Activate the tag.
        """
        self.is_active = True
        self.touch()
    def deactivate(self) -> None:
        """
        Deactivate the tag.
        """
        self.is_active = False
        self.touch()
    def touch(self) -> None:
        """
        Update the modification timestamp.
        """
        self.updated_at = Helper.current_timestamp()
    def to_dict(self) -> dict:
        """
        Convert the Tag object into a serializable dictionary.
        Returns:
            Dictionary representation of the tag.
        """
        return asdict(self)
    @classmethod
    def from_dict(cls, data: dict,) -> "Tag":
        """
        Create a Tag object from a dictionary.
        Args:
            data:
                Serialized tag data.
        Returns:
            Tag instance.
        """
        return cls(**data)
    @property
    def is_unused(self) -> bool:
        """
        Whether this tag is unused.
        """
        return self.usage_count == 0
    @property
    def is_popular(self) -> bool:
        """
        Determine whether this tag can be considered popular.
        A tag with a usage count of at least 10 is considered popular.
        This threshold can be made configurable in the future.
        """
        return self.usage_count >= 10
    def __str__(self) -> str:
        """
        Human-readable representation.
        """
        return (f"{self.name} " f"({self.usage_count} uses)")
    def __repr__(self) -> str:
        """
        Developer-friendly representation.
        """
        return ("Tag(" f"tag_id={self.tag_id!r}, " f"name={self.name!r}, " f"usage_count={self.usage_count!r})")