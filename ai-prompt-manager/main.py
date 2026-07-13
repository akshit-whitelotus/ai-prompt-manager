
"""
main.py
=======

Command-line entry point for the AI Prompt Management System.

Wires together every service in the application and provides a
menu-driven CLI for authentication, prompt management, categories,
tags, search, import/export, backup/restore, dashboards/reports,
settings, undo/redo and templates.

Run with:
    python main.py
"""

from __future__ import annotations

import sys
from pathlib import Path

from tabulate import tabulate

from models import Prompt
from services import (
    ActivityService,
    AuthService,
    BackupService,
    CategoryService,
    DashboardService,
    DuplicateService,
    ExportService,
    ImportService,
    PromptService,
    ReportService,
    SearchService,
    SettingsService,
    TagService,
    TemplateService,
    UndoService,
    VersionService,
)
from utils.constants import (
    ACTIVITY_LOG_FILE,
    BACKUP_DIR,
    DATA_DIR,
    EXPORT_DIR,
    MAIN_MENU_TITLE,
    PROMPTS_FILE,
    SEARCH_HISTORY_FILE,
    SETTINGS_FILE,
    USER_ROLE,
    USERS_FILE,
)
from utils.exceptions import PromptManagerError, ValidationError
from utils.logger import get_logger

logger = get_logger(__name__)

CATEGORIES_FILE = DATA_DIR / "categories.json"
TAGS_FILE = DATA_DIR / "tags.json"


def _pause() -> None:
    input("\nPress Enter to continue...")


def _print_table(rows: list[list[object]], headers: list[str]) -> None:
    if not rows:
        print("(no results)")
        return
    print(tabulate(rows, headers=headers, tablefmt="grid"))


def _prompt_row(prompt: Prompt) -> list[object]:
    return [
        prompt.prompt_id[:8],
        prompt.title,
        prompt.category,
        ", ".join(prompt.tags),
        prompt.rating,
        prompt.status,
        "Yes" if prompt.is_favourite else "No",
        "Yes" if prompt.is_pinned else "No",
    ]


PROMPT_HEADERS = [
    "ID",
    "Title",
    "Category",
    "Tags",
    "Rating",
    "Status",
    "Fav",
    "Pinned",
]


