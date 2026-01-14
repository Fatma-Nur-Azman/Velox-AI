"""Configuration management for Compass-Init.

This module provides the ProjectConfig dataclass for managing project
configuration, including loading from YAML files, merging with CLI
arguments, and validation.

Example:
    Creating a configuration::

        from compass_init.config import ProjectConfig
        from pathlib import Path

        config = ProjectConfig(
            name="my-project",
            project_type="cli",
            output_dir=Path.cwd(),
        )

    Loading from YAML::

        config = ProjectConfig.from_yaml(Path("compass.yaml"))

    Merging CLI args::

        config = config.merge(name="override-name", use_docker=True)
"""

from __future__ import annotations

from dataclasses import dataclass, field, asdict
from pathlib import Path
from typing import Any, Dict, List, Optional

import yaml

from compass_init.exceptions import ConfigError, ValidationError
from compass_init.utils.validators import (
    validate_project_name,
    validate_path,
    validate_project_type,
    validate_python_version,
    validate_license,
    validate_author,
    validate_description,
    SUPPORTED_PROJECT_TYPES,
    SUPPORTED_LICENSES,
)


@dataclass
class ProjectConfig:
    """Configuration for project generation.

    This dataclass holds all configuration options for generating a new
    project. It validates all inputs on initialization and provides
    methods for loading from files and merging configurations.

    Attributes:
        name: The project name (will be normalized to lowercase with underscores).
        project_type: Type of project (cli, api, lib, fullstack).
        output_dir: Directory where the project will be created.
        author: Author name (optional, can be auto-detected from git).
        description: Project description (optional).
        python_version: Minimum Python version (default: "3.11").
        use_docker: Whether to include Docker configuration.
        use_github_actions: Whether to include GitHub Actions CI.
        use_git: Whether to initialize a git repository.
        license: License type (default: "MIT").
        extra_dependencies: Additional pip dependencies to include.
        custom_options: Additional custom options for templates.

    Example:
        >>> config = ProjectConfig(
        ...     name="my-project",
        ...     project_type="cli",
        ...     output_dir=Path.cwd(),
        ...     author="John Doe",
        ...     use_docker=True,
        ... )
        >>> config.name
        'my_project'
    """

    name: str
    project_type: str
    output_dir: Path
    author: str = ""
    description: str = ""
    python_version: str = "3.11"
    use_docker: bool = False
    use_github_actions: bool = True
    use_git: bool = True
    license: str = "MIT"
    extra_dependencies: List[str] = field(default_factory=list)
    custom_options: Dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        """Validate and normalize all configuration values.

        This method is called automatically after dataclass initialization.
        It validates all fields and normalizes values where appropriate.

        Raises:
            ValidationError: If any field fails validation.
        """
        # Validate and normalize project name
        self.name = validate_project_name(self.name)

        # Validate project type
        self.project_type = validate_project_type(self.project_type)

        # Validate and resolve output directory
        if isinstance(self.output_dir, str):
            self.output_dir = Path(self.output_dir)
        self.output_dir = validate_path(self.output_dir)

        # Validate optional fields
        self.author = validate_author(self.author)
        self.description = validate_description(self.description)
        self.python_version = validate_python_version(self.python_version)
        self.license = validate_license(self.license)

    @property
    def project_dir(self) -> Path:
        """Get the full path to the project directory.

        Returns:
            Path to the project directory (output_dir / name).
        """
        return self.output_dir / self.name

    @property
    def name_title(self) -> str:
        """Get the project name in title case.

        Returns:
            Project name with underscores replaced by spaces and title-cased.
        """
        return self.name.replace("_", " ").title()

    @property
    def name_kebab(self) -> str:
        """Get the project name in kebab-case.

        Returns:
            Project name with underscores replaced by hyphens.
        """
        return self.name.replace("_", "-")

    @property
    def name_class(self) -> str:
        """Get the project name suitable for class names (PascalCase).

        Returns:
            Project name in PascalCase format.
        """
        return "".join(word.capitalize() for word in self.name.split("_"))

    def to_dict(self) -> Dict[str, Any]:
        """Convert configuration to a dictionary.

        Returns:
            Dictionary representation of the configuration.

        Example:
            >>> config = ProjectConfig(name="test", project_type="cli", output_dir=Path.cwd())
            >>> d = config.to_dict()
            >>> d["name"]
            'test'
        """
        result = asdict(self)
        # Convert Path to string for serialization
        result["output_dir"] = str(self.output_dir)
        result["project_dir"] = str(self.project_dir)
        # Add computed properties
        result["name_title"] = self.name_title
        result["name_kebab"] = self.name_kebab
        result["name_class"] = self.name_class
        return result

    def merge(self, **kwargs: Any) -> ProjectConfig:
        """Create a new config with merged values.

        Values provided in kwargs override the current config values.
        This allows merging CLI arguments with config file values.

        Args:
            **kwargs: Values to override in the new config.

        Returns:
            A new ProjectConfig with merged values.

        Example:
            >>> config = ProjectConfig(name="test", project_type="cli", output_dir=Path.cwd())
            >>> new_config = config.merge(use_docker=True)
            >>> new_config.use_docker
            True
        """
        current = self.to_dict()
        # Remove computed properties
        current.pop("project_dir", None)
        current.pop("name_title", None)
        current.pop("name_kebab", None)
        current.pop("name_class", None)
        # Convert output_dir back to Path
        current["output_dir"] = Path(current["output_dir"])

        # Filter out None values from kwargs (don't override with None)
        updates = {k: v for k, v in kwargs.items() if v is not None}

        # Handle output_dir specially
        if "output_dir" in updates and isinstance(updates["output_dir"], str):
            updates["output_dir"] = Path(updates["output_dir"])

        current.update(updates)
        return ProjectConfig(**current)

    @classmethod
    def from_yaml(cls, path: Path | str) -> ProjectConfig:
        """Load configuration from a YAML file.

        Args:
            path: Path to the YAML configuration file.

        Returns:
            A ProjectConfig instance with values from the file.

        Raises:
            ConfigError: If the file cannot be read or parsed.
            ValidationError: If the configuration values are invalid.

        Example:
            >>> config = ProjectConfig.from_yaml("compass.yaml")
        """
        if isinstance(path, str):
            path = Path(path)

        if not path.exists():
            raise ConfigError(
                f"Configuration file '{path}' not found",
                suggestion="Create the file or use CLI arguments instead",
            )

        try:
            with open(path, "r", encoding="utf-8") as f:
                data = yaml.safe_load(f)
        except yaml.YAMLError as e:
            raise ConfigError(
                f"Invalid YAML in '{path}': {e}",
                suggestion="Check YAML syntax with a validator",
            )
        except IOError as e:
            raise ConfigError(
                f"Cannot read configuration file '{path}': {e}",
                suggestion="Check file permissions",
            )

        if not data:
            raise ConfigError(
                f"Configuration file '{path}' is empty",
                suggestion="Add at least 'name' and 'project_type' fields",
            )

        if not isinstance(data, dict):
            raise ConfigError(
                f"Configuration file '{path}' must contain a YAML mapping",
                suggestion="Start with 'name: your-project-name'",
            )

        return cls.from_dict(data)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> ProjectConfig:
        """Create a ProjectConfig from a dictionary.

        Args:
            data: Dictionary with configuration values.

        Returns:
            A ProjectConfig instance.

        Raises:
            ConfigError: If required fields are missing.
            ValidationError: If values are invalid.

        Example:
            >>> config = ProjectConfig.from_dict({
            ...     "name": "my-project",
            ...     "project_type": "cli",
            ... })
        """
        # Check required fields
        if "name" not in data:
            raise ConfigError(
                "Missing required field 'name' in configuration",
                suggestion="Add 'name: your-project-name' to the config",
            )

        # Set defaults
        config_data = {
            "name": data.get("name"),
            "project_type": data.get("project_type", "cli"),
            "output_dir": Path(data.get("output_dir", Path.cwd())),
            "author": data.get("author", ""),
            "description": data.get("description", ""),
            "python_version": data.get("python_version", "3.11"),
            "use_docker": data.get("use_docker", False),
            "use_github_actions": data.get("use_github_actions", True),
            "use_git": data.get("use_git", True),
            "license": data.get("license", "MIT"),
            "extra_dependencies": data.get("extra_dependencies", []),
            "custom_options": data.get("custom_options", {}),
        }

        # Handle nested 'options' key (alternative YAML format)
        if "options" in data and isinstance(data["options"], dict):
            options = data["options"]
            config_data["python_version"] = options.get("python_version", config_data["python_version"])
            config_data["use_docker"] = options.get("use_docker", config_data["use_docker"])
            config_data["use_github_actions"] = options.get("use_github_actions", config_data["use_github_actions"])
            config_data["use_git"] = options.get("use_git", config_data["use_git"])
            config_data["license"] = options.get("license", config_data["license"])

        # Handle 'dependencies' as alias for 'extra_dependencies'
        if "dependencies" in data:
            config_data["extra_dependencies"] = data["dependencies"]

        return cls(**config_data)

    @classmethod
    def get_defaults(cls) -> Dict[str, Any]:
        """Get default configuration values.

        Returns:
            Dictionary of default values.

        Example:
            >>> defaults = ProjectConfig.get_defaults()
            >>> defaults["python_version"]
            '3.11'
        """
        return {
            "project_type": "cli",
            "author": "",
            "description": "",
            "python_version": "3.11",
            "use_docker": False,
            "use_github_actions": True,
            "use_git": True,
            "license": "MIT",
            "extra_dependencies": [],
            "custom_options": {},
        }

    @staticmethod
    def get_supported_types() -> List[str]:
        """Get list of supported project types.

        Returns:
            List of supported project type strings.
        """
        return SUPPORTED_PROJECT_TYPES.copy()

    @staticmethod
    def get_supported_licenses() -> List[str]:
        """Get list of supported licenses.

        Returns:
            List of supported license identifiers.
        """
        return SUPPORTED_LICENSES.copy()


def get_author_from_git() -> str:
    """Try to get the author name from git configuration.

    Returns:
        The git user.name if available, empty string otherwise.

    Example:
        >>> author = get_author_from_git()
        >>> author  # "John Doe" or ""
    """
    import subprocess

    try:
        result = subprocess.run(
            ["git", "config", "user.name"],
            capture_output=True,
            text=True,
            timeout=5,
        )
        if result.returncode == 0:
            return result.stdout.strip()
    except (subprocess.TimeoutExpired, FileNotFoundError, OSError):
        pass

    return ""


def get_email_from_git() -> str:
    """Try to get the author email from git configuration.

    Returns:
        The git user.email if available, empty string otherwise.

    Example:
        >>> email = get_email_from_git()
        >>> email  # "john@example.com" or ""
    """
    import subprocess

    try:
        result = subprocess.run(
            ["git", "config", "user.email"],
            capture_output=True,
            text=True,
            timeout=5,
        )
        if result.returncode == 0:
            return result.stdout.strip()
    except (subprocess.TimeoutExpired, FileNotFoundError, OSError):
        pass

    return ""
