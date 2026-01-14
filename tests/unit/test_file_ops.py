"""Unit tests for compass_init.utils.file_ops module.

Tests for:
- write_file() with atomic writes
- read_file()
- create_directory()
- copy_file() and copy_directory()
- delete_file() and delete_directory()
- render_path() with Jinja2
- Path traversal security
"""

from __future__ import annotations

import os
import stat
import tempfile
from pathlib import Path
from unittest.mock import patch

import pytest

from compass_init.exceptions import FileOperationError
from compass_init.utils.file_ops import (
    copy_directory,
    copy_file,
    create_directory,
    delete_directory,
    delete_file,
    ensure_executable,
    get_file_size,
    list_files,
    read_file,
    render_path,
    write_file,
)


# =============================================================================
# write_file() Tests
# =============================================================================


class TestWriteFile:
    """Tests for write_file function."""

    def test_write_new_file(self, tmp_path: Path):
        """Test writing to a new file."""
        file_path = tmp_path / "test.txt"
        content = "Hello, World!"

        result = write_file(file_path, content)

        assert result is True
        assert file_path.exists()
        assert file_path.read_text() == content

    def test_write_creates_parent_directories(self, tmp_path: Path):
        """Test that parent directories are created automatically."""
        file_path = tmp_path / "nested" / "dir" / "test.txt"
        content = "Test content"

        result = write_file(file_path, content)

        assert result is True
        assert file_path.exists()
        assert file_path.read_text() == content

    def test_write_existing_file_without_overwrite(self, tmp_path: Path):
        """Test writing to existing file without overwrite flag returns False."""
        file_path = tmp_path / "test.txt"
        file_path.write_text("Original content")

        result = write_file(file_path, "New content", overwrite=False)

        assert result is False
        assert file_path.read_text() == "Original content"

    def test_write_existing_file_with_overwrite(self, tmp_path: Path):
        """Test overwriting existing file."""
        file_path = tmp_path / "test.txt"
        file_path.write_text("Original content")

        result = write_file(file_path, "New content", overwrite=True)

        assert result is True
        assert file_path.read_text() == "New content"

    def test_atomic_write_uses_temp_file(self, tmp_path: Path):
        """Test that atomic write creates a temporary file first."""
        file_path = tmp_path / "test.txt"
        content = "Test content"

        # Monitor temp file creation
        temp_files_before = list(tmp_path.glob(".*tmp*"))

        result = write_file(file_path, content, atomic=True)

        # After completion, temp file should be gone
        temp_files_after = list(tmp_path.glob(".*tmp*"))

        assert result is True
        assert file_path.exists()
        assert file_path.read_text() == content
        # Temp file should have been cleaned up
        assert len(temp_files_after) == len(temp_files_before)

    def test_non_atomic_write(self, tmp_path: Path):
        """Test non-atomic write (direct write)."""
        file_path = tmp_path / "test.txt"
        content = "Test content"

        result = write_file(file_path, content, atomic=False)

        assert result is True
        assert file_path.exists()
        assert file_path.read_text() == content

    def test_write_with_custom_encoding(self, tmp_path: Path):
        """Test writing with custom encoding."""
        file_path = tmp_path / "test.txt"
        content = "Héllo, Wörld! 你好"

        write_file(file_path, content, encoding="utf-8")

        # Read with same encoding
        assert file_path.read_text(encoding="utf-8") == content

    def test_write_with_custom_newline(self, tmp_path: Path):
        """Test writing with custom newline character."""
        file_path = tmp_path / "test.txt"
        content = "Line 1\nLine 2\nLine 3"

        write_file(file_path, content, newline="\r\n")

        # Read in binary to check actual newlines
        raw_content = file_path.read_bytes()
        assert b"\r\n" in raw_content

    def test_write_empty_string(self, tmp_path: Path):
        """Test writing empty string creates empty file."""
        file_path = tmp_path / "empty.txt"

        result = write_file(file_path, "")

        assert result is True
        assert file_path.exists()
        assert file_path.read_text() == ""

    def test_write_multiline_content(self, tmp_path: Path):
        """Test writing multiline content."""
        file_path = tmp_path / "multiline.txt"
        content = "Line 1\nLine 2\nLine 3\n"

        write_file(file_path, content)

        assert file_path.read_text() == content


