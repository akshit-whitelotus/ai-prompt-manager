"""
file_handler.py
===============

Centralized file handling utilities for the AI Prompt Management System.

Responsibilities
----------------
- Safe JSON read/write
- CSV import/export
- Text/Markdown read/write
- Atomic writes
- Automatic directory creation
- File backup helper
- Generic file existence utilities

All file operations should go through this module instead of directly
using open() throughout the project.
"""

from __future__ import annotations
import json
import csv
import shutil
import tempfile
from collections.abc import Generator
from contextlib import contextmanager
from pathlib import Path
from typing import Any

from utils.constants import FILE_ENCODING
from utils.exceptions import (
    CSVFileError,
    JSONFileError,
    FileHandlerError,
    FileNotFoundCustomError,
)

class FileHandler:
    """
    Utility class responsible for all filesystem interactions.
    """
    @staticmethod
    def ensure_directory(path:Path) -> None:
        """
        Create a directory if it does not already exist.
        Args:
            path: Directory path.
        """
        path.mkdir(parents=True, exist_ok=True)
    @staticmethod
    def ensure_parent_directory(path:Path)->None:
        """
        Ensure the parent directory of a file exists.
        Args:
            path: File path.
        """
        path.parent.mkdir(parents=True,exist_ok=True)
    @staticmethod
    def file_exists(path:Path)->bool:
        """
        Check whether a file exists.
        Args:
            path: File path.
        Returns:
            True if the file exists.
        """
        return path.exists() and path.is_file()
    @staticmethod
    @staticmethod
    def read_json(path, default=None):
        if default is None:
            default = []

        path = Path(path)

        if not path.exists():
            return default

        if path.stat().st_size == 0:
            return default

        try:
            with open(path, "r", encoding="utf-8") as file:
                return json.load(file)
        except json.JSONDecodeError:
            return default
    @staticmethod
    def write_json(path: Path,data: Any,*, indent: int = 4,) -> None: #seriliazer ,des
        # python = {
        #     "int": int,
        #     "float": float,
        #     "str": str,
        #     "bool": bool,
        #     "list": list,
        #     "dict": dict,
        #     "NoneType": type(None),
        # }

        """
        Write JSON atomically.
        Args:
            path:
                Destination file.
            data:
                Serializable object.
            indent:
                JSON indentation.
        """
        FileHandler.ensure_parent_directory(path)
        temp_file = None
        try:
            with tempfile.NamedTemporaryFile(mode="w",encoding=FILE_ENCODING, delete=False,dir=path.parent,) as temp:
                json.dump( data, temp,indent=indent,ensure_ascii=False,)
                temp_file = Path(temp.name)
            temp_file.replace(path)
        except Exception as exc:
            if temp_file and temp_file.exists():
                temp_file.unlink(missing_ok=True)
            raise JSONFileError(str(exc)) from exc
    @staticmethod
    def write_csv(path: Path, rows: list[dict[str, Any]],) -> None:
        """
        Write dictionaries to CSV.
        Args:
            path:
                Destination CSV.
            rows:
                List of dictionaries.
        """
        FileHandler.ensure_parent_directory(path)
        if not rows:
            raise CSVFileError("No data supplied.")
        try:
            with path.open("w",newline="",  encoding=FILE_ENCODING,) as file:
                writer = csv.DictWriter(file,fieldnames=list(rows[0].keys()),)
                writer.writeheader()
                writer.writerows(rows)
        except OSError as exc:
            raise CSVFileError(str(exc)) from exc
    @staticmethod
    def read_csv( path: Path,) -> list[dict[str, str]]:
        """
        Read CSV file.
        Args:
            path:
                CSV file.
        Returns:
            List of dictionaries.
        """
        if not FileHandler.file_exists(path):
            raise FileNotFoundCustomError(f"{path} not found.")
        try:
            with path.open("r", newline="", encoding=FILE_ENCODING,) as file:
                return list(csv.DictReader(file))
        except OSError as exc:
            raise CSVFileError(str(exc)) from exc
    @staticmethod
    def write_text( path: Path, content: str, ) -> None:
        """
        Write plain text.
        Args:
            path:
                Destination file.
            content:
                Text content.
        """
        FileHandler.ensure_parent_directory(path)
        try:
            path.write_text(content,encoding=FILE_ENCODING,)
        except OSError as exc:
            raise FileHandlerError(str(exc)) from exc
    @staticmethod
    def read_text( path: Path,) -> str:
        """
        Read text file.
        Args:
            path:
                Source file.
        Returns:
            File content.
        """
        if not FileHandler.file_exists(path):
            raise FileNotFoundCustomError(f"{path} not found.")
        try:
            return path.read_text(encoding=FILE_ENCODING, )
        except OSError as exc:
            raise FileHandlerError(str(exc)) from exc
    @staticmethod
    def copy_file(source: Path, destination: Path,) -> None:
        """
        Copy one file.
        Args:
            source:
                Source file.
            destination:
                Destination file.
        """
        if not FileHandler.file_exists(source):
            raise FileNotFoundCustomError(
                f"{source} not found."
            )
        FileHandler.ensure_parent_directory(destination)
        shutil.copy2(source, destination)
    @staticmethod
    def delete_file(path: Path) -> None:
        """
        Delete a file.
        Args:
            path:
                File path.
        """
        if path.exists():
            path.unlink()
    @staticmethod
    @contextmanager
    def open_file(path: Path, mode: str,) -> Generator[Any, None, None]:
        """
        Context manager for opening files.
        Example:
            with FileHandler.open_file(path, "r") as file:
        ...
        Args:
            path:
                File path.
            mode:
                File mode.
        """
        FileHandler.ensure_parent_directory(path)
        file = path.open(mode, encoding=FILE_ENCODING,)
        try:
            yield file
        finally:
            file.close()