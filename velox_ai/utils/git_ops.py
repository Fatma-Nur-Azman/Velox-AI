"""Git operations for Compass-Init.

This module provides utility functions for git operations like
initializing repositories, staging files, and creating commits.

Example:
    Initializing a git repository::

        from compass_init.utils.git_ops import git_init, git_add_all, git_commit
        from pathlib import Path

        project_dir = Path("my_project")
        git_init(project_dir)
        git_add_all(project_dir)
        git_commit(project_dir, "Initial commit")
"""

from __future__ import annotations

import subprocess
from pathlib import Path
from typing import List, Optional, Tuple

from compass_init.exceptions import GitError

# Default timeout for git commands (seconds)
DEFAULT_TIMEOUT = 30


def is_git_installed() -> bool:
    """Check if git is installed and accessible.

    Returns:
        True if git is installed, False otherwise.

    Example:
        >>> if is_git_installed():
        ...     print("Git is available")
    """
    try:
        result = subprocess.run(
            ["git", "--version"],
            capture_output=True,
            timeout=DEFAULT_TIMEOUT,
        )
        return result.returncode == 0
    except (FileNotFoundError, subprocess.TimeoutExpired):
        return False


def get_git_version() -> Optional[str]:
    """Get the installed git version.

    Returns:
        Git version string, or None if git is not installed.

    Example:
        >>> version = get_git_version()
        >>> print(version)  # "2.40.1"
    """
    try:
        result = subprocess.run(
            ["git", "--version"],
            capture_output=True,
            text=True,
            timeout=DEFAULT_TIMEOUT,
        )
        if result.returncode == 0:
            # Output format: "git version 2.40.1"
            version = result.stdout.strip().replace("git version ", "")
            return version
    except (FileNotFoundError, subprocess.TimeoutExpired):
        pass
    return None


def get_git_user() -> Tuple[Optional[str], Optional[str]]:
    """Get git user.name and user.email from global config.

    Returns:
        Tuple of (name, email). Either or both may be None if not configured.

    Example:
        >>> name, email = get_git_user()
        >>> print(f"Author: {name} <{email}>")
    """
    name = None
    email = None

    try:
        # Get user.name
        result = subprocess.run(
            ["git", "config", "--global", "user.name"],
            capture_output=True,
            text=True,
            timeout=DEFAULT_TIMEOUT,
        )
        if result.returncode == 0:
            name = result.stdout.strip() or None
    except (FileNotFoundError, subprocess.TimeoutExpired):
        pass

    try:
        # Get user.email
        result = subprocess.run(
            ["git", "config", "--global", "user.email"],
            capture_output=True,
            text=True,
            timeout=DEFAULT_TIMEOUT,
        )
        if result.returncode == 0:
            email = result.stdout.strip() or None
    except (FileNotFoundError, subprocess.TimeoutExpired):
        pass

    return name, email


def git_init(
    path: Path,
    *,
    initial_branch: str = "main",
    quiet: bool = True,
) -> bool:
    """Initialize a git repository.

    Args:
        path: Path to the directory to initialize.
        initial_branch: Name of the initial branch (default: "main").
        quiet: If True, suppress git output.

    Returns:
        True if successful, False otherwise.

    Raises:
        GitError: If git is not installed or initialization fails critically.

    Example:
        >>> git_init(Path("my_project"))
        True
    """
    path = Path(path)

    if not path.exists():
        raise GitError(
            f"Directory '{path}' does not exist",
            suggestion="Create the directory first",
        )

    # Check if already a git repo
    if (path / ".git").exists():
        return True  # Already initialized

    try:
        cmd = ["git", "init"]
        if quiet:
            cmd.append("--quiet")
        cmd.extend(["--initial-branch", initial_branch])

        result = subprocess.run(
            cmd,
            cwd=path,
            capture_output=True,
            text=True,
            timeout=DEFAULT_TIMEOUT,
        )

        return result.returncode == 0

    except FileNotFoundError:
        raise GitError(
            "Git is not installed",
            suggestion="Install git: https://git-scm.com/downloads",
        )
    except subprocess.TimeoutExpired:
        raise GitError(
            "Git init timed out",
            suggestion="Try running 'git init' manually",
        )


def git_add_all(path: Path) -> bool:
    """Stage all files in the repository.

    Args:
        path: Path to the git repository.

    Returns:
        True if successful, False otherwise.

    Example:
        >>> git_add_all(Path("my_project"))
        True
    """
    path = Path(path)

    try:
        result = subprocess.run(
            ["git", "add", "."],
            cwd=path,
            capture_output=True,
            text=True,
            timeout=DEFAULT_TIMEOUT,
        )
        return result.returncode == 0

    except (FileNotFoundError, subprocess.TimeoutExpired):
        return False


def git_add_files(path: Path, files: List[str]) -> bool:
    """Stage specific files in the repository.

    Args:
        path: Path to the git repository.
        files: List of file paths to stage.

    Returns:
        True if successful, False otherwise.

    Example:
        >>> git_add_files(Path("my_project"), ["README.md", "setup.py"])
        True
    """
    path = Path(path)

    if not files:
        return True

    try:
        result = subprocess.run(
            ["git", "add"] + files,
            cwd=path,
            capture_output=True,
            text=True,
            timeout=DEFAULT_TIMEOUT,
        )
        return result.returncode == 0

    except (FileNotFoundError, subprocess.TimeoutExpired):
        return False