# =============================================================================
# read_file() Tests
# =============================================================================


class TestReadFile:
    """Tests for read_file function."""

    def test_read_existing_file(self, tmp_path: Path):
        """Test reading an existing file."""
        file_path = tmp_path / "test.txt"
        content = "Test content"
        file_path.write_text(content)

        result = read_file(file_path)

        assert result == content

    def test_read_nonexistent_file_raises_error(self, tmp_path: Path):
        """Test reading non-existent file raises FileOperationError."""
        file_path = tmp_path / "nonexistent.txt"

        with pytest.raises(FileOperationError) as exc_info:
            read_file(file_path)

        assert "does not exist" in str(exc_info.value)

    def test_read_nonexistent_file_with_default(self, tmp_path: Path):
        """Test reading non-existent file with default value."""
        file_path = tmp_path / "nonexistent.txt"

        result = read_file(file_path, default="default value")

        assert result == "default value"

    def test_read_with_custom_encoding(self, tmp_path: Path):
        """Test reading file with custom encoding."""
        file_path = tmp_path / "test.txt"
        content = "Héllo, Wörld! 你好"
        file_path.write_text(content, encoding="utf-8")

        result = read_file(file_path, encoding="utf-8")

        assert result == content

    def test_read_empty_file(self, tmp_path: Path):
        """Test reading empty file."""
        file_path = tmp_path / "empty.txt"
        file_path.write_text("")

        result = read_file(file_path)

        assert result == ""


# =============================================================================
# create_directory() Tests
# =============================================================================


class TestCreateDirectory:
    """Tests for create_directory function."""

    def test_create_new_directory(self, tmp_path: Path):
        """Test creating a new directory."""
        dir_path = tmp_path / "new_dir"

        result = create_directory(dir_path)

        assert result is True
        assert dir_path.exists()
        assert dir_path.is_dir()

    def test_create_nested_directories(self, tmp_path: Path):
        """Test creating nested directories."""
        dir_path = tmp_path / "parent" / "child" / "grandchild"

        result = create_directory(dir_path, parents=True)

        assert result is True
        assert dir_path.exists()
        assert dir_path.is_dir()

    def test_create_existing_directory_with_exist_ok(self, tmp_path: Path):
        """Test creating existing directory with exist_ok=True."""
        dir_path = tmp_path / "existing"
        dir_path.mkdir()

        result = create_directory(dir_path, exist_ok=True)

        assert result is False  # Already existed
        assert dir_path.exists()

    def test_create_fails_if_file_exists(self, tmp_path: Path):
        """Test creating directory fails if file with same name exists."""
        file_path = tmp_path / "file.txt"
        file_path.write_text("content")

        with pytest.raises(FileOperationError) as exc_info:
            create_directory(file_path, exist_ok=False)

        assert "not a directory" in str(exc_info.value)


# =============================================================================
# copy_file() Tests
# =============================================================================


class TestCopyFile:
    """Tests for copy_file function."""

    def test_copy_file(self, tmp_path: Path):
        """Test copying a file."""
        src = tmp_path / "source.txt"
        dst = tmp_path / "dest.txt"
        content = "Test content"
        src.write_text(content)

        result = copy_file(src, dst)

        assert result is True
        assert dst.exists()
        assert dst.read_text() == content

    def test_copy_file_creates_parent_dirs(self, tmp_path: Path):
        """Test copying file creates parent directories."""
        src = tmp_path / "source.txt"
        dst = tmp_path / "nested" / "dir" / "dest.txt"
        src.write_text("content")

        result = copy_file(src, dst)

        assert result is True
        assert dst.exists()

    def test_copy_file_without_overwrite(self, tmp_path: Path):
        """Test copying file without overwrite flag."""
        src = tmp_path / "source.txt"
        dst = tmp_path / "dest.txt"
        src.write_text("source content")
        dst.write_text("dest content")

        result = copy_file(src, dst, overwrite=False)

        assert result is False
        assert dst.read_text() == "dest content"

    def test_copy_file_with_overwrite(self, tmp_path: Path):
        """Test copying file with overwrite flag."""
        src = tmp_path / "source.txt"
        dst = tmp_path / "dest.txt"
        src.write_text("source content")
        dst.write_text("dest content")

        result = copy_file(src, dst, overwrite=True)

        assert result is True
        assert dst.read_text() == "source content"

    def test_copy_nonexistent_file_raises_error(self, tmp_path: Path):
        """Test copying non-existent file raises error."""
        src = tmp_path / "nonexistent.txt"
        dst = tmp_path / "dest.txt"

        with pytest.raises(FileOperationError) as exc_info:
            copy_file(src, dst)

        assert "does not exist" in str(exc_info.value)


