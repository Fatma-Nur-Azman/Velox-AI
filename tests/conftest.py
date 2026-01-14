"""Pytest configuration and shared fixtures for Compass-Init tests.

This module provides shared fixtures used across unit and integration tests.
"""

from __future__ import annotations

from pathlib import Path
from typing import Iterator

import pytest


@pytest.fixture
def tmp_project_dir(tmp_path: Path) -> Path:
    """Create a temporary directory for project generation.

    Args:
        tmp_path: Pytest's temporary directory fixture.

    Returns:
        Path to a temporary project directory.
    """
    project_dir = tmp_path / "test_project"
    project_dir.mkdir()
    return project_dir


@pytest.fixture
def sample_config_data() -> dict:
    """Provide sample configuration data for testing.

    Returns:
        Dictionary with sample project configuration.
    """
    return {
        "name": "sample_project",
        "project_type": "cli",
        "author": "Test Author",
        "description": "A sample test project",
        "python_version": "3.11",
        "use_docker": False,
        "use_github_actions": True,
        "use_git": True,
        "license": "MIT",
    }


@pytest.fixture
def cleanup_test_dirs(tmp_path: Path) -> Iterator[None]:
    """Cleanup fixture that removes test directories after tests.

    Args:
        tmp_path: Pytest's temporary directory fixture.

    Yields:
        None - executes test, then cleans up.
    """
    yield
    # Cleanup happens automatically with tmp_path

