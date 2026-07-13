"""
models
======

Data model package for the AI Prompt Management System.

This package contains the application's core business entities.

Modules
-------
- user.py
- prompt.py
- category.py
- tag.py
- version.py

These models are intentionally lightweight and contain only the data
representation and model-specific behavior. Business logic belongs in
the service layer.
"""

from .category import Category
from .prompt import Prompt
from .tag import Tag
from .user import User
from .version import Version

__all__:list[str]=[
    "User",
    "Prompt",
    "Category",
    "Tag",
    "Version",
]