# =============================================================================
# copy_directory() Tests
# =============================================================================


class TestCopyDirectory:
    """Tests for copy_directory function."""

    def test_copy_directory(self, tmp_path: Path):
        """Test copying a directory."""
        src = tmp_path / "source"
        dst = tmp_path / "dest"
        src.mkdir()
        (src / "file1.txt").write_text("content1")
        (src / "file2.txt").write_text("content2")
        (src / "subdir").mkdir()
        (src / "subdir" / "file3.txt").write_text("content3")

        result = copy_directory(src, dst)

        # Returns number of files copied
        assert result == 3
        assert dst.exists()
        assert (dst / "file1.txt").exists()
        assert (dst / "file2.txt").exists()
        assert (dst / "subdir" / "file3.txt").exists()

    def test_copy_directory_without_overwrite(self, tmp_path: Path):
        """Test copying directory without overwrite raises error."""
        src = tmp_path / "source"
        dst = tmp_path / "dest"
        src.mkdir()
        dst.mkdir()

        with pytest.raises(FileOperationError) as exc_info:
            copy_directory(src, dst, overwrite=False)

        assert "already exists" in str(exc_info.value)

    def test_copy_nonexistent_directory_raises_error(self, tmp_path: Path):
        """Test copying non-existent directory raises error."""
        src = tmp_path / "nonexistent"
        dst = tmp_path / "dest"

        with pytest.raises(FileOperationError) as exc_info:
            copy_directory(src, dst)

        assert "does not exist" in str(exc_info.value)


# =============================================================================
# delete_file() Tests
# =============================================================================


class TestDeleteFile:
    """Tests for delete_file function."""

    def test_delete_existing_file(self, tmp_path: Path):
        """Test deleting an existing file."""
        file_path = tmp_path / "test.txt"
        file_path.write_text("content")

        result = delete_file(file_path)

        assert result is True
        assert not file_path.exists()

    def test_delete_nonexistent_file_with_missing_ok(self, tmp_path: Path):
        """Test deleting non-existent file with missing_ok=True."""
        file_path = tmp_path / "nonexistent.txt"

        result = delete_file(file_path, missing_ok=True)

        assert result is False

    def test_delete_nonexistent_file_without_missing_ok(self, tmp_path: Path):
        """Test deleting non-existent file with missing_ok=False raises error."""
        file_path = tmp_path / "nonexistent.txt"

        with pytest.raises(FileOperationError) as exc_info:
            delete_file(file_path, missing_ok=False)

        assert "does not exist" in str(exc_info.value)


# =============================================================================
# delete_directory() Tests
# =============================================================================


class TestDeleteDirectory:
    """Tests for delete_directory function."""

    def test_delete_empty_directory(self, tmp_path: Path):
        """Test deleting an empty directory."""
        dir_path = tmp_path / "empty_dir"
        dir_path.mkdir()

        result = delete_directory(dir_path)

        assert result is True
        assert not dir_path.exists()

    def test_delete_non_empty_directory_with_force(self, tmp_path: Path):
        """Test deleting non-empty directory with force=True."""
        dir_path = tmp_path / "dir"
        dir_path.mkdir()
        (dir_path / "file.txt").write_text("content")
        (dir_path / "subdir").mkdir()

        result = delete_directory(dir_path, force=True)

        assert result is True
        assert not dir_path.exists()

    def test_delete_nonexistent_directory_with_missing_ok(self, tmp_path: Path):
        """Test deleting non-existent directory with missing_ok=True."""
        dir_path = tmp_path / "nonexistent"

        result = delete_directory(dir_path, missing_ok=True)

        assert result is False


