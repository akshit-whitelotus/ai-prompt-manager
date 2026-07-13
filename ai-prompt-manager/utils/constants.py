"""
constants.py

Centralized application constants.

This module contains:
- Directory names
- File paths
- Authentication defaults
- Prompt defaults
- Menu names
- Supported export/import formats
- Role definitions
- Status values
- Logging constants

No business logic should exist in this module.
"""

from pathlib import Path
from typing import Final

PROJECT_ROOT:Final[Path]=Path(__file__).resolve().parent.parent

DATA_DIR:Final[Path]=PROJECT_ROOT/"data"
BACKUP_DIR:Final[Path]=PROJECT_ROOT/"backup"
EXPORT_DIR:Final[Path]=PROJECT_ROOT/"exports"
LOG_DIR:Final[Path]=PROJECT_ROOT/"logs"
MODELS_DIR:Final[Path]=PROJECT_ROOT/"models"
SERVICES_DIR:Final[Path]=PROJECT_ROOT/"services"
UTILS_DIR:Final[Path]=PROJECT_ROOT/"utils"
TESTS_DIR:Final[Path]=PROJECT_ROOT/"tests"

CONFIG_FILE:Final[Path]=PROJECT_ROOT/"config.json"
USERS_FILE:Final[Path]=DATA_DIR/"users.json"
PROMPTS_FILE:Final[Path]=DATA_DIR/"prompts.json"
SEARCH_HISTORY_FILE:Final[Path]=DATA_DIR/"search_history.json"
ACTIVITY_LOG_FILE:Final[Path]=DATA_DIR/"activity_log.json"
SETTINGS_FILE:Final[Path]=DATA_DIR/"settings.json"

LOG_FILE:Final[Path]=LOG_DIR/"app.log"
LOG_FORMAT: Final[str] = ("%(asctime)s | %(levelname)s | %(name)s | %(message)s")
LOG_DATE_FORMAT: Final[str] = "%Y-%m-%d %H:%M:%S"

ADMIN_ROLE: Final[str] = "Admin"
USER_ROLE: Final[str] = "User"
VALID_ROLES: Final[tuple[str, ...]] = ( ADMIN_ROLE, USER_ROLE,)

STATUS_ACTIVE: Final[str] = "Active"
STATUS_ARCHIVED: Final[str] = "Archived"
STATUS_TRASH: Final[str] = "Trash"

VALID_PROMPT_STATUS: Final[tuple[str, ...]] = (STATUS_ACTIVE,STATUS_ARCHIVED,STATUS_TRASH,)

MIN_RATING: Final[int] = 1
MAX_RATING: Final[int] = 5

DEFAULT_LOGIN_ATTEMPTS: Final[int] = 5
DEFAULT_SESSION_TIMEOUT: Final[int] = 60
DEFAULT_PASSWORD_HASH: Final[str] = "sha256"

# Backwards/forwards compatible aliases used across the service layer.
DEFAULT_ADMIN_ROLE: Final[str] = ADMIN_ROLE
MAX_LOGIN_ATTEMPTS: Final[int] = DEFAULT_LOGIN_ATTEMPTS
LOCKOUT_DURATION_MINUTES: Final[int] = 15
SESSION_TIMEOUT_MINUTES: Final[int] = DEFAULT_SESSION_TIMEOUT
MINIMUM_PASSWORD_LENGTH: Final[int] = 8

EXPORT_JSON: Final[str] = "json"
EXPORT_CSV: Final[str] = "csv"
EXPORT_MARKDOWN: Final[str] = "md"
EXPORT_TEXT: Final[str] = "txt"

SUPPORTED_EXPORT_FORMATS: Final[tuple[str, ...]] = ( EXPORT_JSON,EXPORT_CSV,EXPORT_MARKDOWN,EXPORT_TEXT,)
SUPPORTED_IMPORT_FORMATS: Final[tuple[str, ...]] = ("json",)

DEFAULT_CATEGORY: Final[str] = "General"
DEFAULT_THEME: Final[str] = "default"

DATETIME_FORMAT: Final[str] = "%Y-%m-%d %H:%M:%S"
DATE_FORMAT: Final[str] = "%Y-%m-%d"


DEFAULT_SIMILARITY_THRESHOLD: Final[float] = 0.85
DEFAULT_HISTORY_LIMIT: Final[int] = 1000


MAX_VERSION_HISTORY: Final[int] = 100

MAIN_MENU_TITLE: Final[str] = "AI Prompt Management System"

ADMIN_MENU_TITLE: Final[str] = "Administrator Menu"

USER_MENU_TITLE: Final[str] = "User Menu"

FILE_ENCODING: Final[str] = "utf-8"

YES_OPTIONS: Final[set[str]] = {
    "y",
    "yes",
}

NO_OPTIONS: Final[set[str]] = {
    "n",
    "no",
}