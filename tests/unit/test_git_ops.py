"""Unit tests for compass_init.utils.git_ops module.

Tests for:
- is_git_installed()
- git_init() creates .git directory
- Graceful failure if git not installed
- Git operations (add, commit, status, etc.)
"""

from __future__ import annotations

import subprocess
from pathlib import Path
from unittest.mock import Mock, patch

import pytest

from compass_init.exceptions import GitError
from compass_init.utils.git_ops import (
    add_remote,
    create_gitignore,
    get_git_user,
    get_git_version,
    get_remote_url,
    git_add_all,
    git_add_files,
    git_commit,
    git_config_local,
    git_init,
    git_status,
    init_repository,
    is_git_installed,
    is_git_repo,
)


# =============================================================================
# Git Detection Tests
# =============================================================================


class TestGitDetection:
    """Tests for git installation detection."""

    def test_is_git_installed_returns_true_when_git_exists(self):
        """Test is_git_installed returns True when git is available."""
        with patch("subprocess.run") as mock_run:
            mock_run.return_value = Mock(returncode=0)

            result = is_git_installed()

            assert result is True
            mock_run.assert_called_once()
            assert "git" in mock_run.call_args[0][0]
            assert "--version" in mock_run.call_args[0][0]

    def test_is_git_installed_returns_false_when_git_missing(self):
        """Test is_git_installed returns False when git is not found."""
        with patch("subprocess.run", side_effect=FileNotFoundError):
            result = is_git_installed()

            assert result is False

    def test_is_git_installed_returns_false_on_timeout(self):
        """Test is_git_installed returns False on timeout."""
        with patch("subprocess.run", side_effect=subprocess.TimeoutExpired("git", 30)):
            result = is_git_installed()

            assert result is False

    def test_get_git_version_returns_version_string(self):
        """Test get_git_version returns version string."""
        with patch("subprocess.run") as mock_run:
            mock_run.return_value = Mock(
                returncode=0,
                stdout="git version 2.40.1\n"
            )

            result = get_git_version()

            assert result == "2.40.1"

    def test_get_git_version_returns_none_when_git_missing(self):
        """Test get_git_version returns None when git is not found."""
        with patch("subprocess.run", side_effect=FileNotFoundError):
            result = get_git_version()

            assert result is None

    def test_get_git_user_returns_name_and_email(self):
        """Test get_git_user returns user name and email."""
        with patch("subprocess.run") as mock_run:
            # First call returns name, second returns email
            mock_run.side_effect = [
                Mock(returncode=0, stdout="John Doe\n"),
                Mock(returncode=0, stdout="john@example.com\n"),
            ]

            name, email = get_git_user()

            assert name == "John Doe"
            assert email == "john@example.com"

    def test_get_git_user_returns_none_when_not_configured(self):
        """Test get_git_user returns None values when not configured."""
        with patch("subprocess.run") as mock_run:
            mock_run.side_effect = [
                Mock(returncode=1, stdout=""),
                Mock(returncode=1, stdout=""),
            ]

            name, email = get_git_user()

            assert name is None
            assert email is None

    def test_get_git_user_handles_git_not_installed(self):
        """Test get_git_user handles git not being installed."""
        with patch("subprocess.run", side_effect=FileNotFoundError):
            name, email = get_git_user()

            assert name is None
            assert email is None


# =============================================================================
# git_init() Tests
# =============================================================================


class TestGitInit:
    """Tests for git_init function."""

    def test_git_init_creates_git_directory(self, tmp_path: Path):
        """Test git_init creates .git directory."""
        project_dir = tmp_path / "test_project"
        project_dir.mkdir()

        # Check git is installed first
        if not is_git_installed():
            pytest.skip("Git not installed on this system")

        result = git_init(project_dir)

        assert result is True
        assert (project_dir / ".git").exists()
        assert (project_dir / ".git").is_dir()

    def test_git_init_with_custom_branch(self, tmp_path: Path):
        """Test git_init with custom initial branch name."""
        project_dir = tmp_path / "test_project"
        project_dir.mkdir()

        if not is_git_installed():
            pytest.skip("Git not installed on this system")

        result = git_init(project_dir, initial_branch="develop")

        assert result is True
        assert (project_dir / ".git").exists()

    def test_git_init_already_initialized_returns_true(self, tmp_path: Path):
        """Test git_init on already initialized repo returns True."""
        project_dir = tmp_path / "test_project"
        project_dir.mkdir()
        (project_dir / ".git").mkdir()  # Simulate existing .git

        result = git_init(project_dir)

        assert result is True

    def test_git_init_nonexistent_directory_raises_error(self, tmp_path: Path):
        """Test git_init on non-existent directory raises GitError."""
        project_dir = tmp_path / "nonexistent"

        with pytest.raises(GitError) as exc_info:
            git_init(project_dir)

        assert "does not exist" in str(exc_info.value)

    def test_git_init_raises_error_when_git_not_installed(self, tmp_path: Path):
        """Test git_init raises GitError when git is not installed."""
        project_dir = tmp_path / "test_project"
        project_dir.mkdir()

        with patch("subprocess.run", side_effect=FileNotFoundError):
            with pytest.raises(GitError) as exc_info:
                git_init(project_dir)

            assert "not installed" in str(exc_info.value)
            # Check suggestion attribute directly
            assert exc_info.value.suggestion is not None
            assert "https://git-scm.com" in exc_info.value.suggestion

    def test_git_init_raises_error_on_timeout(self, tmp_path: Path):
        """Test git_init raises GitError on timeout."""
        project_dir = tmp_path / "test_project"
        project_dir.mkdir()

        with patch("subprocess.run", side_effect=subprocess.TimeoutExpired("git", 30)):
            with pytest.raises(GitError) as exc_info:
                git_init(project_dir)

            assert "timed out" in str(exc_info.value)


