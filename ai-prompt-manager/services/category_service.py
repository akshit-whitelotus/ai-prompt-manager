"""
category_service.py
===================

Business logic for managing prompt categories.

Responsibilities
----------------
- Create categories
- Read categories
- Update category metadata
- Delete categories
- Merge categories
- Move prompts between categories
- Track prompt counts

Persistence is handled through JSON using FileHandler.
"""

from __future__ import annotations

from pathlib import Path
from typing import Optional

from models import Category
from utils.decorators import log_execution
from utils.exceptions import (
    CategoryNotFoundError,
    DuplicatePromptError,
    ValidationError,
)
from utils.file_handler import FileHandler
from utils.logger import get_logger
from utils.validators import Validator

logger = get_logger(__name__)


class CategoryService:
    """
    Service responsible for managing prompt categories.
    """
    def __init__( self,categories_file: Path,) -> None:
        """
        Initialize the CategoryService.
        Args:
            categories_file:
                Path to the categories JSON file.
        """
        self._categories_file = categories_file
        self._categories: list[Category] = []
        self._load_categories()
    def _load_categories(self) -> None:
        """
        Load categories from disk.
        """
        if not self._categories_file.exists():
            self._categories = []
            self._save_categories()
            return
        data = FileHandler.read_json(self._categories_file)
        self._categories = [ Category.from_dict(item) for item in data ]
    def _save_categories(self) -> None:
        """
        Persist categories to disk.
        """
        FileHandler.write_json(self._categories_file,[category.to_dict()  for category in self._categories],)
    def _find_category(self, name: str,) -> Optional[Category]:
        """
        Find a category by name.
        Search is case-insensitive.
        """
        name = name.strip().lower()
        for category in self._categories:
            if category.name.lower() == name:
                return category
        return None
    def category_exists( self, name: str, ) -> bool:
        """
        Determine whether a category exists.
        """
        return self._find_category(name) is not None
    @log_execution
    def get_category( self, name: str,) -> Category:
        """
        Retrieve a category.
        Raises:
            CategoryNotFoundError
        """
        category = self._find_category(name)
        if category is None:
            raise CategoryNotFoundError( f"Category '{name}' not found.")

        return category
    def _validate_category_name(self, name: str,) -> None:
        """
        Validate category name.
        """
        if not Validator.is_valid_category( name):
            raise ValidationError("Invalid category name.")
    @log_execution
    def create_category( self,  name: str, description: str = "", ) -> Category:
        """
        Create a new category.
        Args:
            name:
                Category name.

            description:
                Optional description.
        Returns:
            Newly created Category.

        Raises:
            ValidationError
            DuplicatePromptError
        """
        name = name.strip()
        self._validate_category_name(name)
        if self.category_exists(name):
            raise DuplicatePromptError(f"Category '{name}' already exists.")
        category = Category(name=name,description=description.strip(), )
        self._categories.append(category)
        self._save_categories()
        logger.info("Created category '%s'.",  name,)
        return category
    @log_execution
    def list_categories(self,) -> list[Category]:
        """
        Return all categories sorted alphabetically.
        """
        return sorted(  self._categories, key=lambda c: c.name.lower(), )
    @log_execution
    def total_categories(self) -> int:
        """
        Return the number of categories.
        """
        return len(self._categories)
    @log_execution
    def active_categories(self,) -> list[Category]:
        """
        Return all active categories.
        """
        return [ category   for category in self._categories if category.is_active]
    @log_execution
    def inactive_categories(self,) -> list[Category]:
        """
        Return all inactive categories.
        """
        return [category for category in self._categories if not category.is_active]
    @log_execution
    def rename_category(self,old_name: str, new_name: str, ) -> Category:
        """
        Rename an existing category.
        Args:
            old_name:
                Existing category name.
            new_name:
                New category name.
        Returns:
            Updated Category.
        Raises:
            CategoryNotFoundError
            ValidationError
            DuplicatePromptError
        """
        category = self.get_category(old_name)
        new_name = new_name.strip()
        self._validate_category_name(new_name)
        existing = self._find_category(new_name)
        if existing is not None and existing.category_id != category.category_id:
            raise DuplicatePromptError(  f"Category '{new_name}' already exists.")
        category.rename(new_name)
        self._save_categories()
        logger.info("Renamed category '%s' to '%s'.",old_name, new_name,)
        return category
    @log_execution
    def update_description(self, category_name: str,description: str) -> Category:
        """
        Update the description of a category.
        """
        category = self.get_category(category_name)
        category.update_description(description)
        self._save_categories()
        logger.info("Updated description for '%s'.", category_name,)
        return category
    @log_execution
    def activate_category( self,category_name: str, ) -> None:
        """
        Activate a category.
        """
        category = self.get_category(category_name)
        category.activate()
        self._save_categories()
        logger.info( "Activated category '%s'.",category_name, )
    @log_execution
    def deactivate_category(self, category_name: str,) -> None:
        """
        Deactivate a category.
        """
        category = self.get_category(category_name)
        category.deactivate()
        self._save_categories()
        logger.info("Deactivated category '%s'.",category_name,)
    @log_execution
    def increment_prompt_count(self, category_name: str,) -> None:
        """
        Increase prompt count by one.
        """
        category = self.get_category(category_name)
        category.increment_prompt_count()
        self._save_categories()
    @log_execution
    def decrement_prompt_count(self, category_name: str, ) -> None:
        """
        Decrease prompt count by one.
        """
        category = self.get_category(category_name)
        category.decrement_prompt_count()
        self._save_categories()
    @log_execution
    def reset_prompt_count(self,  category_name: str,) -> None:
        """
        Reset prompt count to zero.
        """
        category = self.get_category(category_name)
        category.reset_prompt_count()
        self._save_categories()
    @log_execution
    def empty_categories(self) -> list[Category]:
        """
        Return categories that contain no prompts.
        """
        return [category for category in self._categories if category.is_empty ]
    @log_execution
    def used_categories(self) -> list[Category]:
        """
        Return categories containing at least one prompt.
        """
        return [category  for category in self._categories  if not category.is_empty]
    @log_execution
    def most_used_category(self) -> Category | None:
        """
        Return the category with the highest prompt count.
        Returns:
            Category if one exists, otherwise None.
        """
        if not self._categories:
            return None
        return max(self._categories ,key=lambda category: category.prompt_count,)
    @log_execution
    def least_used_category(self) -> Category | None:
        """
        Return the category with the lowest prompt count.
        Returns:
            Category if one exists, otherwise None.
        """
        if not self._categories:
            return None
        return min( self._categories,  key=lambda category: category.prompt_count,)
    @log_execution
    def category_names(self) -> list[str]:
        """
        Return all category names sorted alphabetically.
        """
        return sorted(( category.name for category in self._categories), key=str.lower,)
    @log_execution
    def delete_category(self, category_name: str, force: bool = False, ) -> None:
        """
        Delete a category.
        Args:
            category_name:
                Category to delete.
            force:
                If False, categories containing prompts
                cannot be deleted.
        Raises:
            ValidationError
            CategoryNotFoundError
        """
        category = self.get_category(category_name)
        if category.prompt_count > 0 and not force:
            raise ValidationError("Category contains prompts. " "Move the prompts first or use force=True." )
        self._categories.remove(category)
        self._save_categories()
        logger.info("Deleted category '%s'.", category_name, )
    @log_execution
    def merge_categories(self,source_category: str, destination_category: str, prompt_service,) -> Category:
        """
        Merge one category into another.
        All prompts belonging to the source category
        are moved to the destination category.
        The source category is removed afterwards.
        Args:
            source_category:
                Category to merge from.
            destination_category:
                Category to merge into.
            prompt_service:
                PromptService instance.
        Returns:
            Destination category.
        """
        if ( source_category.lower() == destination_category.lower() ):
            raise ValidationError(  "Categories must be different.")
        source = self.get_category( source_category )
        destination = self.get_category( destination_category)
        moved = prompt_service.move_category( old_category=source.name,new_category=destination.name, )
        destination.prompt_count += moved
        source.prompt_count = 0
        self._categories.remove(source)
        self._save_categories()
        logger.info( "Merged '%s' into '%s'.", source_category,destination_category, )
        return destination
    @log_execution
    def move_prompts(self,source_category: str,destination_category: str, prompt_service,) -> int:
        """
        Move prompts between categories.
        Returns:
            Number of prompts moved.
        """
        source = self.get_category(source_category)
        destination = self.get_category( destination_category)
        moved = prompt_service.move_category(old_category=source.name,new_category=destination.name,)
        source.prompt_count -= moved
        destination.prompt_count += moved
        self._save_categories()
        logger.info("Moved %d prompts from '%s' to '%s'.", moved,source_category, destination_category,)
        return moved
    @log_execution
    def search_categories(self,keyword: str ) -> list[Category]:
        """
        Search categories by name.
        Search is case-insensitive.
        """
        keyword = keyword.lower().strip()
        return [category  for category in self._categories if keyword in category.name.lower()]
    @log_execution
    def category_statistics(self) -> dict:
        """
        Return category statistics.
        Returns:
            Dictionary containing summary metrics.
        """
        total = len(self._categories)
        active = sum( 1  for category in self._categories if category.is_active )
        inactive = total - active
        empty = sum( 1 for category in self._categories  if category.is_empty)
        total_prompts = sum(category.prompt_count for category in self._categories)
        return {
            "total_categories": total,
            "active_categories": active,
            "inactive_categories": inactive,
            "empty_categories": empty,
            "total_prompts": total_prompts,
            "most_used": self.most_used_category(),
            "least_used": self.least_used_category(),
        }
    @log_execution
    def save(self) -> None:
        """
        Persist categories to disk.
        """
        self._save_categories()
    @log_execution
    def reload(self) -> None:
        """
        Reload categories from disk.
        """
        self._load_categories()