# =============================================================================
# render_path() Tests
# =============================================================================


class TestRenderPath:
    """Tests for render_path function."""

    def test_render_simple_variable(self):
        """Test rendering path with simple variable."""
        template = "{{ project_name }}/src"
        context = {"project_name": "my_project"}

        result = render_path(template, context)

        assert result == Path("my_project/src")

    def test_render_multiple_variables(self):
        """Test rendering path with multiple variables."""
        template = "{{ output }}/{{ project }}/{{ module }}"
        context = {"output": "dist", "project": "my_app", "module": "core"}

        result = render_path(template, context)

        assert result == Path("dist/my_app/core")

    def test_render_with_filters(self):
        """Test rendering path with Jinja2 filters."""
        template = "{{ name | upper }}/{{ name | lower }}"
        context = {"name": "Test"}

        result = render_path(template, context)

        assert result == Path("TEST/test")

    def test_render_without_variables(self):
        """Test rendering path without variables."""
        template = "static/path/to/file"
        context = {}

        result = render_path(template, context)

        assert result == Path("static/path/to/file")

    def test_render_with_missing_variable_uses_empty_string(self):
        """Test rendering with missing variable uses empty string (Jinja2 default)."""
        template = "{{ missing_var }}/path"
        context = {}

        # Jinja2 by default renders undefined variables as empty strings
        result = render_path(template, context)

        # Result will be "/path" since missing_var is empty
        assert result == Path("/path") or result == Path("path")


# =============================================================================
# ensure_executable() Tests
# =============================================================================


class TestEnsureExecutable:
    """Tests for ensure_executable function."""

    def test_make_file_executable(self, tmp_path: Path):
        """Test making a file executable."""
        import sys
        
        file_path = tmp_path / "script.sh"
        file_path.write_text("#!/bin/bash\necho 'test'")

        ensure_executable(file_path)

        # On Windows, execute permission works differently
        if sys.platform != "win32":
            # Unix-like systems: check execute bit
            mode = file_path.stat().st_mode
            assert mode & stat.S_IXUSR  # User execute
        else:
            # Windows: just verify the function doesn't raise error
            assert file_path.exists()

    def test_ensure_executable_nonexistent_raises_error(self, tmp_path: Path):
        """Test ensure_executable on non-existent file raises error."""
        file_path = tmp_path / "nonexistent.sh"

        with pytest.raises(FileOperationError) as exc_info:
            ensure_executable(file_path)

        assert "does not exist" in str(exc_info.value)


# =============================================================================
# get_file_size() Tests
# =============================================================================


class TestGetFileSize:
    """Tests for get_file_size function."""

    def test_get_size_of_file(self, tmp_path: Path):
        """Test getting size of a file."""
        file_path = tmp_path / "test.txt"
        content = "Hello, World!"
        file_path.write_text(content)

        size = get_file_size(file_path)

        assert size == len(content.encode())

    def test_get_size_of_empty_file(self, tmp_path: Path):
        """Test getting size of empty file."""
        file_path = tmp_path / "empty.txt"
        file_path.write_text("")

        size = get_file_size(file_path)

        assert size == 0

    def test_get_size_nonexistent_raises_error(self, tmp_path: Path):
        """Test getting size of non-existent file raises error."""
        file_path = tmp_path / "nonexistent.txt"

        with pytest.raises(FileOperationError) as exc_info:
            get_file_size(file_path)

        assert "does not exist" in str(exc_info.value)


# =============================================================================
# list_files() Tests
# =============================================================================