def git_commit(
    path: Path,
    message: str,
    *,
    allow_empty: bool = False,
) -> bool:
    """Create a git commit.

    Args:
        path: Path to the git repository.
        message: Commit message.
        allow_empty: If True, allow commits with no changes.

    Returns:
        True if successful, False otherwise.

    Example:
        >>> git_commit(Path("my_project"), "Initial commit")
        True
    """
    path = Path(path)

    if not message:
        return False

    try:
        cmd = ["git", "commit", "-m", message]
        if allow_empty:
            cmd.append("--allow-empty")

        result = subprocess.run(
            cmd,
            cwd=path,
            capture_output=True,
            text=True,
            timeout=DEFAULT_TIMEOUT,
        )
        return result.returncode == 0

    except (FileNotFoundError, subprocess.TimeoutExpired):
        return False


def git_status(path: Path) -> Optional[str]:
    """Get git status output.

    Args:
        path: Path to the git repository.

    Returns:
        Status output string, or None if failed.

    Example:
        >>> status = git_status(Path("my_project"))
        >>> print(status)
    """
    path = Path(path)

    try:
        result = subprocess.run(
            ["git", "status", "--short"],
            cwd=path,
            capture_output=True,
            text=True,
            timeout=DEFAULT_TIMEOUT,
        )
        if result.returncode == 0:
            return result.stdout
    except (FileNotFoundError, subprocess.TimeoutExpired):
        pass

    return None


def is_git_repo(path: Path) -> bool:
    """Check if a directory is a git repository.

    Args:
        path: Path to check.

    Returns:
        True if the path is a git repository, False otherwise.

    Example:
        >>> is_git_repo(Path("my_project"))
        True
    """
    path = Path(path)
    return (path / ".git").exists()


def git_config_local(
    path: Path,
    key: str,
    value: str,
) -> bool:
    """Set a local git config value.

    Args:
        path: Path to the git repository.
        key: Config key (e.g., "user.name").
        value: Config value.

    Returns:
        True if successful, False otherwise.

    Example:
        >>> git_config_local(Path("my_project"), "user.name", "John Doe")
        True
    """
    path = Path(path)

    try:
        result = subprocess.run(
            ["git", "config", "--local", key, value],
            cwd=path,
            capture_output=True,
            text=True,
            timeout=DEFAULT_TIMEOUT,
        )
        return result.returncode == 0

    except (FileNotFoundError, subprocess.TimeoutExpired):
        return False


def create_gitignore(path: Path, patterns: List[str]) -> bool:
    """Create or append to .gitignore file.

    Args:
        path: Path to the git repository.
        patterns: List of patterns to add to .gitignore.

    Returns:
        True if successful, False otherwise.

    Example:
        >>> create_gitignore(Path("my_project"), ["*.pyc", "__pycache__/"])
        True
    """
    path = Path(path)
    gitignore_path = path / ".gitignore"

    try:
        existing_patterns: set = set()

        # Read existing patterns
        if gitignore_path.exists():
            content = gitignore_path.read_text(encoding="utf-8")
            existing_patterns = set(
                line.strip()
                for line in content.splitlines()
                if line.strip() and not line.startswith("#")
            )

        # Add new patterns
        new_patterns = [p for p in patterns if p not in existing_patterns]

        if new_patterns:
            with open(gitignore_path, "a", encoding="utf-8") as f:
                if existing_patterns:
                    f.write("\n")
                f.write("\n".join(new_patterns))
                f.write("\n")

        return True

    except OSError:
        return False


def init_repository(
    path: Path,
    *,
    commit_message: str = "Initial commit (generated by compass-init)",
    initial_branch: str = "main",
) -> bool:
    """Initialize a complete git repository with initial commit.

    This is a convenience function that:
    1. Initializes the repository
    2. Stages all files
    3. Creates an initial commit

    Args:
        path: Path to the directory to initialize.
        commit_message: Message for the initial commit.
        initial_branch: Name of the initial branch.

    Returns:
        True if all operations succeeded, False otherwise.

    Example:
        >>> init_repository(Path("my_project"))
        True
    """
    path = Path(path)

    # Initialize
    if not git_init(path, initial_branch=initial_branch):
        return False

    # Stage all files
    if not git_add_all(path):
        return False

    # Commit
    if not git_commit(path, commit_message):
        # If commit fails, it might be because there's nothing to commit
        # Check if there are any files
        status = git_status(path)
        if status is not None and not status.strip():
            # No files to commit, that's okay
            return True
        return False

    return True


def get_remote_url(path: Path, remote: str = "origin") -> Optional[str]:
    """Get the URL of a remote.

    Args:
        path: Path to the git repository.
        remote: Remote name (default: "origin").

    Returns:
        Remote URL, or None if not found.

    Example:
        >>> url = get_remote_url(Path("my_project"))
        >>> print(url)  # "https://github.com/user/repo.git"
    """
    path = Path(path)

    try:
        result = subprocess.run(
            ["git", "remote", "get-url", remote],
            cwd=path,
            capture_output=True,
            text=True,
            timeout=DEFAULT_TIMEOUT,
        )
        if result.returncode == 0:
            return result.stdout.strip() or None
    except (FileNotFoundError, subprocess.TimeoutExpired):
        pass

    return None


def add_remote(
    path: Path,
    name: str,
    url: str,
) -> bool:
    """Add a remote to the repository.

    Args:
        path: Path to the git repository.
        name: Remote name (e.g., "origin").
        url: Remote URL.

    Returns:
        True if successful, False otherwise.

    Example:
        >>> add_remote(Path("my_project"), "origin", "https://github.com/user/repo.git")
        True
    """
    path = Path(path)

    try:
        result = subprocess.run(
            ["git", "remote", "add", name, url],
            cwd=path,
            capture_output=True,
            text=True,
            timeout=DEFAULT_TIMEOUT,
        )
        return result.returncode == 0

    except (FileNotFoundError, subprocess.TimeoutExpired):
        return False
