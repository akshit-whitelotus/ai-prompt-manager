"""
regex_patterns.py
-----------------

Centralized regular expression patterns used throughout the
AI Prompt Management System.

Keeping all regexes in one place makes them reusable,
easy to maintain, and consistent across validators.
"""


from typing import Final
USERNAME_PATTERN: Final[str] = (
    r"^[A-Za-z][A-Za-z0-9_]{3,29}$"
)
PASSWORD_PATTERN: Final[str] = (
    r"^(?=.*[a-z])"
    r"(?=.*[A-Z])"
    r"(?=.*\d)"
    r"(?=.*[@$!%*?&#^()_\-+=\[\]{}|\\:;\"'<>,./~`])"
    r".{8,}$"
)
TITLE_PATTERN: Final[str] = (
    r"^[A-Za-z0-9][A-Za-z0-9\s_\-.,!?():]{2,99}$"
)
CATEGORY_PATTERN: Final[str] = (
    r"^[A-Za-z][A-Za-z0-9\s&_-]{1,49}$"
)

TAG_PATTERN: Final[str] = (
    r"^[A-Za-z0-9][A-Za-z0-9_-]{1,29}$"
)
UUID_PATTERN: Final[str] = (
    r"^[a-fA-F0-9]{8}-"
    r"[a-fA-F0-9]{4}-"
    r"[a-fA-F0-9]{4}-"
    r"[a-fA-F0-9]{4}-"
    r"[a-fA-F0-9]{12}$"
)

DATE_PATTERN: Final[str] = (
    r"^\d{4}-\d{2}-\d{2}$"
)
DATETIME_PATTERN: Final[str] = (
    r"^\d{4}-\d{2}-\d{2}\s"
    r"\d{2}:\d{2}:\d{2}$"
)
MENU_CHOICE_PATTERN: Final[str] = (
    r"^[1-9]\d*$"
)
INTEGER_PATTERN: Final[str] = (
    r"^-?\d+$"
)
POSITIVE_INTEGER_PATTERN: Final[str] = (
    r"^[1-9]\d*$"
)
RATING_PATTERN: Final[str] = (
    r"^[1-5]$"
)
BOOLEAN_PATTERN: Final[str] = (r"^(true|false|yes|no|y|n|1|0)$")
FILE_NAME_PATTERN: Final[str] = ( r"^[A-Za-z0-9_.-]+$")
JSON_FILE_PATTERN: Final[str] = (r"^.+\.json$")
CSV_FILE_PATTERN: Final[str] = (r"^.+\.csv$")
MARKDOWN_FILE_PATTERN: Final[str] = (r"^.+\.md$")
TEXT_FILE_PATTERN: Final[str] = ( r"^.+\.txt$")
SEARCH_OPERATOR_PATTERN: Final[str] = (   r"^(AND|OR|NOT)$")
MULTIPLE_WHITESPACE_PATTERN: Final[str] = (r"\s+")
TEMPLATE_VARIABLE_PATTERN: Final[str] = (r"\{[A-Za-z_][A-Za-z0-9_]*\}")
TAG_LIST_PATTERN: Final[str] = ( r"^\s*[A-Za-z0-9_-]+" r"(\s*,\s*[A-Za-z0-9_-]+)*\s*$")
DEFAULT_REGEX_FLAGS: Final[int] = 0
CASE_INSENSITIVE_FLAG: Final[int] = 2  
MULTILINE_FLAG: Final[int] = 8         
DOTALL_FLAG: Final[int] = 16           