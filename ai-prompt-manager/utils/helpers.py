"""
helpers.py
===========

Common helper utilities used throughout the AI Prompt Management System.

This module contains reusable helper functions that do not belong to a
specific service.

Features
--------
- UUID generation
- Password hashing & verification
- Date/Time helpers
- Collection helpers
- Statistics helpers
- Generator utilities
- String normalization
- Deep dictionary merge
- Chunking utilities
"""

from __future__ import annotations

import hashlib
import itertools
import uuid
from collections import Counter, deque
from collections.abc import Generator, Iterable
from datetime import datetime
from statistics import mean
from typing import Any


class Helper:
    """
    Collection of stateless helper methods.
    """
    @staticmethod
    def generate_uuid() -> str:
        """
        Generate a UUID4 string.
        Returns:
            UUID string.
        """
        return str(uuid.uuid4())
    @staticmethod
    def hash_password(password: str) -> str:
        """
        Hash a password using SHA-256.
        Args:
            password: Plain-text password.
        Returns:
            Hexadecimal hash.
        """
        return hashlib.sha256( password.encode("utf-8")).hexdigest() #malhar@12423. =======> fdshdfksjghfhgdhgkxxxxxxxxxx.     =====> decrypted()
                       #sha128, sha64,sha32
    @staticmethod
    def verify_password(password: str, password_hash: str,) -> bool:
        """
        Verify a password against its hash.
        Args:
            password: Plain-text password.
            password_hash: Stored password hash.
        Returns:
            True if password matches.
        """
        return (Helper.hash_password(password)== password_hash)
    @staticmethod
    def current_timestamp() -> str:
        """
        Current timestamp.
        Returns:
            ISO-like timestamp.
        """
        return datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    @staticmethod
    def current_date() -> str:
        """
        Current date.
        Returns:
            YYYY-MM-DD
        """
        return datetime.now().strftime("%Y-%m-%d")
    @staticmethod
    def normalize(text: str) -> str:
        """
        Normalize text for searching.
        Args:
            text: Input string.
        Returns:
            Lowercase stripped text.
        """
        return " ".join(text.strip().lower().split())
    @staticmethod
    def title_case(text: str) -> str:
        """
        Convert to title case.
        """
        return text.strip().title()
    @staticmethod
    def unique_preserve_order(values: Iterable[Any],) -> list[Any]:
        """
        Remove duplicates while preserving order.
        """
        seen: set[Any] = set()
        result: list[Any] = []
        for value in values:
            if value not in seen:
                seen.add(value)
                result.append(value)
        return result
    @staticmethod
    def flatten(
        nested: Iterable[Iterable[Any]],) -> list[Any]:
        """
        Flatten nested iterables.
        """
        return list(itertools.chain.from_iterable(nested))
    @staticmethod
    def chunk(iterable: list[Any],size: int,) -> Generator[list[Any], None, None]:
        """
        Yield fixed-size chunks.
        Demonstrates generator usage.
        """
        for index in range(0,len(iterable), size,):
            yield iterable[index: index + size]
    @staticmethod
    def create_queue() -> deque[Any]:
        """
        Create an empty queue using deque.
        """
        return deque()
    @staticmethod
    def average_rating(ratings: Iterable[int],) -> float:
        """
        Calculate average rating.
        Returns 0.0 for empty input.
        """
        ratings = list(ratings)
        return (round(mean(ratings), 2) if ratings  else 0.0)
    @staticmethod
    def most_common(values: Iterable[Any],) -> tuple[Any, int] | None:
        """
        Return the most common item.
        Returns:
            (item, frequency)
        """
        counter = Counter(values)
        return (counter.most_common(1)[0] if counter else None)
    @staticmethod
    def deep_merge(first: dict[str, Any],second: dict[str, Any],) -> dict[str, Any]:
        """
        Recursively merge dictionaries.
        Values from the second dictionary overwrite
        values in the first.
        """
        result = first.copy()
        for key, value in second.items():
            if (key in result and isinstance(result[key], dict) and isinstance(value, dict)):
                result[key] = Helper.deep_merge(result[key],value,)
            else:
                result[key] = value
        return result
    @staticmethod
    def generate_prompt_preview(content: str,length: int = 80,) -> str:
        """
        Generate a shortened preview.
        Args:
            content:
                Prompt text.
            length:
                Maximum preview length.
        """
        content = " ".join(content.split())
        if len(content) <= length:
            return content
        return content[:length].rstrip() + "..."
    @staticmethod
    def percentage(part: int,total: int,) -> float:
        """
        Calculate percentage.
        Returns 0 if total is zero.
        """
        if total == 0:
            return 0.0
        return round( (part / total) * 100, 2,)
    @staticmethod
    def yes_no(value: bool) -> str:
        """
        Convert boolean to Yes/No.
        """
        return "Yes" if value else "No"
    @staticmethod
    def safe_int( value: Any, default: int = 0,) -> int:
        """
        Safely convert value to integer.
        """
        try:
            return int(value)
        except (TypeError, ValueError,):
            return default