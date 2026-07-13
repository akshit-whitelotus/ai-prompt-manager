"""
validators.py
==============

Centralized validation utilities for the AI Prompt Management System.

This module contains reusable validation functions for user input,
configuration values, prompt metadata, and identifiers.

All validation failures raise custom ValidationError-derived exceptions.
"""

from __future__ import annotations
import re
from datetime import datetime
from uuid import UUID
from utils.constants import(
    MIN_RATING,
    MAX_RATING,
    VALID_ROLES
)
from utils.exceptions import(
    InvalidConfigurationError,
    InvalidMenuChoiceError,
    InvalidRatingError,
    ValidationError
)
from utils.regex_pattern import(
    CATEGORY_PATTERN,
    DATE_PATTERN,
    DATETIME_PATTERN,
    FILE_NAME_PATTERN,
    JSON_FILE_PATTERN,
    MENU_CHOICE_PATTERN,
    PASSWORD_PATTERN,
    POSITIVE_INTEGER_PATTERN,
    RATING_PATTERN,
    TAG_LIST_PATTERN,
    TAG_PATTERN,
    TEMPLATE_VARIABLE_PATTERN,
    TITLE_PATTERN,
    USERNAME_PATTERN,
    UUID_PATTERN,
)
class Validator:
    """
    Collection of reusable validation methods.
    All methods are static because validators are stateless.
    """
    @staticmethod
    def _validate_pattern(value:str,pattern:str,field_name:str,)->str:
        """
        Validate a string against a regular expression.
        Args:
            value:
                Value to validate.
            pattern:
                Regular expression.
            field_name:
                Human-readable field name.
        Returns:
            The stripped validated string.
        Raises:
            ValidationError
        """
        value=value.strip()
        if not re.fullmatch(pattern,value):
            raise ValidationError(f"Invalid : {field_name}: {value}")
        return value
    @ staticmethod
    def _validate_username(username:str)->str:
        """Validate username."""
        return Validator._validate_pattern(username,USERNAME_PATTERN,"username",)
    @staticmethod
    def _validate_password(password:str)->str:
        """Validate password."""
        return Validator._validate_pattern(password,PASSWORD_PATTERN,"password",)
    @staticmethod
    def validate_role(role: str) -> str:
        """Validate user role."""
        role = role.strip()
        if role not in VALID_ROLES:
            raise ValidationError(f"Invalid role: {role}")
        return role
    @staticmethod
    def validate_title(title: str) -> str:
        """Validate prompt title."""
        return Validator._validate_pattern(title,TITLE_PATTERN,"title",)
    @staticmethod
    def validate_category(category: str) -> str:
        """Validate category."""
        return Validator._validate_pattern(category,CATEGORY_PATTERN,"category",)
    @staticmethod
    def validate_tag(tag: str) -> str:
        """Validate a single tag."""
        return Validator._validate_pattern(tag,TAG_PATTERN,"tag",)
    @staticmethod
    def validate_tags(tags: list[str]) -> list[str]:
        """
        Validate tag list.
        Removes duplicates while preserving order.
        """
        validated: list[str] = []
        seen: set[str] = set()
        for tag in tags:
            tag = Validator.validate_tag(tag)
            if tag.lower() not in seen:
                validated.append(tag)
                seen.add(tag.lower())
        return validated
    @staticmethod
    def validate_tag_string(tag_string: str) -> list[str]:
        """
        Validate comma-separated tags.
        """
        tag_string = tag_string.strip()
        if not re.fullmatch(TAG_LIST_PATTERN, tag_string,):
            raise ValidationError("Invalid tag list.")
        return Validator.validate_tags([tag.strip() for tag in tag_string.split(",")] )
    @staticmethod
    def validate_rating(rating: int) -> int:
        """Validate prompt rating."""
        if not (MIN_RATING <= rating <= MAX_RATING ):
            raise InvalidRatingError()
        return rating
    @staticmethod
    def validate_uuid(value: str) -> str:
        """Validate UUID string."""
        if not re.fullmatch(UUID_PATTERN, value, ):
            raise ValidationError("Invalid UUID.")
        UUID(value)
        return value
    @staticmethod
    def validate_date(date: str) -> str:
        """Validate YYYY-MM-DD."""
        if not re.fullmatch(DATE_PATTERN, date,):
            raise ValidationError("Invalid date.")
        datetime.strptime(date, "%Y-%m-%d")
        return date
    @staticmethod
    def validate_datetime(date_time: str, ) -> str:
        """Validate datetime."""
        if not re.fullmatch(DATETIME_PATTERN,date_time,):
            raise ValidationError( "Invalid datetime.")
        datetime.strptime(date_time, "%Y-%m-%d %H:%M:%S",)
        return date_time
    @staticmethod
    def validate_filename(filename: str) -> str:
        """Validate filename."""
        return Validator._validate_pattern(filename,FILE_NAME_PATTERN,"filename",)
    @staticmethod
    def validate_json_filename(filename: str,) -> str:
        """Validate JSON filename."""
        if not re.fullmatch( JSON_FILE_PATTERN,filename,):
            raise ValidationError( "Expected a JSON file.")
        return filename
    @staticmethod
    def validate_menu_choice(value: str,) -> int:
        """Validate CLI menu selection."""
        value = value.strip()
        if not re.fullmatch(MENU_CHOICE_PATTERN,value,):
            raise InvalidMenuChoiceError()
        return int(value)
    @staticmethod
    def validate_positive_integer(value: str,) -> int:
        """Validate positive integer."""
        value = value.strip()
        if not re.fullmatch(POSITIVE_INTEGER_PATTERN, value,):
            raise ValidationError("Expected a positive integer." )
        return int(value)
    @staticmethod
    def extract_template_variables(template: str,) -> list[str]:
        """
        Extract template variables.
        Example:
            Hello {name}
        returns
            ["name"]
        """
        matches = re.findall(TEMPLATE_VARIABLE_PATTERN,template,)
        return [variable[1:-1] for variable in matches]
    @staticmethod
    def validate_log_level( level: str, ) -> str:
        """Validate logging level."""
        valid = {"DEBUG","INFO","WARNING","ERROR","CRITICAL",}
        level = level.upper()
        if level not in valid:
            raise InvalidConfigurationError( "Invalid log level." )
        return level
    @staticmethod
    def validate_rating_string( value: str,) -> int:
        """
        Validate rating entered as text.
        """
        value = value.strip()
        if not re.fullmatch(RATING_PATTERN, value,):
            raise InvalidRatingError()
        return int(value)

    # ------------------------------------------------------------------
    # Boolean convenience wrappers.
    #
    # The service layer frequently needs a simple True/False answer
    # instead of a raised exception (e.g. "is this username valid?").
    # These wrappers reuse the validate_* methods above and swallow the
    # ValidationError, returning a boolean instead.
    # ------------------------------------------------------------------
    @staticmethod
    def is_valid_username(username: str) -> bool:
        """Return True if the username satisfies the username policy."""
        try:
            Validator._validate_username(username)
            return True
        except ValidationError:
            return False

    @staticmethod
    def is_valid_password(password: str) -> bool:
        """Return True if the password satisfies the password policy."""
        try:
            Validator._validate_password(password)
            return True
        except ValidationError:
            return False

    @staticmethod
    def is_valid_title(title: str) -> bool:
        """Return True if the prompt title is valid."""
        try:
            Validator.validate_title(title)
            return True
        except ValidationError:
            return False

    @staticmethod
    def is_valid_category(category: str) -> bool:
        """Return True if the category name is valid."""
        try:
            Validator.validate_category(category)
            return True
        except ValidationError:
            return False

    @staticmethod
    def is_valid_tag(tag: str) -> bool:
        """Return True if the tag name is valid."""
        try:
            Validator.validate_tag(tag)
            return True
        except ValidationError:
            return False

    @staticmethod
    def is_valid_rating(rating: int) -> bool:
        """Return True if the rating is within the valid range."""
        try:
            Validator.validate_rating(rating)
            return True
        except ValidationError:
            return False

    @staticmethod
    def is_valid_uuid(value: str) -> bool:
        """Return True if the value is a valid UUID string."""
        try:
            Validator.validate_uuid(value)
            return True
        except (ValidationError, ValueError):
            return False

    @staticmethod
    def is_valid_role(role: str) -> bool:
        """Return True if the role is a recognized application role."""
        try:
            Validator.validate_role(role)
            return True
        except ValidationError:
            return False

    @staticmethod
    def is_valid_filename(filename: str) -> bool:
        """Return True if the filename is valid."""
        try:
            Validator.validate_filename(filename)
            return True
        except ValidationError:
            return False

    @staticmethod
    def is_valid_json_filename(filename: str) -> bool:
        """Return True if the filename ends with .json."""
        try:
            Validator.validate_json_filename(filename)
            return True
        except ValidationError:
            return False