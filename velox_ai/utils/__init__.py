"""Utility modules for Compass-Init.

This package contains shared utility functions used across the project:
- file_ops: File system operations (atomic writes, path handling)
- validators: Input validation with clear error messages
- git_ops: Git repository operations
- console: Rich console utilities for consistent output

Example:
    Using validators::

        from compass_init.utils.validators import validate_project_name

        name = validate_project_name("My-Project")  # Returns "my_project"
"""

__all__: list[str] = []