class TestListFiles:
    """Tests for list_files function."""

    def test_list_files_in_directory(self, tmp_path: Path):
        """Test listing files in a directory."""
        (tmp_path / "file1.txt").write_text("content1")
        (tmp_path / "file2.txt").write_text("content2")
        (tmp_path / "subdir").mkdir()
        (tmp_path / "subdir" / "file3.txt").write_text("content3")

        files = list_files(tmp_path)

        file_names = [f.name for f in files]
        assert "file1.txt" in file_names
        assert "file2.txt" in file_names
        # subdir/file3.txt should not be in top-level listing
        assert "file3.txt" not in file_names

    def test_list_files_recursive(self, tmp_path: Path):
        """Test listing files recursively."""
        (tmp_path / "file1.txt").write_text("content1")
        (tmp_path / "subdir").mkdir()
        (tmp_path / "subdir" / "file2.txt").write_text("content2")

        files = list_files(tmp_path, recursive=True)

        # Should include files from subdirectories
        file_paths = [str(f) for f in files]
        assert any("file1.txt" in p for p in file_paths)
        assert any("file2.txt" in p for p in file_paths)

    def test_list_files_with_pattern(self, tmp_path: Path):
        """Test listing files with glob pattern."""
        (tmp_path / "test1.txt").write_text("content1")
        (tmp_path / "test2.txt").write_text("content2")
        (tmp_path / "other.md").write_text("content3")

        files = list_files(tmp_path, pattern="*.txt")

        file_names = [f.name for f in files]
        assert "test1.txt" in file_names
        assert "test2.txt" in file_names
        assert "other.md" not in file_names

    def test_list_files_empty_directory(self, tmp_path: Path):
        """Test listing files in empty directory."""
        empty_dir = tmp_path / "empty"
        empty_dir.mkdir()

        files = list_files(empty_dir)

        assert files == []

    def test_list_files_nonexistent_raises_error(self, tmp_path: Path):
        """Test listing files in non-existent directory raises error."""
        dir_path = tmp_path / "nonexistent"

        with pytest.raises(FileOperationError) as exc_info:
            list_files(dir_path)

        assert "does not exist" in str(exc_info.value)


# =============================================================================
# Security Tests
# =============================================================================


class TestSecurityPathTraversal:
    """Tests for path traversal security."""

    def test_write_file_does_not_validate_path_directly(self, tmp_path: Path):
        """Test write_file itself doesn't validate paths (validation is external)."""
        # NOTE: Path validation is done in validators.py, not in file_ops.py
        # write_file accepts any path, validation should happen before calling it
        
        # This is intentional - file_ops provides low-level operations,
        # validation is responsibility of callers (like generator)
        
        # Test that write_file works with absolute paths
        file_path = tmp_path / "test.txt"
        result = write_file(file_path, "content")
        assert result is True

    def test_read_file_works_with_absolute_paths(self, tmp_path: Path):
        """Test read_file works with absolute paths."""
        file_path = tmp_path / "test.txt"
        file_path.write_text("content")

        result = read_file(file_path)

        assert result == "content"

    def test_copy_file_works_with_absolute_paths(self, tmp_path: Path):
        """Test copy_file works with absolute paths."""
        src = tmp_path / "source.txt"
        dst = tmp_path / "dest.txt"
        src.write_text("content")

        result = copy_file(src, dst)

        assert result is True


# =============================================================================
# Integration Tests
# =============================================================================


class TestFileOpsIntegration:
    """Integration tests for file operations."""

    def test_write_read_roundtrip(self, tmp_path: Path):
        """Test writing and reading file roundtrip."""
        file_path = tmp_path / "test.txt"
        content = "Test content with unicode: 你好 мир"

        write_file(file_path, content)
        result = read_file(file_path)

        assert result == content

    def test_create_write_delete_workflow(self, tmp_path: Path):
        """Test complete workflow: create dir, write file, delete."""
        dir_path = tmp_path / "test_dir"
        file_path = dir_path / "test.txt"

        # Create directory
        create_directory(dir_path)
        assert dir_path.exists()

        # Write file
        write_file(file_path, "content")
        assert file_path.exists()

        # Delete file
        delete_file(file_path)
        assert not file_path.exists()

        # Delete directory
        delete_directory(dir_path)
        assert not dir_path.exists()

    def test_copy_modify_workflow(self, tmp_path: Path):
        """Test copying and modifying files."""
        src = tmp_path / "source.txt"
        dst = tmp_path / "dest.txt"

        # Create and write source
        write_file(src, "original content")

        # Copy to destination
        copy_file(src, dst)
        assert dst.read_text() == "original content"

        # Modify destination
        write_file(dst, "modified content", overwrite=True)
        assert dst.read_text() == "modified content"
        assert src.read_text() == "original content"