# =============================================================================
# git_add Tests
# =============================================================================


class TestGitAdd:
    """Tests for git add functions."""

    def test_git_add_all(self, tmp_path: Path):
        """Test git_add_all stages all files."""
        if not is_git_installed():
            pytest.skip("Git not installed on this system")

        project_dir = tmp_path / "test_project"
        project_dir.mkdir()
        git_init(project_dir)

        # Create test files
        (project_dir / "test1.txt").write_text("content1")
        (project_dir / "test2.txt").write_text("content2")

        result = git_add_all(project_dir)

        assert result is True

    def test_git_add_all_returns_false_when_git_missing(self, tmp_path: Path):
        """Test git_add_all returns False when git is not available."""
        project_dir = tmp_path / "test_project"
        project_dir.mkdir()

        with patch("subprocess.run", side_effect=FileNotFoundError):
            result = git_add_all(project_dir)

            assert result is False

    def test_git_add_files_with_specific_files(self, tmp_path: Path):
        """Test git_add_files stages specific files."""
        if not is_git_installed():
            pytest.skip("Git not installed on this system")

        project_dir = tmp_path / "test_project"
        project_dir.mkdir()
        git_init(project_dir)

        (project_dir / "test1.txt").write_text("content1")
        (project_dir / "test2.txt").write_text("content2")

        result = git_add_files(project_dir, ["test1.txt"])

        assert result is True

    def test_git_add_files_with_empty_list_returns_true(self, tmp_path: Path):
        """Test git_add_files with empty file list returns True."""
        project_dir = tmp_path / "test_project"
        project_dir.mkdir()

        result = git_add_files(project_dir, [])

        assert result is True


# =============================================================================
# git_commit Tests
# =============================================================================


class TestGitCommit:
    """Tests for git_commit function."""

    def test_git_commit_creates_commit(self, tmp_path: Path):
        """Test git_commit creates a commit."""
        if not is_git_installed():
            pytest.skip("Git not installed on this system")

        project_dir = tmp_path / "test_project"
        project_dir.mkdir()
        git_init(project_dir)

        # Create and stage a file
        (project_dir / "test.txt").write_text("content")
        git_add_all(project_dir)

        result = git_commit(project_dir, "Initial commit")

        assert result is True

    def test_git_commit_with_empty_message_returns_false(self, tmp_path: Path):
        """Test git_commit with empty message returns False."""
        project_dir = tmp_path / "test_project"
        project_dir.mkdir()

        result = git_commit(project_dir, "")

        assert result is False

    def test_git_commit_with_allow_empty(self, tmp_path: Path):
        """Test git_commit with allow_empty flag."""
        if not is_git_installed():
            pytest.skip("Git not installed on this system")

        project_dir = tmp_path / "test_project"
        project_dir.mkdir()
        git_init(project_dir)

        # Commit with no changes
        result = git_commit(project_dir, "Empty commit", allow_empty=True)

        assert result is True

    def test_git_commit_returns_false_when_git_missing(self, tmp_path: Path):
        """Test git_commit returns False when git is not available."""
        project_dir = tmp_path / "test_project"
        project_dir.mkdir()

        with patch("subprocess.run", side_effect=FileNotFoundError):
            result = git_commit(project_dir, "Test commit")

            assert result is False


# =============================================================================
# git_status Tests
# =============================================================================


