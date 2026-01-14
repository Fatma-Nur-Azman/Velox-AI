"""Compass-Init: Smart project initialization for AI-assisted development.

Compass-Init is a CLI tool that helps developers initialize AI-assisted projects
in under 5 minutes. It provides smart defaults, sensible project structures,
and AI-optimized configurations out of the box.

Example:
    Basic usage from command line::

        $ compass-init my-project
        $ compass-init --type api my-api-project
        $ compass-init --interactive

    Programmatic usage::

        from compass_init import __version__
        print(f"Compass-Init v{__version__}")

Attributes:
    __version__: The current version string.
    __author__: Package author(s).
    __license__: License type.
    __url__: Project URL.
"""

from compass_init.__version__ import (
    __author__,
    __copyright__,
    __description__,
    __license__,
    __title__,
    __url__,
    __version__,
    MAJOR,
    MINOR,
    PATCH,
    VERSION_INFO,
)

__all__ = [
    # Version info
    "__version__",
    "__author__",
    "__license__",
    "__url__",
    "__description__",
    "__title__",
    "__copyright__",
    # Version components
    "VERSION_INFO",
    "MAJOR",
    "MINOR",
    "PATCH",
]
