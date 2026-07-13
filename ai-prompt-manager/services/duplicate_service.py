"""
duplicate_service.py
=====================

Business logic for detecting duplicate and near-duplicate prompts.

Two strategies are supported:

- Exact duplicates: prompts whose normalized content is identical.
- Near duplicates: prompts whose content similarity exceeds a
  configurable threshold, computed with ``difflib.SequenceMatcher``.
"""

from __future__ import annotations

from difflib import SequenceMatcher

from models import Prompt
from utils.constants import DEFAULT_SIMILARITY_THRESHOLD
from utils.decorators import log_execution
from utils.helpers import Helper
from utils.logger import get_logger

logger = get_logger(__name__)


class DuplicateService:
    """
    Service responsible for identifying duplicate and near-duplicate
    prompts.
    """

    def __init__(
        self, similarity_threshold: float = DEFAULT_SIMILARITY_THRESHOLD
    ) -> None:
        """
        Initialize the DuplicateService.

        Args:
            similarity_threshold:
                Minimum similarity ratio (0.0 - 1.0) for two prompts
                to be considered near-duplicates.
        """
        self._similarity_threshold = similarity_threshold

    @staticmethod
    def _similarity(first: str, second: str) -> float:
        """
        Compute a similarity ratio between two strings.
        """
        return SequenceMatcher(
            None, Helper.normalize(first), Helper.normalize(second)
        ).ratio()

    @log_execution
    def is_exact_duplicate(self, first: Prompt, second: Prompt) -> bool:
        """
        Determine whether two prompts have identical normalized
        content.
        """
        return Helper.normalize(first.content) == Helper.normalize(second.content)

    @log_execution
    def similarity(self, first: Prompt, second: Prompt) -> float:
        """
        Return the similarity ratio between two prompts' content.
        """
        return round(self._similarity(first.content, second.content), 4)

    @log_execution
    def is_near_duplicate(self, first: Prompt, second: Prompt) -> bool:
        """
        Determine whether two prompts are near-duplicates based on
        the configured similarity threshold.
        """
        if first.prompt_id == second.prompt_id:
            return False
        return self.similarity(first, second) >= self._similarity_threshold

    @log_execution
    def find_exact_duplicates(
        self, prompts: list[Prompt]
    ) -> list[tuple[Prompt, Prompt]]:
        """
        Find all pairs of prompts with identical content.

        Returns:
            List of (prompt_a, prompt_b) tuples.
        """
        pairs: list[tuple[Prompt, Prompt]] = []
        for index, first in enumerate(prompts):
            for second in prompts[index + 1 :]:
                if self.is_exact_duplicate(first, second):
                    pairs.append((first, second))
        return pairs

    @log_execution
    def find_near_duplicates(
        self, prompts: list[Prompt]
    ) -> list[tuple[Prompt, Prompt, float]]:
        """
        Find all pairs of prompts whose similarity exceeds the
        configured threshold.

        Returns:
            List of (prompt_a, prompt_b, similarity_ratio) tuples,
            sorted by descending similarity. Exact duplicates are
            excluded from this result (see find_exact_duplicates).
        """
        results: list[tuple[Prompt, Prompt, float]] = []
        for index, first in enumerate(prompts):
            for second in prompts[index + 1 :]:
                if self.is_exact_duplicate(first, second):
                    continue
                ratio = self.similarity(first, second)
                if ratio >= self._similarity_threshold:
                    results.append((first, second, ratio))
        results.sort(key=lambda item: item[2], reverse=True)
        return results

    @log_execution
    def find_duplicates_of(
        self, target: Prompt, prompts: list[Prompt]
    ) -> list[tuple[Prompt, float]]:
        """
        Find prompts similar to a specific target prompt.

        Returns:
            List of (candidate_prompt, similarity_ratio) tuples,
            sorted by descending similarity.
        """
        matches: list[tuple[Prompt, float]] = []
        for candidate in prompts:
            if candidate.prompt_id == target.prompt_id:
                continue
            ratio = self.similarity(target, candidate)
            if ratio >= self._similarity_threshold:
                matches.append((candidate, ratio))
        matches.sort(key=lambda item: item[1], reverse=True)
        return matches

    @log_execution
    def duplicate_report(self, prompts: list[Prompt]) -> dict[str, object]:
        """
        Build a summary report of duplication within a prompt
        collection.
        """
        exact = self.find_exact_duplicates(prompts)
        near = self.find_near_duplicates(prompts)
        return {
            "total_prompts": len(prompts),
            "exact_duplicate_pairs": len(exact),
            "near_duplicate_pairs": len(near),
            "similarity_threshold": self._similarity_threshold,
        }