class TestGitStatus:
    """Tests for git_status function."""

    def test_git_status_returns_output(self, tmp_path: Path):
        """Test git_status returns status output."""
        if not is_git_installed():
            pytest.skip("Git not installed on this system")

        project_dir = tmp_path / "test_project"
        project_dir.mkdir()
        git_init(project_dir)

        result = git_status(project_dir)

        assert result is not None
        assert isinstance(result, str)

    def test_git_status_returns_none_when_git_missing(self, tmp_path: Path):
        """Test git_status returns None when git is not available."""
        project_dir = tmp_path / "test_project"
        project_dir.mkdir()

        with patch("subprocess.run", side_effect=FileNotFoundError):
            result = git_status(project_dir)

            assert result is None


# =============================================================================
# is_git_repo Tests
# =============================================================================


class TestIsGitRepo:
    """Tests for is_git_repo function."""

    def test_is_git_repo_returns_true_for_git_directory(self, tmp_path: Path):
        """Test is_git_repo returns True for git repository."""
        project_dir = tmp_path / "test_project"
        project_dir.mkdir()
        (project_dir / ".git").mkdir()

        result = is_git_repo(project_dir)

        assert result is True

    def test_is_git_repo_returns_false_for_non_git_directory(self, tmp_path: Path):
        """Test is_git_repo returns False for non-git directory."""
        project_dir = tmp_path / "test_project"
        project_dir.mkdir()

        result = is_git_repo(project_dir)

        assert result is False


# =============================================================================
# git_config_local Tests
# =============================================================================


class TestGitConfigLocal:
    """Tests for git_config_local function."""

    def test_git_config_local_sets_value(self, tmp_path: Path):
        """Test git_config_local sets a local config value."""
        if not is_git_installed():
            pytest.skip("Git not installed on this system")

        project_dir = tmp_path / "test_project"
        project_dir.mkdir()
        git_init(project_dir)

        result = git_config_local(project_dir, "user.name", "Test User")

        assert result is True

    def test_git_config_local_returns_false_when_git_missing(self, tmp_path: Path):
        """Test git_config_local returns False when git is not available."""
        project_dir = tmp_path / "test_project"
        project_dir.mkdir()

        with patch("subprocess.run", side_effect=FileNotFoundError):
            result = git_config_local(project_dir, "user.name", "Test User")

            assert result is False


# =============================================================================
# create_gitignore Tests
# =============================================================================


class TestCreateGitignore:
    """Tests for create_gitignore function."""

    def test_create_gitignore_creates_file(self, tmp_path: Path):
        """Test create_gitignore creates .gitignore file."""
        project_dir = tmp_path / "test_project"
        project_dir.mkdir()

        patterns = ["*.pyc", "__pycache__/", ".env"]
        result = create_gitignore(project_dir, patterns)

        assert result is True
        assert (project_dir / ".gitignore").exists()

        content = (project_dir / ".gitignore").read_text()
        assert "*.pyc" in content
        assert "__pycache__/" in content
        assert ".env" in content

    def test_create_gitignore_with_empty_patterns(self, tmp_path: Path):
        """Test create_gitignore with empty patterns list."""
        project_dir = tmp_path / "test_project"
        project_dir.mkdir()

        result = create_gitignore(project_dir, [])

        # With empty patterns, file is not created (nothing to write)
        assert result is True
        # File won't exist if there are no patterns to add
        assert not (project_dir / ".gitignore").exists()


# =============================================================================
# init_repository Tests (High-level function)
# =============================================================================


class TestInitRepository:
    """Tests for init_repository high-level function."""

    def test_init_repository_complete_workflow(self, tmp_path: Path):
        """Test init_repository performs complete initialization."""
        if not is_git_installed():
            pytest.skip("Git not installed on this system")

        project_dir = tmp_path / "test_project"
        project_dir.mkdir()

        # Create some files
        (project_dir / "README.md").write_text("# Test Project")
        (project_dir / "test.py").write_text("print('hello')")

        result = init_repository(
            project_dir,
            commit_message="Initial commit",
            initial_branch="main",
        )

        assert result is True
        assert (project_dir / ".git").exists()

    def test_init_repository_with_custom_message(self, tmp_path: Path):
        """Test init_repository with custom commit message."""
        if not is_git_installed():
            pytest.skip("Git not installed on this system")

        project_dir = tmp_path / "test_project"
        project_dir.mkdir()
        (project_dir / "README.md").write_text("# Test")

        result = init_repository(
            project_dir,
            commit_message="🎉 Custom initial commit",
        )

        assert result is True
        assert (project_dir / ".git").exists()

    def test_init_repository_handles_git_not_installed(self, tmp_path: Path):
        """Test init_repository handles git not being installed."""
        project_dir = tmp_path / "test_project"
        project_dir.mkdir()

        with patch("subprocess.run", side_effect=FileNotFoundError):
            # git_init will raise GitError, which should propagate
            with pytest.raises(GitError):
                init_repository(project_dir)


