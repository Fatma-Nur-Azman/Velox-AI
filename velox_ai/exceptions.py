"""Custom exception hierarchy for Compass-Init.

This module defines all custom exceptions used throughout the project.
All exceptions inherit from CompassError and provide actionable error
messages with suggestions and documentation links.

Example:
    Raising a validation error::

        raise ValidationError(
            "Project name 'my project' contains spaces",
            suggestion="Use 'my_project' or 'my-project' instead",
            docs_link="https://compass-init.dev/docs/naming"
        )

    Handling errors::

        try:
            validate_project_name(name)
        except ValidationError as e:
            console.print(f"[red]Error:[/red] {e.message}")
            if e.suggestion:
                console.print(f"[yellow]Suggestion:[/yellow] {e.suggestion}")
"""

from __future__ import annotations

from typing import Optional


class CompassError(Exception):
    """Base exception for all Compass-Init errors.

    All custom exceptions in this project inherit from this class.
    Provides structured error information with actionable suggestions.

    Attributes:
        message: The main error message describing what went wrong.
        suggestion: Optional suggestion for how to fix the error.
        docs_link: Optional link to relevant documentation.

    Example:
        >>> raise CompassError(
        ...     "Something went wrong",
        ...     suggestion="Try doing X instead",
        ...     docs_link="https://docs.example.com/errors"
        ... )
    """

    def __init__(
        self,
        message: str,
        *,
        suggestion: Optional[str] = None,
        docs_link: Optional[str] = None,
    ) -> None:
        """Initialize a CompassError.

        Args:
            message: The main error message.
            suggestion: Optional suggestion for fixing the error.
            docs_link: Optional link to documentation.
        """
        super().__init__(message)
        self.message = message
        self.suggestion = suggestion
        self.docs_link = docs_link

    def __str__(self) -> str:
        """Return the error message."""
        return self.message

    def __repr__(self) -> str:
        """Return a detailed representation of the error."""
        parts = [f"{self.__class__.__name__}({self.message!r}"]
        if self.suggestion:
            parts.append(f", suggestion={self.suggestion!r}")
        if self.docs_link:
            parts.append(f", docs_link={self.docs_link!r}")
        parts.append(")")
        return "".join(parts)


class ValidationError(CompassError):
    """Raised when input validation fails.

    This exception is raised when user input doesn't meet the required
    criteria, such as invalid project names, paths, or configuration values.

    Example:
        >>> raise ValidationError(
        ...     "Project name '123project' must start with a letter",
        ...     suggestion="Use 'project123' instead"
        ... )
    """

    pass


class GenerationError(CompassError):
    """Raised when project generation fails.

    This exception is raised when the project generation process
    encounters an error, such as file system issues or template errors.

    Example:
        >>> raise GenerationError(
        ...     "Failed to create directory 'src/'",
        ...     suggestion="Check write permissions for the output directory"
        ... )
    """

    pass


class TemplateError(CompassError):
    """Raised when template rendering fails.

    This exception is raised when Jinja2 template rendering encounters
    an error, such as missing variables or syntax errors in templates.

    Example:
        >>> raise TemplateError(
        ...     "Template 'setup.py.j2' has undefined variable 'project_name'",
        ...     suggestion="Ensure all required variables are provided in config"
        ... )
    """

    pass


class ConfigError(CompassError):
    """Raised when configuration is invalid.

    This exception is raised when loading or parsing configuration
    files fails, or when required configuration values are missing.

    Example:
        >>> raise ConfigError(
        ...     "Config file 'compass.yaml' has invalid syntax at line 15",
        ...     suggestion="Check YAML syntax with a validator"
        ... )
    """

    pass


class FileOperationError(CompassError):
    """Raised when file operations fail.

    This exception is raised when file system operations like
    reading, writing, or deleting files encounter errors.

    Example:
        >>> raise FileOperationError(
        ...     "Cannot write to '/read-only/path'",
        ...     suggestion="Choose a writable output directory"
        ... )
    """

    pass


class GitError(CompassError):
    """Raised when git operations fail.

    This exception is raised when git-related operations like
    initializing a repository or making commits fail.

    Example:
        >>> raise GitError(
        ...     "Git is not installed on this system",
        ...     suggestion="Install git: https://git-scm.com/downloads"
        ... )
    """

    pass
