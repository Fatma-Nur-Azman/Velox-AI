"""Abstract base generator for Compass-Init.

This module provides the base class for all project generators using the
Template Method design pattern. Subclasses implement the actual generation
logic while inheriting common pre/post processing.

Example:
    Creating a custom generator::

        from compass_init.generator.base import BaseGenerator, GenerationResult

        class MyGenerator(BaseGenerator):
            def generate(self, config: ProjectConfig) -> GenerationResult:
                # Custom generation logic
                return GenerationResult(
                    output_dir=config.project_dir,
                    files_created=[...],
                )
"""

from __future__ import annotations

import shutil
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import TYPE_CHECKING, Any, Dict, List, Optional

from compass_init.exceptions import GenerationError, ValidationError

if TYPE_CHECKING:
    from compass_init.config import ProjectConfig


@dataclass
class GenerationResult:
    """Result of project generation.

    Contains information about what was generated, including created files,
    skipped files, and any warnings that occurred during generation.

    Attributes:
        output_dir: The root directory where the project was created.
        files_created: List of paths to files that were created.
        files_skipped: List of paths to files that were skipped (already existed).
        directories_created: List of paths to directories that were created.
        warnings: List of warning messages generated during the process.
        duration_seconds: Time taken to generate the project.
        template_name: Name of the template used (if applicable).
        metadata: Additional metadata about the generation.

    Example:
        >>> result = GenerationResult(
        ...     output_dir=Path("/path/to/project"),
        ...     files_created=[Path("setup.py"), Path("README.md")],
        ... )
        >>> print(f"Created {result.file_count} files")
    """

    output_dir: Path
    files_created: List[Path] = field(default_factory=list)
    files_skipped: List[Path] = field(default_factory=list)
    directories_created: List[Path] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)
    duration_seconds: float = 0.0
    template_name: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)

    @property
    def file_count(self) -> int:
        """Get the total number of files created.

        Returns:
            Number of files created.
        """
        return len(self.files_created)

    @property
    def directory_count(self) -> int:
        """Get the total number of directories created.

        Returns:
            Number of directories created.
        """
        return len(self.directories_created)

    @property
    def skipped_count(self) -> int:
        """Get the total number of files skipped.

        Returns:
            Number of files skipped.
        """
        return len(self.files_skipped)

    @property
    def has_warnings(self) -> bool:
        """Check if there are any warnings.

        Returns:
            True if there are warnings.
        """
        return len(self.warnings) > 0

    @property
    def success(self) -> bool:
        """Check if generation was successful (files were created).

        Returns:
            True if at least one file was created.
        """
        return self.file_count > 0

    def add_file(self, path: Path) -> None:
        """Add a file to the created files list.

        Args:
            path: Path to the created file.
        """
        self.files_created.append(path)

    def add_directory(self, path: Path) -> None:
        """Add a directory to the created directories list.

        Args:
            path: Path to the created directory.
        """
        self.directories_created.append(path)

    def add_warning(self, message: str) -> None:
        """Add a warning message.

        Args:
            message: Warning message to add.
        """
        self.warnings.append(message)

    def add_skipped(self, path: Path) -> None:
        """Add a file to the skipped files list.

        Args:
            path: Path to the skipped file.
        """
        self.files_skipped.append(path)

    def to_dict(self) -> Dict[str, Any]:
        """Convert result to a dictionary.

        Returns:
            Dictionary representation of the result.
        """
        return {
            "output_dir": str(self.output_dir),
            "files_created": [str(p) for p in self.files_created],
            "files_skipped": [str(p) for p in self.files_skipped],
            "directories_created": [str(p) for p in self.directories_created],
            "warnings": self.warnings,
            "duration_seconds": self.duration_seconds,
            "template_name": self.template_name,
            "file_count": self.file_count,
            "directory_count": self.directory_count,
            "success": self.success,
            "metadata": self.metadata,
        }


