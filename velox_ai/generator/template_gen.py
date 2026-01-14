"""Jinja2-based template generator for Compass-Init.

This module provides the main template generator that creates projects
from Jinja2 templates. It handles template loading, context building,
rendering, and file writing.

Example:
    Generating a project::

        from compass_init.generator.template_gen import TemplateGenerator
        from compass_init.config import ProjectConfig

        config = ProjectConfig(name="my-project", project_type="cli", ...)
        generator = TemplateGenerator()
        result = generator.run(config)
"""

from __future__ import annotations

import os
import re
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Set

from jinja2 import (
    Environment,
    FileSystemLoader,
    TemplateNotFound,
    TemplateError as Jinja2TemplateError,
    select_autoescape,
)

from compass_init import __version__
from compass_init.config import ProjectConfig
from compass_init.exceptions import GenerationError, TemplateError
from compass_init.generator.base import BaseGenerator, GenerationResult

# Default template directory (relative to this file)
DEFAULT_TEMPLATE_DIR = Path(__file__).parent.parent / "templates" / "project_types"

# Files/directories to skip during generation
SKIP_PATTERNS: Set[str] = {
    "__pycache__",
    ".pyc",
    ".pyo",
    ".git",
    ".DS_Store",
    "Thumbs.db",
    "template.yaml",  # Template metadata, not output
}


