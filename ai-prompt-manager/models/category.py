"""
category.py
===========

Category model for the AI Prompt Management System.

A Category is used to organize prompts into logical groups such as
"Python", "Marketing", or "System Design".

Business operations (create, rename, merge, delete, move prompts, etc.)
are handled by category_service.py.
"""
from __future__ import annotations
from dataclasses import asdict, dataclass, field
from utils.helpers import Helper
@dataclass(slots=True)
class Category:
    """
    Represents a prompt category.
    Attributes:
        category_id:
            Unique UUID.
        name:
            Category name.
        description:
            Optional description.
        created_at:
            Creation timestamp.
        updated_at:
            Last modification timestamp.
        prompt_count:
            Number of prompts assigned to this category.
        is_active:
            Whether the category is active.
    """
    name: str
    description: str = ""
    category_id: str = field( default_factory=Helper.generate_uuid)
    created_at: str = field(default_factory=Helper.current_timestamp)
    updated_at: str = field( default_factory=Helper.current_timestamp)
    prompt_count: int = 0
    is_active: bool = True
    def increment_prompt_count(self) -> None:
        """
        Increase the prompt count by one.
        """
        self.prompt_count += 1
        self.touch()
    def decrement_prompt_count(self) -> None:
        """
        Decrease the prompt count by one.
        The count will never become negative.
        """
        if self.prompt_count > 0:
            self.prompt_count -= 1
        self.touch()
    def reset_prompt_count(self) -> None:
        """
        Reset prompt count to zero.
        """
        self.prompt_count = 0
        self.touch()
    def rename(self, new_name: str) -> None:
        """
        Rename the category.
        Args:
            new_name:
                New category name.
        """
        self.name = new_name.strip()
        self.touch()
    def update_description( self, description: str,) -> None:
        """
        Update category description.
        """
        self.description = description.strip()
        self.touch()
    def deactivate(self) -> None:
        """
        Mark category as inactive.
        """
        self.is_active = False
        self.touch()
    def activate(self) -> None:
        """
        Mark category as active.
        """
        self.is_active = True
        self.touch()
    def touch(self) -> None:
        """
        Update the modification timestamp.
        """
        self.updated_at = Helper.current_timestamp()
    def to_dict(self) -> dict:
        """
        Convert the model to a serializable dictionary.
        Returns:
            Dictionary representation.
        """
        return asdict(self)
    @classmethod
    def from_dict(cls,data: dict,) -> "Category":
        """
        Create a Category instance from a dictionary.
        Args:
            data:
                Serialized category data.
        Returns:
            Category instance.
        """
        return cls(**data)
    @property
    def is_empty(self) -> bool:
        """
        Whether the category has no prompts.
        """
        return self.prompt_count == 0
    def __str__(self) -> str:
        """
        Human-readable representation.
        """
        return (  f"{self.name} " f"({self.prompt_count} prompts)" )
    def __repr__(self) -> str:
        """
        Developer representation.
        """
        return ("Category(" f"category_id={self.category_id!r}, " f"name={self.name!r}, " f"prompt_count={self.prompt_count!r})")