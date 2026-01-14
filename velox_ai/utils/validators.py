"""Input validation functions for Compass-Init.

This module provides validation functions for user input including
project names, paths, and configuration values. All validators return
normalized values or raise ValidationError with actionable suggestions.

Example:
    Validating a project name::

        from compass_init.utils.validators import validate_project_name

        try:
            name = validate_project_name("My-Project")
            print(name)  # "my_project"
        except ValidationError as e:
            print(f"Error: {e.message}")
            print(f"Suggestion: {e.suggestion}")
"""

from __future__ import annotations

import keyword
import os
import re
from pathlib import Path
from typing import Callable, Dict, List, Optional

from compass_init.exceptions import ValidationError

# Supported project types
SUPPORTED_PROJECT_TYPES: List[str] = ["cli", "api", "lib", "fullstack"]

# Supported licenses
SUPPORTED_LICENSES: List[str] = ["MIT", "Apache-2.0", "GPL-3.0", "BSD-3-Clause", "ISC", "Unlicense"]

# Python reserved words that cannot be used as project names
PYTHON_RESERVED: set[str] = set(keyword.kwlist) | {
    "test",
    "tests",
    "setup",
    "pip",
    "easy_install",
    "pkg_resources",
    "site",
    "sitecustomize",
    "usercustomize",
}

# Regex pattern for valid project names
# Must start with letter, can contain letters, numbers, underscores, hyphens
PROJECT_NAME_PATTERN = re.compile(r"^[a-zA-Z][a-zA-Z0-9_-]*$")


def validate_project_name(name: str) -> str:
    """Validate and normalize a project name.

    Ensures the name follows Python package naming conventions:
    - Starts with a letter
    - Contains only letters, numbers, underscores, hyphens
    - Is not a Python reserved word
    - Is not empty

    Args:
        name: The proposed project name.

    Returns:
        The normalized project name (lowercase, hyphens converted to underscores).

    Raises:
        ValidationError: If the name is invalid with a helpful suggestion.

    Example:
        >>> validate_project_name("My-Project")
        'my_project'
        >>> validate_project_name("123invalid")
        ValidationError: Project name must start with a letter
    """
    # Check for empty name
    if not name or not name.strip():
        raise ValidationError(
            "Project name cannot be empty",
            suggestion="Provide a name like 'my-project' or 'my_app'",
        )

    # Strip whitespace
    name = name.strip()

    # Check for spaces
    if " " in name:
        suggested_name = name.replace(" ", "_").lower()
        raise ValidationError(
            f"Project name '{name}' cannot contain spaces",
            suggestion=f"Use '{suggested_name}' or '{name.replace(' ', '-').lower()}' instead",
        )

    # Check for invalid characters
    if not PROJECT_NAME_PATTERN.match(name):
        if name[0].isdigit():
            raise ValidationError(
                f"Project name '{name}' must start with a letter",
                suggestion=f"Use 'project_{name}' or rename to start with a letter",
            )
        else:
            # Find invalid characters
            invalid_chars = set(re.findall(r"[^a-zA-Z0-9_-]", name))
            raise ValidationError(
                f"Project name '{name}' contains invalid characters: {invalid_chars}",
                suggestion="Use only letters, numbers, underscores, and hyphens",
            )

    # Normalize: lowercase and convert hyphens to underscores
    normalized = name.lower().replace("-", "_")

    # Check against reserved words
    if normalized in PYTHON_RESERVED:
        raise ValidationError(
            f"Project name '{normalized}' is a Python reserved word",
            suggestion=f"Use '{normalized}_project' or '{normalized}_app' instead",
        )

    # Check minimum length
    if len(normalized) < 2:
        raise ValidationError(
            f"Project name '{normalized}' is too short (minimum 2 characters)",
            suggestion="Use a more descriptive name",
        )

    # Check maximum length (PyPI limit is 214 characters)
    if len(normalized) > 100:
        raise ValidationError(
            f"Project name is too long ({len(normalized)} characters, maximum 100)",
            suggestion="Use a shorter, more concise name",
        )

    return normalized


def validate_path(path: Path | str, *, must_exist: bool = False) -> Path:
    """Validate and resolve a file system path.

    Ensures the path is safe and accessible:
    - No path traversal attacks (..)
    - Resolves to absolute path
    - Optionally checks if path exists
    - Checks if parent directory is writable

    Args:
        path: The path to validate (string or Path object).
        must_exist: If True, raise error if path doesn't exist.

    Returns:
        The resolved absolute Path object.

    Raises:
        ValidationError: If the path is invalid or inaccessible.

    Example:
        >>> validate_path("./output")
        PosixPath('/current/dir/output')
        >>> validate_path("../../../etc/passwd")
        ValidationError: Path contains potentially unsafe traversal
    """
    # Convert to Path if string
    if isinstance(path, str):
        path = Path(path)

    # Check for path traversal patterns
    path_str = str(path)
    if ".." in path_str:
        raise ValidationError(
            f"Path '{path}' contains potentially unsafe traversal (..)",
            suggestion="Use absolute paths or paths without '..'",
        )

    # Resolve to absolute path
    try:
        resolved = path.resolve()
    except (OSError, RuntimeError) as e:
        raise ValidationError(
            f"Cannot resolve path '{path}': {e}",
            suggestion="Check that the path is valid and accessible",
        )

    # Check existence if required
    if must_exist and not resolved.exists():
        raise ValidationError(
            f"Path '{resolved}' does not exist",
            suggestion="Create the directory first or use a different path",
        )

    # Check if parent is writable (for new files/directories)
    if not must_exist:
        parent = resolved.parent
        if parent.exists() and not os.access(parent, os.W_OK):
            raise ValidationError(
                f"Cannot write to directory '{parent}'",
                suggestion="Choose a directory where you have write permissions",
            )

    return resolved


