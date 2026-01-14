"""Generator package for Compass-Init.

This package contains project generation logic including:
- Base generator abstract class
- Template-based generator (Jinja2)
- AI-enhanced generator (Phase 5)
- Post-processing hooks

Example:
    Basic usage::

        from compass_init.generator import GeneratorFactory

        generator = GeneratorFactory.create("template")
        result = generator.run(config)
"""

from pathlib import Path
from typing import Optional

from compass_init.generator.base import BaseGenerator, GenerationResult
from compass_init.generator.template_gen import TemplateGenerator

__all__ = [
    "BaseGenerator",
    "GenerationResult",
    "TemplateGenerator",
    "GeneratorFactory",
]


class GeneratorFactory:
    """Factory for creating project generators.

    Example:
        >>> generator = GeneratorFactory.create("template")
        >>> result = generator.run(config)
    """

    @classmethod
    def create(
        cls,
        generator_type: str = "template",
        *,
        template_dir: Optional[Path] = None,
        force: bool = False,
        dry_run: bool = False,
        verbose: bool = False,
    ) -> BaseGenerator:
        """Create a generator instance.

        Args:
            generator_type: Type of generator ("template").
            template_dir: Custom template directory (optional).
            force: Overwrite existing files without prompting.
            dry_run: If True, don't write files (preview only).
            verbose: Enable verbose output.

        Returns:
            A generator instance.

        Raises:
            ValueError: If the generator type is not supported.
        """
        if generator_type == "template":
            return TemplateGenerator(
                template_dir=template_dir,
                force=force,
                dry_run=dry_run,
                verbose=verbose,
            )

        raise ValueError(f"Unknown generator: {generator_type}")
