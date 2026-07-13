"""
services
========

Service layer package for the AI Prompt Management System.

The service layer contains the application's business logic. Services
operate on models, perform validation, coordinate persistence through
the file handler, and enforce application rules.

Services
--------
- AuthService
- PromptService
- CategoryService
- TagService
- SearchService
- DuplicateService
- VersionService
- ImportService
- ExportService
- BackupService
- ActivityService
- DashboardService
- ReportService
- SettingsService
- UndoService

Business logic should reside in these services rather than in the
models or the CLI.
"""

from .activity_service import ActivityService
from .auth_service import AuthService
from .backup_service import BackupService
from .category_service import CategoryService
from .dashboard_service import DashboardService
from .duplicate_service import DuplicateService
from .export_service import ExportService
from .import_service import ImportService
from .prompt_service import PromptService
from .report_service import ReportService
from .search_service import SearchService
from .settings_service import SettingsService
from .tag_service import TagService
from .template_service import TemplateService
from .undo_service import UndoService
from .version_service import VersionService

__all__: list[str] = [
    "ActivityService",
    "AuthService",
    "BackupService",
    "CategoryService",
    "DashboardService",
    "DuplicateService",
    "ExportService",
    "ImportService",
    "PromptService",
    "ReportService",
    "SearchService",
    "SettingsService",
    "TagService",
    "UndoService",
    "VersionService",
]