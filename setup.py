"""Setup script for Compass-Init.

This is a production-ready setup.py for PyPI distribution.
"""

from pathlib import Path

from setuptools import find_packages, setup

# Read version from package
version_dict = {}
version_file = Path(__file__).parent / "velox_ai" / "__version__.py"
exec(version_file.read_text(), version_dict)

# Read long description from README
readme_file = Path(__file__).parent / "README.md"
long_description = readme_file.read_text(encoding="utf-8") if readme_file.exists() else ""

# Core dependencies
INSTALL_REQUIRES = [
    "click>=8.1.0",
    "rich>=13.0.0",
    "pyyaml>=6.0.0",
    "jinja2>=3.1.0",
]

# Development dependencies
DEV_REQUIRES = [
    "pytest>=7.0.0",
    "pytest-cov>=4.0.0",
    "black>=23.0.0",
    "mypy>=1.0.0",
    "ruff>=0.1.0",
    "types-PyYAML>=6.0.0",
    "pre-commit>=3.0.0",
]

# Documentation dependencies
DOCS_REQUIRES = [
    "mkdocs>=1.5.0",
    "mkdocs-material>=9.0.0",
    "mkdocstrings[python]>=0.24.0",
]

setup(
    # Package identification
    name="velox-ai",
    version=version_dict["__version__"],
    description=version_dict["__description__"],
    long_description=long_description,
    long_description_content_type="text/markdown",
    url=version_dict["__url__"],
    author=version_dict["__author__"],
    author_email="contact@velox-ai.dev",
    license=version_dict["__license__"],

    # Package discovery
    packages=find_packages(exclude=["tests", "tests.*", "docs", "examples"]),
    include_package_data=True,
    package_data={
        "velox_ai": [
            "templates/**/*",
            "templates/**/.gitkeep",
            "py.typed",
        ],
    },

    # Entry points
    entry_points={
        "console_scripts": [
            "velox-ai=velox_ai.cli:main",
        ],
    },

    # Dependencies
    python_requires=">=3.9",
    install_requires=INSTALL_REQUIRES,
    extras_require={
        "dev": DEV_REQUIRES,
        "docs": DOCS_REQUIRES,
        "all": DEV_REQUIRES + DOCS_REQUIRES,
    },

    # PyPI classifiers
    classifiers=[
        "Development Status :: 3 - Alpha",
        "Environment :: Console",
        "Intended Audience :: Developers",
        "License :: OSI Approved :: MIT License",
        "Operating System :: OS Independent",
        "Programming Language :: Python",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Programming Language :: Python :: 3.12",
        "Programming Language :: Python :: 3 :: Only",
        "Topic :: Software Development",
        "Topic :: Software Development :: Code Generators",
        "Topic :: Utilities",
        "Typing :: Typed",
    ],

    # Additional metadata
    keywords=[
        "cli",
        "project-template",
        "scaffolding",
        "code-generator",
        "ai-assisted",
        "development-tools",
        "project-initialization",
    ],
    project_urls={
        "Documentation": "https://compass-init.dev/docs",
        "Source": version_dict["__url__"],
        "Bug Tracker": f"{version_dict['__url__']}/issues",
        "Changelog": f"{version_dict['__url__']}/blob/main/CHANGELOG.md",
    },

    # Typing support
    zip_safe=False,
)
