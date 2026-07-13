"""
exceptions.py
=============

Custom exception hierarchy for the AI Prompt Management System.

Using custom exceptions instead of generic exceptions makes error handling
more expressive, easier to debug, and allows services to catch only the
errors they are interested in.
"""


from __future__ import annotations

class PromptManagerError(Exception):
    """
    Base exception for the entire application.
    All custom exceptions should inherit from this class.
    """
    default_message="An application error occured"
    def __init__(self, message : str | None=None)->None:
        """
        Initialize the exception.
        Args:
            message: Optional custom error message.
        """
        self.message=message or self.default_message
        super().__init__(self.message)
class  AuthenticationError(PromptManagerError):
        """Raised when authentication fails."""
        default_message="Authentication Failed."
class PremissionDenied(PromptManagerError):
        """Raised when a user lacks permission."""
        default_message="You do not have permission to perform this action."
class SessionExpiredError(PromptManagerError):
    """Raised when a user session has expired."""
    default_message = "Your session has expired. Please log in again."
class AccountLockedError(PromptManagerError):
    """Raised when a locked account attempts authentication."""
    default_message = ( "Account is temporarily locked due to multiple failed login attempts.")
class ValidationError(PromptManagerError):
    """Raised when user input is invalid."""
    default_message = "Validation failed."
class InvalidMenuChoiceError(ValidationError):
    """Raised for invalid CLI menu selections."""
    default_message = "Invalid menu selection."
class InvalidRatingError(ValidationError):
    """Raised for invalid prompt ratings."""
    default_message = "Rating must be between 1 and 5."
class InvalidConfigurationError(ValidationError):
    """Raised for invalid configuration values."""
    default_message = "Configuration contains invalid values."
class PromptError(PromptManagerError):
    """Base class for prompt-related exceptions."""
    default_message = "Prompt operation failed."
class PromptNotFoundError(PromptError):
    """Raised when a prompt cannot be found."""
    default_message = "Prompt not found."
class DuplicatePromptError(PromptError):
    """Raised when a duplicate prompt exists."""
    default_message = "Duplicate prompt detected."
class PromptArchivedError(PromptError):
    """Raised when an archived prompt cannot perform an operation."""
    default_message = "Operation cannot be performed on an archived prompt."
class CategoryError(PromptManagerError):
    """Base category exception."""
    default_message = "Category operation failed."
class CategoryNotFoundError(CategoryError):
    """Raised when category is missing."""
    default_message = "Category not found."
class DuplicateCategoryError(CategoryError):
    """Raised when duplicate category exists."""
    default_message = "Category already exists."
class TagError(PromptManagerError):
    """Base tag exception."""
    default_message = "Tag operation failed."
class TagNotFoundError(TagError):
    """Raised when tag cannot be found."""
    default_message = "Tag not found."
class DuplicateTagError(TagError):
    """Raised when duplicate tag exists."""
    default_message = "Tag already exists."
class ImportErrorCustom(PromptManagerError):
    """Raised when an import operation fails."""
    default_message = "Import operation failed."
class ExportError(PromptManagerError):
    """Raised when an export operation fails."""
    default_message = "Export operation failed."
class BackupError(PromptManagerError):
    """Raised for backup failures."""
    default_message = "Backup operation failed."
class RestoreError(PromptManagerError):
    """Raised when restore fails."""
    default_message = "Restore operation failed."
class UndoError(PromptManagerError):
    """Raised when undo cannot be completed."""
    default_message = "Undo operation failed."
class RedoError(PromptManagerError):
    """Raised when redo cannot be completed."""
    default_message = "Redo operation failed."
class SearchError(PromptManagerError):
    """Raised when a search operation fails."""
    default_message = "Search operation failed."
class InvalidRegexError(SearchError):
    """Raised for invalid regular expressions."""
    default_message = "Invalid regular expression."
class TemplateError(PromptManagerError):
    """Raised when template operations fail."""
    default_message = "Template operation failed."
class TemplateVariableError(TemplateError):
    """Raised when template variables are invalid."""
    default_message = "Invalid template variables."
class ConfigurationError(PromptManagerError):
    """Raised when configuration cannot be loaded."""
    default_message = "Configuration error."
class FileHandlerError(PromptManagerError):
    """Raised for generic file handling failures."""
    default_message = "File operation failed."
class JSONFileError(FileHandlerError):
    """Raised when JSON read/write fails."""
    default_message = "JSON file operation failed."
class CSVFileError(FileHandlerError):
    """Raised when CSV read/write fails."""
    default_message = "CSV file operation failed."
class FileNotFoundCustomError(FileHandlerError):
    """Raised when an expected file does not exist."""
    default_message = "Requested file was not found."
class ActivityLogError(PromptManagerError):
    """Raised when activity logging fails."""
    default_message = "Activity log operation failed."
class VersionError(PromptManagerError):
    """Raised for version history failures."""
    default_message = "Version history operation failed."