def validate_project_type(type_: str) -> str:
    """Validate a project type.

    Ensures the type is one of the supported project types.

    Args:
        type_: The project type to validate.

    Returns:
        The validated project type (lowercase).

    Raises:
        ValidationError: If the type is not supported.

    Example:
        >>> validate_project_type("CLI")
        'cli'
        >>> validate_project_type("invalid")
        ValidationError: Unknown project type 'invalid'
    """
    if not type_ or not type_.strip():
        raise ValidationError(
            "Project type cannot be empty",
            suggestion=f"Choose one of: {', '.join(SUPPORTED_PROJECT_TYPES)}",
        )

    normalized = type_.strip().lower()

    if normalized not in SUPPORTED_PROJECT_TYPES:
        raise ValidationError(
            f"Unknown project type '{type_}'",
            suggestion=f"Supported types: {', '.join(SUPPORTED_PROJECT_TYPES)}",
        )

    return normalized


def validate_python_version(version: str) -> str:
    """Validate a Python version string.

    Ensures the version is a valid Python version (3.9+).

    Args:
        version: The Python version string (e.g., "3.11", "3.9").

    Returns:
        The validated version string.

    Raises:
        ValidationError: If the version is invalid.

    Example:
        >>> validate_python_version("3.11")
        '3.11'
        >>> validate_python_version("2.7")
        ValidationError: Python version must be 3.9 or higher
    """
    if not version:
        return "3.11"  # Default

    # Parse version
    version = version.strip()
    pattern = re.compile(r"^3\.(\d+)$")
    match = pattern.match(version)

    if not match:
        raise ValidationError(
            f"Invalid Python version format '{version}'",
            suggestion="Use format like '3.9', '3.10', '3.11', or '3.12'",
        )

    minor = int(match.group(1))
    if minor < 9:
        raise ValidationError(
            f"Python version {version} is not supported",
            suggestion="Use Python 3.9 or higher (recommended: 3.11)",
        )

    return version


def validate_license(license_: str) -> str:
    """Validate a license identifier.

    Ensures the license is one of the supported licenses.

    Args:
        license_: The license identifier to validate.

    Returns:
        The validated license identifier.

    Raises:
        ValidationError: If the license is not supported.

    Example:
        >>> validate_license("mit")
        'MIT'
        >>> validate_license("GPL")
        ValidationError: Unknown license 'GPL'
    """
    if not license_:
        return "MIT"  # Default

    # Check case-insensitive
    license_upper = license_.strip().upper()
    for supported in SUPPORTED_LICENSES:
        if supported.upper() == license_upper:
            return supported

    raise ValidationError(
        f"Unknown license '{license_}'",
        suggestion=f"Supported licenses: {', '.join(SUPPORTED_LICENSES)}",
    )


def validate_author(author: str) -> str:
    """Validate an author name.

    Basic validation for author name - allows most characters
    but prevents obviously invalid input.

    Args:
        author: The author name to validate.

    Returns:
        The validated (stripped) author name.

    Raises:
        ValidationError: If the author name is invalid.

    Example:
        >>> validate_author("  John Doe  ")
        'John Doe'
    """
    if not author:
        return ""  # Author is optional

    author = author.strip()

    # Check for obviously invalid input
    if len(author) > 200:
        raise ValidationError(
            "Author name is too long (maximum 200 characters)",
            suggestion="Use a shorter name",
        )

    return author


def validate_description(description: str) -> str:
    """Validate a project description.

    Basic validation for project description.

    Args:
        description: The description to validate.

    Returns:
        The validated (stripped) description.

    Raises:
        ValidationError: If the description is invalid.

    Example:
        >>> validate_description("  A cool project  ")
        'A cool project'
    """
    if not description:
        return ""  # Description is optional

    description = description.strip()

    # Check for obviously invalid input
    if len(description) > 500:
        raise ValidationError(
            "Description is too long (maximum 500 characters)",
            suggestion="Use a shorter, more concise description",
        )

    return description


# Registry of all validators by name
VALIDATORS: Dict[str, Callable[..., str | Path]] = {
    "project_name": validate_project_name,
    "path": validate_path,
    "project_type": validate_project_type,
    "python_version": validate_python_version,
    "license": validate_license,
    "author": validate_author,
    "description": validate_description,
}


def get_validator(name: str) -> Optional[Callable[..., str | Path]]:
    """Get a validator function by name.

    Args:
        name: The name of the validator.

    Returns:
        The validator function, or None if not found.

    Example:
        >>> validator = get_validator("project_name")
        >>> validator("My-Project")
        'my_project'
    """
    return VALIDATORS.get(name)