class TemplateGenerator(BaseGenerator):
    """Generate projects from Jinja2 templates.

    This generator loads templates from a directory structure and renders
    them using Jinja2. Templates can use variables from ProjectConfig
    and custom filters.

    Template Structure:
        templates/project_types/
        ├── cli/
        │   ├── template.yaml           # Template metadata
        │   ├── {{ project_name }}/     # Dynamic directory name
        │   │   ├── __init__.py.j2
        │   │   └── cli.py.j2
        │   ├── setup.py.j2
        │   └── README.md.j2
        └── api/
            └── ...

    Attributes:
        template_dir: Path to the templates directory.
        env: Jinja2 environment for rendering.

    Example:
        >>> generator = TemplateGenerator()
        >>> result = generator.run(config)
        >>> print(f"Created {result.file_count} files")
    """

    def __init__(
        self,
        template_dir: Optional[Path] = None,
        *,
        verbose: bool = False,
        dry_run: bool = False,
        force: bool = False,
    ) -> None:
        """Initialize the template generator.

        Args:
            template_dir: Path to templates directory. Defaults to built-in templates.
            verbose: Enable verbose output.
            dry_run: Simulate generation without writing files.
            force: Overwrite existing files without prompting.
        """
        super().__init__(verbose=verbose, dry_run=dry_run, force=force)
        self.template_dir = template_dir or DEFAULT_TEMPLATE_DIR
        self.env = self._create_jinja_env()

    def _create_jinja_env(self) -> Environment:
        """Create and configure Jinja2 environment.

        Returns:
            Configured Jinja2 Environment with custom filters.
        """
        env = Environment(
            loader=FileSystemLoader(str(self.template_dir)),
            autoescape=select_autoescape(["html", "xml"]),
            trim_blocks=True,
            lstrip_blocks=True,
            keep_trailing_newline=True,
        )

        # Add custom filters
        env.filters["snake_case"] = self._filter_snake_case
        env.filters["kebab_case"] = self._filter_kebab_case
        env.filters["pascal_case"] = self._filter_pascal_case
        env.filters["camel_case"] = self._filter_camel_case
        env.filters["title_case"] = self._filter_title_case
        env.filters["upper_case"] = self._filter_upper_case
        env.filters["quote"] = self._filter_quote

        return env

    @staticmethod
    def _filter_snake_case(value: str) -> str:
        """Convert string to snake_case."""
        s = re.sub(r"[-\s]+", "_", value)
        s = re.sub(r"([A-Z]+)([A-Z][a-z])", r"\1_\2", s)
        s = re.sub(r"([a-z\d])([A-Z])", r"\1_\2", s)
        return s.lower()

    @staticmethod
    def _filter_kebab_case(value: str) -> str:
        """Convert string to kebab-case."""
        s = re.sub(r"[_\s]+", "-", value)
        s = re.sub(r"([A-Z]+)([A-Z][a-z])", r"\1-\2", s)
        s = re.sub(r"([a-z\d])([A-Z])", r"\1-\2", s)
        return s.lower()

    @staticmethod
    def _filter_pascal_case(value: str) -> str:
        """Convert string to PascalCase."""
        words = re.split(r"[-_\s]+", value)
        return "".join(word.capitalize() for word in words)

    @staticmethod
    def _filter_camel_case(value: str) -> str:
        """Convert string to camelCase."""
        words = re.split(r"[-_\s]+", value)
        return words[0].lower() + "".join(word.capitalize() for word in words[1:])

    @staticmethod
    def _filter_title_case(value: str) -> str:
        """Convert string to Title Case."""
        words = re.split(r"[-_\s]+", value)
        return " ".join(word.capitalize() for word in words)

    @staticmethod
    def _filter_upper_case(value: str) -> str:
        """Convert string to UPPER_CASE."""
        s = re.sub(r"[-\s]+", "_", value)
        return s.upper()

    @staticmethod
    def _filter_quote(value: str) -> str:
        """Wrap string in quotes, escaping internal quotes."""
        escaped = value.replace("\\", "\\\\").replace('"', '\\"')
        return f'"{escaped}"'

    def _build_context(self, config: ProjectConfig) -> Dict[str, Any]:
        """Build template context from configuration.

        Creates a dictionary of variables available in templates.

        Args:
            config: Project configuration.

        Returns:
            Dictionary of template variables.
        """
        now = datetime.now()

        context = {
            # Basic info
            "project_name": config.name,
            "project_name_snake": config.name,  # Already normalized
            "project_name_kebab": config.name.replace("_", "-"),
            "project_name_pascal": config.name_class,
            "project_name_title": config.name_title,
            "project_type": config.project_type,
            "description": config.description or f"A {config.project_type} project",

            # Author info
            "author": config.author,
            "license": config.license,

            # Technical
            "python_version": config.python_version,
            "python_version_minor": config.python_version,
            "python_version_tuple": f"({config.python_version.replace('.', ', ')})",

            # Features
            "use_docker": config.use_docker,
            "use_github_actions": config.use_github_actions,
            "use_git": config.use_git,

            # Extra
            "extra_dependencies": config.extra_dependencies,
            "custom_options": config.custom_options,

            # Generation metadata
            "generated_date": now.strftime("%Y-%m-%d"),
            "generated_year": now.year,
            "generated_timestamp": now.isoformat(),
            "compass_version": __version__,

            # Full config for advanced templates
            "config": config.to_dict(),
        }

        return context

    def _get_template_path(self, project_type: str) -> Path:
        """Get the path to template directory for a project type.

        Args:
            project_type: Type of project (cli, api, lib, etc.)

        Returns:
            Path to the template directory.

        Raises:
            TemplateError: If template directory doesn't exist.
        """
        template_path = self.template_dir / project_type

        if not template_path.exists():
            available = [
                d.name for d in self.template_dir.iterdir()
                if d.is_dir() and not d.name.startswith("_")
            ]
            raise TemplateError(
                f"Template '{project_type}' not found",
                suggestion=f"Available templates: {', '.join(available) or 'none'}",
            )

        return template_path

    def _should_skip(self, path: Path) -> bool:
        """Check if a path should be skipped during generation.

        Args:
            path: Path to check.

        Returns:
            True if the path should be skipped.
        """
        name = path.name
        return any(
            name == pattern or name.endswith(pattern)
            for pattern in SKIP_PATTERNS
        )

    def _process_path_name(self, name: str, context: Dict[str, Any]) -> str:
        """Process a path name, replacing template variables.

        Handles directory/file names like "{{ project_name }}" by
        rendering them with the context.

        Args:
            name: Original file/directory name.
            context: Template context for rendering.

        Returns:
            Processed name with variables replaced.
        """
        if "{{" in name and "}}" in name:
            # Render the name as a template
            try:
                template = self.env.from_string(name)
                return template.render(context)
            except Jinja2TemplateError:
                # If rendering fails, return original
                return name

        # Remove .j2 extension
        if name.endswith(".j2"):
            return name[:-3]

        return name

    def _render_template(
        self,
        template_path: Path,
        context: Dict[str, Any],
    ) -> str:
        """Render a single template file.

        Args:
            template_path: Path to the template file (relative to template_dir).
            context: Template context for rendering.

        Returns:
            Rendered template content.

        Raises:
            TemplateError: If rendering fails.
        """
        try:
            # Use forward slashes for Jinja2 template paths (cross-platform)
            template_name = template_path.as_posix()
            template = self.env.get_template(template_name)
            return template.render(context)
        except TemplateNotFound as e:
            raise TemplateError(
                f"Template not found: {template_path}",
                suggestion="Check that the template file exists",
            ) from e
        except Jinja2TemplateError as e:
            raise TemplateError(
                f"Error rendering template '{template_path}': {e}",
                suggestion="Check template syntax for errors",
            ) from e

    def _copy_file(
        self,
        src: Path,
        dst: Path,
        context: Dict[str, Any],
        result: GenerationResult,
    ) -> None:
        """Copy or render a file to the output directory.

        Args:
            src: Source file path.
            dst: Destination file path.
            context: Template context for rendering.
            result: GenerationResult to update.
        """
        # Determine if this is a template file
        is_template = src.suffix == ".j2"

        if is_template:
            # Render template
            relative_path = src.relative_to(self.template_dir)
            content = self._render_template(relative_path, context)
        else:
            # Copy as-is
            content = src.read_text(encoding="utf-8")

        # Write file
        if not self.dry_run:
            dst.parent.mkdir(parents=True, exist_ok=True)
            dst.write_text(content, encoding="utf-8")

        result.add_file(dst)
        self.log(f"Created: {dst}")

    def _process_directory(
        self,
        src_dir: Path,
        dst_dir: Path,
        context: Dict[str, Any],
        result: GenerationResult,
    ) -> None:
        """Recursively process a directory, rendering templates.

        Args:
            src_dir: Source directory (template).
            dst_dir: Destination directory (output).
            context: Template context for rendering.
            result: GenerationResult to update.
        """
        for item in src_dir.iterdir():
            # Skip ignored files/directories
            if self._should_skip(item):
                continue

            # Process the name (handle {{ variables }})
            processed_name = self._process_path_name(item.name, context)

            if item.is_dir():
                # Recurse into directory
                new_dst = dst_dir / processed_name
                if not self.dry_run:
                    new_dst.mkdir(parents=True, exist_ok=True)
                result.add_directory(new_dst)
                self._process_directory(item, new_dst, context, result)

            elif item.is_file():
                # Process file
                dst_file = dst_dir / processed_name
                self._copy_file(item, dst_file, context, result)

    def generate(self, config: ProjectConfig) -> GenerationResult:
        """Generate project files from templates.

        Main generation method that:
        1. Loads the template for config.project_type
        2. Builds the template context from config
        3. Renders all .j2 files
        4. Writes files to output_dir

        Args:
            config: Project configuration.

        Returns:
            GenerationResult with details about created files.

        Raises:
            TemplateError: If template loading or rendering fails.
            GenerationError: If file operations fail.
        """
        result = GenerationResult(
            output_dir=config.project_dir,
            template_name=config.project_type,
        )

        # Get template path
        template_path = self._get_template_path(config.project_type)
        self.log(f"Using template: {template_path}")

        # Build context
        context = self._build_context(config)
        self.log(f"Context: {list(context.keys())}")

        # Process template directory
        try:
            self._process_directory(
                template_path,
                config.project_dir,
                context,
                result,
            )
        except OSError as e:
            raise GenerationError(
                f"Failed to write files: {e}",
                suggestion="Check disk space and permissions",
            ) from e

        self.log(f"Generated {result.file_count} files")
        return result

    def list_templates(self) -> List[str]:
        """List available template names.

        Returns:
            List of available template directory names.
        """
        if not self.template_dir.exists():
            return []

        return [
            d.name for d in self.template_dir.iterdir()
            if d.is_dir() and not d.name.startswith("_")
        ]

    def get_template_info(self, template_name: str) -> Dict[str, Any]:
        """Get information about a template.

        Args:
            template_name: Name of the template.

        Returns:
            Dictionary with template information.

        Raises:
            TemplateError: If template doesn't exist.
        """
        import yaml

        template_path = self._get_template_path(template_name)
        metadata_file = template_path / "template.yaml"

        info: Dict[str, Any] = {
            "name": template_name,
            "path": str(template_path),
            "files": [],
        }

        # Count files
        for item in template_path.rglob("*"):
            if item.is_file() and not self._should_skip(item):
                info["files"].append(str(item.relative_to(template_path)))

        # Load metadata if exists
        if metadata_file.exists():
            try:
                with open(metadata_file, "r", encoding="utf-8") as f:
                    metadata = yaml.safe_load(f)
                    if metadata:
                        info.update(metadata)
            except (yaml.YAMLError, OSError):
                pass

        return info
