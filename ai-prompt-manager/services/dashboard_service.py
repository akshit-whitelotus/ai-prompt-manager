"""
dashboard_service.py
=====================

Business logic for aggregating application-wide statistics into a
single dashboard view.

This service coordinates read-only queries across the other services
(prompts, categories, tags, users) without mutating any state.
"""

from __future__ import annotations

from utils.decorators import log_execution
from utils.helpers import Helper
from utils.logger import get_logger

logger = get_logger(__name__)


class DashboardService:
    """
    Service responsible for producing an at-a-glance summary of
    application state.
    """

    def __init__(
        self,
        prompt_service,
        category_service,
        tag_service,
        auth_service,
    ) -> None:
        """
        Initialize the DashboardService.

        Args:
            prompt_service:
                PromptService instance.
            category_service:
                CategoryService instance.
            tag_service:
                TagService instance.
            auth_service:
                AuthService instance.
        """
        self._prompt_service = prompt_service
        self._category_service = category_service
        self._tag_service = tag_service
        self._auth_service = auth_service

    @log_execution
    def overview(self) -> dict[str, object]:
        """
        Build a high-level overview of the entire application state.
        """
        prompts = self._prompt_service.list_prompts(include_all=True)
        active_prompts = [p for p in prompts if p.status == "Active"]
        archived_prompts = [p for p in prompts if p.status == "Archived"]
        trashed_prompts = [p for p in prompts if p.status == "Trash"]
        favourites = [p for p in prompts if p.is_favourite]
        pinned = [p for p in prompts if p.is_pinned]
        ratings = [p.rating for p in prompts]

        return {
            "total_prompts": len(prompts),
            "active_prompts": len(active_prompts),
            "archived_prompts": len(archived_prompts),
            "trashed_prompts": len(trashed_prompts),
            "favourite_prompts": len(favourites),
            "pinned_prompts": len(pinned),
            "average_rating": Helper.average_rating(ratings),
            "total_categories": self._category_service.total_categories(),
            "total_tags": self._tag_service.total_tags(),
            "total_users": self._auth_service.total_users(),
            "total_usage": sum(p.usage_count for p in prompts),
            "total_views": sum(p.view_count for p in prompts),
        }

    @log_execution
    def top_categories(self, limit: int = 5) -> list[tuple[str, int]]:
        """
        Return the most-used categories with their prompt counts.
        """
        categories = self._category_service.list_categories()
        ordered = sorted(categories, key=lambda c: c.prompt_count, reverse=True)
        return [(category.name, category.prompt_count) for category in ordered[:limit]]

    @log_execution
    def top_tags(self, limit: int = 5) -> list[tuple[str, int]]:
        """
        Return the most-used tags with their usage counts.
        """
        tags = self._tag_service.top_tags(limit)
        return [(tag.name, tag.usage_count) for tag in tags]

    @log_execution
    def most_viewed_prompts(self, limit: int = 5) -> list:
        """
        Return the prompts with the highest view counts.
        """
        prompts = self._prompt_service.list_prompts(include_all=True)
        return sorted(prompts, key=lambda p: p.view_count, reverse=True)[:limit]

    @log_execution
    def most_used_prompts(self, limit: int = 5) -> list:
        """
        Return the prompts with the highest usage counts.
        """
        prompts = self._prompt_service.list_prompts(include_all=True)
        return sorted(prompts, key=lambda p: p.usage_count, reverse=True)[:limit]

    @log_execution
    def recently_updated(self, limit: int = 5) -> list:
        """
        Return the most recently updated prompts.
        """
        prompts = self._prompt_service.list_prompts(include_all=True)
        return sorted(prompts, key=lambda p: p.updated_at, reverse=True)[:limit]

    @log_execution
    def rating_distribution(self) -> dict[int, int]:
        """
        Return a count of prompts for each rating value (1-5).
        """
        prompts = self._prompt_service.list_prompts(include_all=True)
        distribution = {rating: 0 for rating in range(1, 6)}
        for prompt in prompts:
            distribution[prompt.rating] = distribution.get(prompt.rating, 0) + 1
        return distribution