class Application:
    """
    Top-level application object that wires together every service
    and drives the interactive CLI.
    """

    def __init__(self) -> None:
        self.auth_service = AuthService(USERS_FILE)
        self.auth_service.create_default_admin()

        self.category_service = CategoryService(CATEGORIES_FILE)
        self.tag_service = TagService(TAGS_FILE)
        self.version_service = VersionService()
        self.undo_service = UndoService()

        self.prompt_service = PromptService(
            PROMPTS_FILE,
            self.category_service,
            self.tag_service,
            self.version_service,
            self.undo_service,
        )

        self.search_service = SearchService(SEARCH_HISTORY_FILE)
        self.duplicate_service = DuplicateService()
        self.import_service = ImportService(self.prompt_service)
        self.export_service = ExportService(EXPORT_DIR)
        self.backup_service = BackupService(DATA_DIR, BACKUP_DIR)
        self.activity_service = ActivityService(ACTIVITY_LOG_FILE)
        self.dashboard_service = DashboardService(
            self.prompt_service,
            self.category_service,
            self.tag_service,
            self.auth_service,
        )
        self.report_service = ReportService(self.dashboard_service, EXPORT_DIR)
        self.settings_service = SettingsService(SETTINGS_FILE)
        self.template_service = TemplateService()

    # ------------------------------------------------------------
    # Entry point
    # ------------------------------------------------------------

    def run(self) -> None:
        print(f"\n{'=' * 60}\n{MAIN_MENU_TITLE:^60}\n{'=' * 60}")
        while True:
            if not self.auth_service.is_authenticated:
                if not self._auth_menu():
                    break
                continue
            self._main_menu()

    # ------------------------------------------------------------
    # Authentication
    # ------------------------------------------------------------

    def _auth_menu(self) -> bool:
        print("\n--- Welcome ---")
        print("1. Login")
        print("2. Register")
        print("0. Exit")
        choice = input("Select an option: ").strip()

        if choice == "1":
            username = input("Username: ").strip()
            password = input("Password: ").strip()
            try:
                user = self.auth_service.login(username, password)
                self.activity_service.log(user.username, "LOGIN")
                print(f"Welcome back, {user.username}!")
            except PromptManagerError as exc:
                print(f"Error: {exc}")
            return True

        if choice == "2":
            username = input("Choose a username: ").strip()
            password = input(
                "Choose a password (upper, lower, digit, symbol, 8+ chars): "
            ).strip()
            try:
                self.auth_service.register_user(username, password, USER_ROLE)
                print("Registration successful. You can now log in.")
            except PromptManagerError as exc:
                print(f"Error: {exc}")
            return True

        if choice == "0":
            print("Goodbye!")
            return False

        print("Invalid option.")
        return True

    # ------------------------------------------------------------
    # Main menu
    # ------------------------------------------------------------

    def _main_menu(self) -> None:
        user = self.auth_service.current_user
        print(f"\n--- Main Menu ({user.username} | {user.role}) ---")
        print("1. Prompts")
        print("2. Categories")
        print("3. Tags")
        print("4. Search")
        print("5. Import / Export")
        print("6. Backup / Restore")
        print("7. Dashboard / Reports")
        print("8. Settings")
        print("9. Undo / Redo")
        print("10. Templates")
        if user.is_admin:
            print("11. User Management")
        print("0. Logout")

        choice = input("Select an option: ").strip()
        handlers = {
            "1": self._prompts_menu,
            "2": self._categories_menu,
            "3": self._tags_menu,
            "4": self._search_menu,
            "5": self._import_export_menu,
            "6": self._backup_menu,
            "7": self._dashboard_menu,
            "8": self._settings_menu,
            "9": self._undo_menu,
            "10": self._templates_menu,
        }
        if choice == "11" and user.is_admin:
            self._user_management_menu()
        elif choice == "0":
            self.activity_service.log(user.username, "LOGOUT")
            self.auth_service.logout()
        elif choice in handlers:
            try:
                handlers[choice]()
            except PromptManagerError as exc:
                print(f"Error: {exc}")
                _pause()
        else:
            print("Invalid option.")

    # ------------------------------------------------------------
    # Prompts
    # ------------------------------------------------------------

    def _prompts_menu(self) -> None:
        user = self.auth_service.current_user
        print("\n--- Prompts ---")
        print("1. Create prompt")
        print("2. List active prompts")
        print("3. View prompt")
        print("4. Update prompt")
        print("5. Rate prompt")
        print("6. Toggle favourite")
        print("7. Toggle pin")
        print("8. Archive prompt")
        print("9. Restore prompt")
        print("10. Move to trash")
        print("11. Permanently delete prompt")
        print("12. Empty trash")
        print("13. Version history")
        print("0. Back")

        choice = input("Select an option: ").strip()

        if choice == "1":
            title = input("Title: ").strip()
            content = input("Content: ").strip()
            category = input("Category [General]: ").strip() or "General"
            tags_raw = input("Tags (comma separated): ").strip()
            tags = [t.strip() for t in tags_raw.split(",") if t.strip()]
            rating = int(input("Rating (1-5) [1]: ").strip() or "1")
            prompt = self.prompt_service.create_prompt(
                title, content, user.username, category, tags, rating
            )
            self.activity_service.log(user.username, "PROMPT_CREATED", prompt.title)
            print(f"Created prompt '{prompt.title}' ({prompt.prompt_id[:8]}).")

        elif choice == "2":
            prompts = self.prompt_service.list_prompts()
            _print_table([_prompt_row(p) for p in prompts], PROMPT_HEADERS)

        elif choice == "3":
            prompt_id = self._resolve_prompt_id()
            prompt = self.prompt_service.get_prompt(prompt_id)
            self.prompt_service.record_view(prompt_id)
            print(f"\nTitle: {prompt.title}")
            print(f"Category: {prompt.category}")
            print(f"Tags: {', '.join(prompt.tags)}")
            print(f"Rating: {prompt.rating}/5")
            print(f"Status: {prompt.status}")
            print(f"Views: {prompt.view_count}  Usage: {prompt.usage_count}")
            print(f"\nContent:\n{prompt.content}")

        elif choice == "4":
            prompt_id = self._resolve_prompt_id()
            title = input("New title (blank to keep): ").strip() or None
            content = input("New content (blank to keep): ").strip() or None
            category = input("New category (blank to keep): ").strip() or None
            tags_raw = input("New tags, comma separated (blank to keep): ").strip()
            tags = [t.strip() for t in tags_raw.split(",") if t.strip()] or None
            self.prompt_service.update_prompt(
                prompt_id,
                user.username,
                title=title,
                content=content,
                category=category,
                tags=tags,
            )
            self.activity_service.log(user.username, "PROMPT_UPDATED", prompt_id)
            print("Prompt updated.")

        elif choice == "5":
            prompt_id = self._resolve_prompt_id()
            rating = int(input("New rating (1-5): ").strip())
            self.prompt_service.rate_prompt(prompt_id, rating)
            print("Rating updated.")

        elif choice == "6":
            prompt_id = self._resolve_prompt_id()
            prompt = self.prompt_service.get_prompt(prompt_id)
            if prompt.is_favourite:
                self.prompt_service.unmark_favourite(prompt_id)
            else:
                self.prompt_service.mark_favourite(prompt_id)
            print("Favourite status toggled.")

        elif choice == "7":
            prompt_id = self._resolve_prompt_id()
            prompt = self.prompt_service.get_prompt(prompt_id)
            if prompt.is_pinned:
                self.prompt_service.unpin_prompt(prompt_id)
            else:
                self.prompt_service.pin_prompt(prompt_id)
            print("Pin status toggled.")

        elif choice == "8":
            prompt_id = self._resolve_prompt_id()
            self.prompt_service.archive_prompt(prompt_id)
            print("Prompt archived.")

        elif choice == "9":
            prompt_id = self._resolve_prompt_id()
            self.prompt_service.restore_prompt(prompt_id)
            print("Prompt restored.")

        elif choice == "10":
            prompt_id = self._resolve_prompt_id()
            self.prompt_service.delete_prompt(prompt_id)
            print("Prompt moved to trash.")

        elif choice == "11":
            prompt_id = self._resolve_prompt_id()
            confirm = input("Type 'yes' to permanently delete: ").strip().lower()
            if confirm == "yes":
                self.prompt_service.permanently_delete_prompt(prompt_id)
                print("Prompt permanently deleted.")

        elif choice == "12":
            removed = self.prompt_service.empty_trash()
            print(f"Removed {removed} prompt(s) from trash.")

        elif choice == "13":
            prompt_id = self._resolve_prompt_id()
            prompt = self.prompt_service.get_prompt(prompt_id)
            versions = self.version_service.list_versions(prompt)
            rows = [[v.version_number, v.editor, v.created_at] for v in versions]
            _print_table(rows, ["Version", "Editor", "Created At"])

        elif choice == "0":
            return
        else:
            print("Invalid option.")

        _pause()

    def _resolve_prompt_id(self) -> str:
        """
        Ask the user for a prompt ID prefix (or full ID) and resolve
        it to a full prompt ID.
        """
        needle = input("Prompt ID (full or first 8 chars): ").strip()
        for prompt in self.prompt_service.list_prompts(include_all=True):
            if prompt.prompt_id == needle or prompt.prompt_id.startswith(needle):
                return prompt.prompt_id
        raise ValidationError(f"No prompt found matching '{needle}'.")

    # ------------------------------------------------------------
    # Categories
    # ------------------------------------------------------------

    def _categories_menu(self) -> None:
        print("\n--- Categories ---")
        print("1. Create category")
        print("2. List categories")
        print("3. Rename category")
        print("4. Delete category")
        print("5. Category statistics")
        print("0. Back")

        choice = input("Select an option: ").strip()

        if choice == "1":
            name = input("Category name: ").strip()
            description = input("Description: ").strip()
            self.category_service.create_category(name, description)
            print("Category created.")

        elif choice == "2":
            categories = self.category_service.list_categories()
            rows = [[c.name, c.description, c.prompt_count, "Yes" if c.is_active else "No"] for c in categories]
            _print_table(rows, ["Name", "Description", "Prompts", "Active"])

        elif choice == "3":
            old_name = input("Existing category name: ").strip()
            new_name = input("New category name: ").strip()
            self.category_service.rename_category(old_name, new_name)
            print("Category renamed.")

        elif choice == "4":
            name = input("Category name to delete: ").strip()
            force = input("Force delete even if it has prompts? (y/n): ").strip().lower() == "y"
            self.category_service.delete_category(name, force)
            print("Category deleted.")

        elif choice == "5":
            stats = self.category_service.category_statistics()
            for key, value in stats.items():
                print(f"{key.replace('_', ' ').title()}: {value}")

        elif choice == "0":
            return
        else:
            print("Invalid option.")

        _pause()

    # ------------------------------------------------------------
    # Tags
    # ------------------------------------------------------------

    def _tags_menu(self) -> None:
        print("\n--- Tags ---")
        print("1. Create tag")
        print("2. List tags")
        print("3. Rename tag")
        print("4. Delete tag")
        print("5. Popular tags")
        print("0. Back")

        choice = input("Select an option: ").strip()

        if choice == "1":
            name = input("Tag name: ").strip()
            self.tag_service.create_tag(name)
            print("Tag created.")

        elif choice == "2":
            tags = self.tag_service.list_tags()
            rows = [[t.name, t.usage_count, "Yes" if t.is_active else "No"] for t in tags]
            _print_table(rows, ["Name", "Usage", "Active"])

        elif choice == "3":
            old_name = input("Existing tag name: ").strip()
            new_name = input("New tag name: ").strip()
            self.tag_service.rename_tag(old_name, new_name)
            print("Tag renamed.")

        elif choice == "4":
            name = input("Tag name to delete: ").strip()
            force = input("Force delete even if in use? (y/n): ").strip().lower() == "y"
            self.tag_service.delete_tag(name, force)
            print("Tag deleted.")

        elif choice == "5":
            minimum = int(input("Minimum usage [1]: ").strip() or "1")
            tags = self.tag_service.popular_tags(minimum)
            rows = [[t.name, t.usage_count] for t in tags]
            _print_table(rows, ["Name", "Usage"])

        elif choice == "0":
            return
        else:
            print("Invalid option.")

        _pause()

    # ------------------------------------------------------------
    # Search
    # ------------------------------------------------------------

    def _search_menu(self) -> None:
        user = self.auth_service.current_user
        print("\n--- Search ---")
        print("1. Keyword search")
        print("2. Regex search")
        print("3. Filter by category")
        print("4. Filter by tag")
        print("5. Favourites")
        print("6. Duplicate report")
        print("0. Back")

        choice = input("Select an option: ").strip()
        prompts = self.prompt_service.list_prompts(include_all=True)

        if choice == "1":
            query = input("Search keyword: ").strip()
            results = self.search_service.search(prompts, query, username=user.username)
            _print_table([_prompt_row(p) for p in results], PROMPT_HEADERS)

        elif choice == "2":
            pattern = input("Regex pattern: ").strip()
            results = self.search_service.regex_search(prompts, pattern, username=user.username)
            _print_table([_prompt_row(p) for p in results], PROMPT_HEADERS)

        elif choice == "3":
            category = input("Category: ").strip()
            results = self.search_service.filter_by_category(prompts, category)
            _print_table([_prompt_row(p) for p in results], PROMPT_HEADERS)

        elif choice == "4":
            tag = input("Tag: ").strip()
            results = self.search_service.filter_by_tag(prompts, tag)
            _print_table([_prompt_row(p) for p in results], PROMPT_HEADERS)

        elif choice == "5":
            results = self.search_service.favourites(prompts)
            _print_table([_prompt_row(p) for p in results], PROMPT_HEADERS)

        elif choice == "6":
            report = self.duplicate_service.duplicate_report(prompts)
            for key, value in report.items():
                print(f"{key.replace('_', ' ').title()}: {value}")

        elif choice == "0":
            return
        else:
            print("Invalid option.")

        _pause()

    # ------------------------------------------------------------
    # Import / Export
    # ------------------------------------------------------------

    def _import_export_menu(self) -> None:
        user = self.auth_service.current_user
        print("\n--- Import / Export ---")
        print("1. Import prompts from JSON")
        print("2. Export prompts to JSON")
        print("3. Export prompts to CSV")
        print("4. Export prompts to Markdown")
        print("5. Export prompts to Text")
        print("0. Back")

        choice = input("Select an option: ").strip()

        if choice == "1":
            path = Path(input("Path to JSON file: ").strip())
            summary = self.import_service.import_from_json(path, user.username)
            print(
                f"Imported: {summary['imported']}  "
                f"Skipped: {summary['skipped']}  "
                f"Failed: {summary['failed']}"
            )
            for error in summary["errors"]:
                print(f"  - {error}")

        elif choice in {"2", "3", "4", "5"}:
            filename = input("Output filename: ").strip()
            prompts = self.prompt_service.list_prompts(include_all=True)
            export_map = {
                "2": self.export_service.export_json,
                "3": self.export_service.export_csv,
                "4": self.export_service.export_markdown,
                "5": self.export_service.export_text,
            }
            path = export_map[choice](prompts, filename)
            print(f"Exported to '{path}'.")

        elif choice == "0":
            return
        else:
            print("Invalid option.")

        _pause()

    # ------------------------------------------------------------
    # Backup / Restore
    # ------------------------------------------------------------

    def _backup_menu(self) -> None:
        print("\n--- Backup / Restore ---")
        print("1. Create backup")
        print("2. List backups")
        print("3. Restore from backup")
        print("0. Back")

        choice = input("Select an option: ").strip()

        if choice == "1":
            path = self.backup_service.create_backup()
            print(f"Backup created at '{path}'.")

        elif choice == "2":
            backups = self.backup_service.list_backups()
            for backup in backups:
                print(f"  - {backup.name}")

        elif choice == "3":
            backups = self.backup_service.list_backups()
            for index, backup in enumerate(backups, start=1):
                print(f"{index}. {backup.name}")
            selection = int(input("Select backup number: ").strip())
            self.backup_service.restore_backup(backups[selection - 1])
            print("Restore complete. Restart the application to reload all data.")

        elif choice == "0":
            return
        else:
            print("Invalid option.")

        _pause()

    # ------------------------------------------------------------
    # Dashboard / Reports
    # ------------------------------------------------------------

    def _dashboard_menu(self) -> None:
        print("\n--- Dashboard / Reports ---")
        print("1. Overview")
        print("2. Top categories")
        print("3. Top tags")
        print("4. Generate text report")
        print("5. Generate Markdown report")
        print("0. Back")

        choice = input("Select an option: ").strip()

        if choice == "1":
            overview = self.dashboard_service.overview()
            for key, value in overview.items():
                print(f"{key.replace('_', ' ').title()}: {value}")

        elif choice == "2":
            for name, count in self.dashboard_service.top_categories():
                print(f"{name}: {count}")

        elif choice == "3":
            for name, count in self.dashboard_service.top_tags():
                print(f"{name}: {count}")

        elif choice == "4":
            path = self.report_service.generate_text_report()
            print(f"Report saved to '{path}'.")

        elif choice == "5":
            path = self.report_service.generate_markdown_report()
            print(f"Report saved to '{path}'.")

        elif choice == "0":
            return
        else:
            print("Invalid option.")

        _pause()

    # ------------------------------------------------------------
    # Settings
    # ------------------------------------------------------------

    def _settings_menu(self) -> None:
        print("\n--- Settings ---")
        print("1. View all settings")
        print("2. Get a setting")
        print("3. Set a setting")
        print("4. Reset to defaults")
        print("0. Back")

        choice = input("Select an option: ").strip()

        if choice == "1":
            settings = self.settings_service.all_settings()
            print(settings)

        elif choice == "2":
            key = input("Setting key (dot notation, e.g. prompt.default_category): ").strip()
            print(self.settings_service.get(key))

        elif choice == "3":
            key = input("Setting key: ").strip()
            value = input("New value: ").strip()
            self.settings_service.set(key, value)
            print("Setting updated.")

        elif choice == "4":
            self.settings_service.reset_to_defaults()
            print("Settings reset.")

        elif choice == "0":
            return
        else:
            print("Invalid option.")

        _pause()

    # ------------------------------------------------------------
    # Undo / Redo
    # ------------------------------------------------------------

    def _undo_menu(self) -> None:
        print("\n--- Undo / Redo ---")
        print("1. Undo last action")
        print("2. Redo last undone action")
        print("3. View undo history")
        print("0. Back")

        choice = input("Select an option: ").strip()

        if choice == "1":
            description = self.undo_service.undo()
            print(f"Undone: {description}")

        elif choice == "2":
            description = self.undo_service.redo()
            print(f"Redone: {description}")

        elif choice == "3":
            for description in self.undo_service.history():
                print(f"  - {description}")

        elif choice == "0":
            return
        else:
            print("Invalid option.")

        _pause()

    # ------------------------------------------------------------
    # Templates
    # ------------------------------------------------------------

    def _templates_menu(self) -> None:
        print("\n--- Templates ---")
        print("1. Extract variables from text")
        print("2. Render a template")
        print("0. Back")

        choice = input("Select an option: ").strip()

        if choice == "1":
            text = input("Template content: ").strip()
            variables = self.template_service.extract_variables(text)
            print(f"Variables: {variables}")

        elif choice == "2":
            text = input("Template content: ").strip()
            variables = self.template_service.extract_variables(text)
            values = {}
            for variable in variables:
                values[variable] = input(f"Value for '{variable}': ").strip()
            print(self.template_service.render(text, values))

        elif choice == "0":
            return
        else:
            print("Invalid option.")

        _pause()

    # ------------------------------------------------------------
    # User management (admin only)
    # ------------------------------------------------------------

    def _user_management_menu(self) -> None:
        print("\n--- User Management ---")
        print("1. List users")
        print("2. Deactivate user")
        print("3. Activate user")
        print("4. Change user role")
        print("5. Unlock user")
        print("6. Reset user password")
        print("7. Delete user")
        print("0. Back")

        choice = input("Select an option: ").strip()

        if choice == "1":
            users = self.auth_service.all_users()
            rows = [
                [u.username, u.role, "Yes" if u.is_active else "No", u.last_login]
                for u in users
            ]
            _print_table(rows, ["Username", "Role", "Active", "Last Login"])

        elif choice == "2":
            username = input("Username to deactivate: ").strip()
            self.auth_service.deactivate_user(username)
            print("User deactivated.")

        elif choice == "3":
            username = input("Username to activate: ").strip()
            self.auth_service.activate_user(username)
            print("User activated.")

        elif choice == "4":
            username = input("Username: ").strip()
            role = input("New role (Admin/User): ").strip()
            self.auth_service.change_role(username, role)
            print("Role updated.")

        elif choice == "5":
            username = input("Username to unlock: ").strip()
            self.auth_service.unlock_user(username)
            print("User unlocked.")

        elif choice == "6":
            username = input("Username: ").strip()
            new_password = input("New password: ").strip()
            self.auth_service.reset_password(username, new_password)
            print("Password reset.")

        elif choice == "7":
            username = input("Username to delete: ").strip()
            self.auth_service.delete_user(username)
            print("User deleted.")

        elif choice == "0":
            return
        else:
            print("Invalid option.")

        _pause()


def main() -> None:
    try:
        Application().run()
    except KeyboardInterrupt:
        print("\nGoodbye!")
        sys.exit(0)


if __name__ == "__main__":
    main()