# =============================================================================
# Remote Operations Tests
# =============================================================================


class TestRemoteOperations:
    """Tests for git remote operations."""

    def test_get_remote_url_returns_url(self, tmp_path: Path):
        """Test get_remote_url returns remote URL."""
        if not is_git_installed():
            pytest.skip("Git not installed on this system")

        project_dir = tmp_path / "test_project"
        project_dir.mkdir()
        git_init(project_dir)

        # Add a remote
        add_remote(project_dir, "origin", "https://github.com/test/repo.git")

        url = get_remote_url(project_dir, "origin")

        assert url == "https://github.com/test/repo.git"

    def test_get_remote_url_returns_none_for_nonexistent(self, tmp_path: Path):
        """Test get_remote_url returns None for non-existent remote."""
        if not is_git_installed():
            pytest.skip("Git not installed on this system")

        project_dir = tmp_path / "test_project"
        project_dir.mkdir()
        git_init(project_dir)

        url = get_remote_url(project_dir, "nonexistent")

        assert url is None

    def test_add_remote_adds_remote(self, tmp_path: Path):
        """Test add_remote adds a git remote."""
        if not is_git_installed():
            pytest.skip("Git not installed on this system")

        project_dir = tmp_path / "test_project"
        project_dir.mkdir()
        git_init(project_dir)

        result = add_remote(project_dir, "origin", "https://github.com/test/repo.git")

        assert result is True

    def test_add_remote_returns_false_when_git_missing(self, tmp_path: Path):
        """Test add_remote returns False when git is not available."""
        project_dir = tmp_path / "test_project"
        project_dir.mkdir()

        with patch("subprocess.run", side_effect=FileNotFoundError):
            result = add_remote(project_dir, "origin", "https://github.com/test/repo.git")

            assert result is False


# =============================================================================
# Integration Tests
# =============================================================================


class TestGitOpsIntegration:
    """Integration tests for complete git workflows."""

    def test_complete_git_workflow(self, tmp_path: Path):
        """Test complete git workflow: init, add, commit."""
        if not is_git_installed():
            pytest.skip("Git not installed on this system")

        project_dir = tmp_path / "test_project"
        project_dir.mkdir()

        # Initialize repository
        assert git_init(project_dir) is True
        assert is_git_repo(project_dir) is True

        # Create files
        (project_dir / "README.md").write_text("# Test Project")
        (project_dir / "main.py").write_text("print('hello')")

        # Stage files
        assert git_add_all(project_dir) is True

        # Commit
        assert git_commit(project_dir, "Initial commit") is True

        # Check status
        status = git_status(project_dir)
        assert status is not None

    def test_graceful_degradation_without_git(self, tmp_path: Path):
        """Test that operations gracefully handle missing git."""
        project_dir = tmp_path / "test_project"
        project_dir.mkdir()

        with patch("subprocess.run", side_effect=FileNotFoundError):
            # Detection functions return False/None
            assert is_git_installed() is False
            assert get_git_version() is None

            # Operations return False instead of crashing
            assert git_add_all(project_dir) is False
            assert git_commit(project_dir, "test") is False
            assert git_status(project_dir) is None

            # git_init raises proper error
            with pytest.raises(GitError) as exc_info:
                git_init(project_dir)
            assert "not installed" in str(exc_info.value)

    def test_init_repository_creates_complete_setup(self, tmp_path: Path):
        """Test init_repository creates a complete git setup."""
        if not is_git_installed():
            pytest.skip("Git not installed on this system")

        project_dir = tmp_path / "test_project"
        project_dir.mkdir()

        # Create project files
        (project_dir / "README.md").write_text("# My Project")
        (project_dir / "src").mkdir()
        (project_dir / "src" / "main.py").write_text("def main(): pass")

        # Create .gitignore first (init_repository doesn't do this)
        create_gitignore(project_dir, ["*.pyc", "__pycache__/", ".venv/"])

        # Initialize with custom options
        result = init_repository(
            project_dir,
            initial_branch="main",
            commit_message="🎉 Initial commit",
        )

        assert result is True

        # Verify all components
        assert (project_dir / ".git").exists()
        assert (project_dir / ".gitignore").exists()

        gitignore_content = (project_dir / ".gitignore").read_text()
        assert "*.pyc" in gitignore_content
        assert "__pycache__/" in gitignore_content