class BaseGenerator(ABC):
    """Abstract base class for project generators.

    This class implements the Template Method pattern for project generation.
    Subclasses must implement the `generate()` method, and can optionally
    override `pre_generate()` and `post_generate()` hooks.

    The generation workflow is:
        1. pre_generate() - Validation, setup, create output directory
        2. generate() - Actual file generation (abstract, must implement)
        3. post_generate() - Git init, formatting, cleanup

    Attributes:
        verbose: Whether to output verbose logging.
        dry_run: Whether to simulate generation without writing files.
        force: Whether to overwrite existing files.

    Example:
        >>> class MyGenerator(BaseGenerator):
        ...     def generate(self, config):
        ...         # Create files...
        ...         return GenerationResult(output_dir=config.project_dir)
        ...
        >>> gen = MyGenerator()
        >>> result = gen.run(config)
    """

    def __init__(
        self,
        *,
        verbose: bool = False,
        dry_run: bool = False,
        force: bool = False,
    ) -> None:
        """Initialize the generator.

        Args:
            verbose: Enable verbose output.
            dry_run: Simulate generation without writing files.
            force: Overwrite existing files without prompting.
        """
        self.verbose = verbose
        self.dry_run = dry_run
        self.force = force
        self._start_time: Optional[datetime] = None

    def run(self, config: "ProjectConfig") -> GenerationResult:
        """Execute the full generation workflow.

        This is the main entry point for generation. It follows the
        Template Method pattern: pre_generate → generate → post_generate.

        Args:
            config: Project configuration.

        Returns:
            GenerationResult with details about what was created.

        Raises:
            ValidationError: If configuration is invalid.
            GenerationError: If generation fails.
        """
        self._start_time = datetime.now()

        try:
            # Pre-generation: validation, directory setup
            self.pre_generate(config)

            # Main generation (abstract method)
            result = self.generate(config)

            # Post-generation: git init, formatting
            self.post_generate(config, result)

            # Calculate duration
            if self._start_time:
                duration = datetime.now() - self._start_time
                result.duration_seconds = duration.total_seconds()

            return result

        except (ValidationError, GenerationError):
            # Re-raise our own exceptions
            raise
        except Exception as e:
            # Wrap unexpected exceptions
            raise GenerationError(
                f"Unexpected error during generation: {e}",
                suggestion="Check the error message and try again",
            ) from e

    def pre_generate(self, config: "ProjectConfig") -> None:
        """Pre-generation hook: validate and setup.

        Called before the main generate() method. Default implementation:
        - Validates the output directory doesn't exist (unless force=True)
        - Creates the output directory

        Override this method to add custom pre-generation logic.

        Args:
            config: Project configuration.

        Raises:
            ValidationError: If validation fails.
            GenerationError: If setup fails.
        """
        project_dir = config.project_dir

        # Check if directory already exists
        if project_dir.exists():
            if not self.force:
                raise ValidationError(
                    f"Directory '{project_dir}' already exists",
                    suggestion="Use --force to overwrite, or choose a different name",
                )
            # Force mode: remove existing directory
            if not self.dry_run:
                try:
                    shutil.rmtree(project_dir)
                except OSError as e:
                    raise GenerationError(
                        f"Cannot remove existing directory '{project_dir}': {e}",
                        suggestion="Check permissions or remove manually",
                    ) from e

        # Create project directory
        if not self.dry_run:
            try:
                project_dir.mkdir(parents=True, exist_ok=True)
            except OSError as e:
                raise GenerationError(
                    f"Cannot create directory '{project_dir}': {e}",
                    suggestion="Check permissions on parent directory",
                ) from e

    @abstractmethod
    def generate(self, config: "ProjectConfig") -> GenerationResult:
        """Generate the project files.

        This is the main generation method that subclasses must implement.
        It should create all project files and return a GenerationResult.

        Args:
            config: Project configuration.

        Returns:
            GenerationResult with details about created files.

        Raises:
            GenerationError: If generation fails.
        """
        pass

    def post_generate(
        self,
        config: "ProjectConfig",
        result: GenerationResult,
    ) -> None:
        """Post-generation hook: finalize the project.

        Called after the main generate() method. Default implementation:
        - Initializes git repository (if config.use_git is True)

        Override this method to add custom post-generation logic.

        Args:
            config: Project configuration.
            result: The generation result to potentially modify.
        """
        if config.use_git and not self.dry_run:
            self._init_git(config, result)

    def _init_git(
        self,
        config: "ProjectConfig",
        result: GenerationResult,
    ) -> None:
        """Initialize a git repository in the project directory.

        Args:
            config: Project configuration.
            result: Generation result to add warnings to.
        """
        import subprocess

        project_dir = config.project_dir

        try:
            # Initialize git repository
            subprocess.run(
                ["git", "init"],
                cwd=project_dir,
                capture_output=True,
                check=True,
                timeout=30,
            )

            # Create initial commit if files were created
            if result.file_count > 0:
                subprocess.run(
                    ["git", "add", "."],
                    cwd=project_dir,
                    capture_output=True,
                    check=True,
                    timeout=30,
                )
                subprocess.run(
                    ["git", "commit", "-m", "Initial commit (generated by compass-init)"],
                    cwd=project_dir,
                    capture_output=True,
                    check=True,
                    timeout=30,
                )

        except FileNotFoundError:
            result.add_warning("Git not found - skipping repository initialization")
        except subprocess.TimeoutExpired:
            result.add_warning("Git operation timed out - skipping")
        except subprocess.CalledProcessError as e:
            result.add_warning(f"Git initialization failed: {e}")

    def log(self, message: str) -> None:
        """Log a message if verbose mode is enabled.

        Args:
            message: Message to log.
        """
        if self.verbose:
            print(f"[generator] {message}")
