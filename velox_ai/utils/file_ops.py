"""Safe file operations for Compass-Init.

This module provides utility functions for file system operations with
safety features like atomic writes, permission handling, and path rendering.

Example:
    Writing a file safely::

        from compass_init.utils.file_ops import write_file
        from pathlib import Path

        success = write_file(Path("output.txt"), "content", overwrite=True)

    Rendering a path template::

        from compass_init.utils.file_ops import render_path

        path = render_path("{{ project_name }}/src", {"project_name": "my_app"})
        # Returns: Path("my_app/src")
"""

from __future__ import annotations

import os
import shutil
import stat
import tempfile
from pathlib import Path
from typing import Any, Dict, List, Optional, Union

from jinja2 import Environment, BaseLoader, TemplateError

from compass_init.exceptions import FileOperationError


def write_file(
    path: Path,
    content: str,
    *,
    overwrite: bool = False,
    atomic: bool = True,
    encoding: str = "utf-8",
    newline: Optional[str] = None,
) -> bool:
    """Write content to a file safely.

    Uses atomic write by default: writes to a temporary file first,
    then renames to the target path. This prevents partial writes.

    Args:
        path: Path to the file to write.
        content: Content to write to the file.
        overwrite: If True, overwrite existing files. If False, skip.
        atomic: If True, use atomic write (temp file + rename).
        encoding: File encoding (default: utf-8).
        newline: Newline character(s) to use. None = system default.

    Returns:
        True if the file was written, False if skipped (already exists).

    Raises:
        FileOperationError: If the write operation fails.

    Example:
        >>> write_file(Path("test.txt"), "Hello World")
        True
        >>> write_file(Path("test.txt"), "New content", overwrite=False)
        False  # Skipped, already exists
    """
    path = Path(path)

    # Check if file exists
    if path.exists() and not overwrite:
        return False

    # Ensure parent directory exists
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
    except OSError as e:
        raise FileOperationError(
            f"Cannot create directory '{path.parent}': {e}",
            suggestion="Check permissions on parent directory",
        ) from e

    try:
        if atomic:
            # Atomic write: write to temp file, then rename
            fd, temp_path = tempfile.mkstemp(
                dir=path.parent,
                prefix=f".{path.name}.",
                suffix=".tmp",
            )
            try:
                with os.fdopen(fd, "w", encoding=encoding, newline=newline) as f:
                    f.write(content)

                # Rename temp file to target (atomic on POSIX)
                shutil.move(temp_path, path)
            except Exception:
                # Clean up temp file on failure
                if os.path.exists(temp_path):
                    os.unlink(temp_path)
                raise
        else:
            # Direct write
            with open(path, "w", encoding=encoding, newline=newline) as f:
                f.write(content)

        return True

    except OSError as e:
        raise FileOperationError(
            f"Cannot write to file '{path}': {e}",
            suggestion="Check disk space and permissions",
        ) from e


def read_file(
    path: Path,
    *,
    encoding: str = "utf-8",
    default: Optional[str] = None,
) -> str:
    """Read content from a file.

    Args:
        path: Path to the file to read.
        encoding: File encoding (default: utf-8).
        default: Default value if file doesn't exist. If None, raises error.

    Returns:
        File content as string.

    Raises:
        FileOperationError: If the read operation fails.

    Example:
        >>> content = read_file(Path("test.txt"))
        >>> content = read_file(Path("missing.txt"), default="")
    """
    path = Path(path)

    if not path.exists():
        if default is not None:
            return default
        raise FileOperationError(
            f"File '{path}' does not exist",
            suggestion="Check the file path",
        )

    try:
        return path.read_text(encoding=encoding)
    except OSError as e:
        raise FileOperationError(
            f"Cannot read file '{path}': {e}",
            suggestion="Check file permissions",
        ) from e


def create_directory(
    path: Path,
    *,
    parents: bool = True,
    exist_ok: bool = True,
    mode: int = 0o755,
) -> bool:
    """Create a directory with proper permissions.

    Args:
        path: Path to the directory to create.
        parents: If True, create parent directories as needed.
        exist_ok: If True, don't raise error if directory exists.
        mode: Directory permissions (default: 0o755).

    Returns:
        True if directory was created, False if it already existed.

    Raises:
        FileOperationError: If the directory cannot be created.

    Example:
        >>> create_directory(Path("output/subdir"))
        True
    """
    path = Path(path)

    if path.exists():
        if path.is_dir():
            return False
        raise FileOperationError(
            f"Path '{path}' exists but is not a directory",
            suggestion="Remove the file or choose a different path",
        )

    try:
        path.mkdir(parents=parents, exist_ok=exist_ok, mode=mode)
        return True
    except OSError as e:
        raise FileOperationError(
            f"Cannot create directory '{path}': {e}",
            suggestion="Check permissions on parent directory",
        ) from e


def copy_file(
    src: Path,
    dst: Path,
    *,
    overwrite: bool = False,
    preserve_metadata: bool = False,
) -> bool:
    """Copy a file safely.

    Args:
        src: Source file path.
        dst: Destination file path.
        overwrite: If True, overwrite existing files.
        preserve_metadata: If True, preserve file metadata (times, permissions).

    Returns:
        True if file was copied, False if skipped (already exists).

    Raises:
        FileOperationError: If the copy operation fails.

    Example:
        >>> copy_file(Path("src.txt"), Path("dst.txt"))
        True
    """
    src = Path(src)
    dst = Path(dst)

    if not src.exists():
        raise FileOperationError(
            f"Source file '{src}' does not exist",
            suggestion="Check the source file path",
        )

    if dst.exists() and not overwrite:
        return False

    try:
        # Ensure parent directory exists
        dst.parent.mkdir(parents=True, exist_ok=True)

        if preserve_metadata:
            shutil.copy2(src, dst)
        else:
            shutil.copy(src, dst)

        return True
    except OSError as e:
        raise FileOperationError(
            f"Cannot copy '{src}' to '{dst}': {e}",
            suggestion="Check disk space and permissions",
        ) from e


def copy_directory(
    src: Path,
    dst: Path,
    *,
    overwrite: bool = False,
    ignore_patterns: Optional[List[str]] = None,
) -> int:
    """Copy a directory recursively.

    Args:
        src: Source directory path.
        dst: Destination directory path.
        overwrite: If True, overwrite existing files.
        ignore_patterns: List of glob patterns to ignore.

    Returns:
        Number of files copied.

    Raises:
        FileOperationError: If the copy operation fails.

    Example:
        >>> copy_directory(Path("src_dir"), Path("dst_dir"))
        5  # 5 files copied
    """
    src = Path(src)
    dst = Path(dst)

    if not src.exists():
        raise FileOperationError(
            f"Source directory '{src}' does not exist",
            suggestion="Check the source directory path",
        )

    if not src.is_dir():
        raise FileOperationError(
            f"Source '{src}' is not a directory",
            suggestion="Use copy_file for files",
        )

    # Build ignore function
    ignore_func = None
    if ignore_patterns:
        ignore_func = shutil.ignore_patterns(*ignore_patterns)

    try:
        if dst.exists():
            if overwrite:
                shutil.rmtree(dst)
            else:
                raise FileOperationError(
                    f"Destination '{dst}' already exists",
                    suggestion="Use overwrite=True or choose different path",
                )

        shutil.copytree(src, dst, ignore=ignore_func)

        # Count files
        count = sum(1 for _ in dst.rglob("*") if _.is_file())
        return count

    except OSError as e:
        raise FileOperationError(
            f"Cannot copy directory '{src}' to '{dst}': {e}",
            suggestion="Check disk space and permissions",
        ) from e


def delete_file(path: Path, *, missing_ok: bool = True) -> bool:
    """Delete a file.

    Args:
        path: Path to the file to delete.
        missing_ok: If True, don't raise error if file doesn't exist.

    Returns:
        True if file was deleted, False if it didn't exist.

    Raises:
        FileOperationError: If the delete operation fails.

    Example:
        >>> delete_file(Path("test.txt"))
        True
    """
    path = Path(path)

    if not path.exists():
        if missing_ok:
            return False
        raise FileOperationError(
            f"File '{path}' does not exist",
            suggestion="Check the file path",
        )

    try:
        path.unlink()
        return True
    except OSError as e:
        raise FileOperationError(
            f"Cannot delete file '{path}': {e}",
            suggestion="Check file permissions",
        ) from e


def delete_directory(
    path: Path,
    *,
    missing_ok: bool = True,
    force: bool = False,
) -> bool:
    """Delete a directory.

    Args:
        path: Path to the directory to delete.
        missing_ok: If True, don't raise error if directory doesn't exist.
        force: If True, delete non-empty directories.

    Returns:
        True if directory was deleted, False if it didn't exist.

    Raises:
        FileOperationError: If the delete operation fails.

    Example:
        >>> delete_directory(Path("output"), force=True)
        True
    """
    path = Path(path)

    if not path.exists():
        if missing_ok:
            return False
        raise FileOperationError(
            f"Directory '{path}' does not exist",
            suggestion="Check the directory path",
        )

    try:
        if force:
            shutil.rmtree(path)
        else:
            path.rmdir()  # Only works for empty directories
        return True
    except OSError as e:
        raise FileOperationError(
            f"Cannot delete directory '{path}': {e}",
            suggestion="Use force=True for non-empty directories",
        ) from e


def render_path(
    path_template: str,
    context: Dict[str, Any],
) -> Path:
    """Render a path template with Jinja2 variables.

    Allows using Jinja2 syntax in path strings, which is useful for
    dynamically named directories and files.

    Args:
        path_template: Path string with optional Jinja2 variables.
        context: Dictionary of variables for rendering.

    Returns:
        Rendered path as Path object.

    Raises:
        FileOperationError: If rendering fails.

    Example:
        >>> render_path("{{ project_name }}/src", {"project_name": "my_app"})
        Path('my_app/src')
        >>> render_path("{{ name }}_{{ version }}.py", {"name": "app", "version": "1"})
        Path('app_1.py')
    """
    if "{{" not in path_template and "{%" not in path_template:
        # No template syntax, return as-is
        return Path(path_template)

    try:
        env = Environment(loader=BaseLoader())
        template = env.from_string(path_template)
        rendered = template.render(context)
        return Path(rendered)
    except TemplateError as e:
        raise FileOperationError(
            f"Cannot render path template '{path_template}': {e}",
            suggestion="Check template syntax and context variables",
        ) from e


def ensure_executable(path: Path) -> None:
    """Make a file executable.

    Adds executable permission for the file owner.

    Args:
        path: Path to the file.

    Raises:
        FileOperationError: If the operation fails.

    Example:
        >>> ensure_executable(Path("script.sh"))
    """
    path = Path(path)

    if not path.exists():
        raise FileOperationError(
            f"File '{path}' does not exist",
            suggestion="Check the file path",
        )

    try:
        current_mode = path.stat().st_mode
        new_mode = current_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH
        path.chmod(new_mode)
    except OSError as e:
        raise FileOperationError(
            f"Cannot make '{path}' executable: {e}",
            suggestion="Check file permissions",
        ) from e


def get_file_size(path: Path) -> int:
    """Get the size of a file in bytes.

    Args:
        path: Path to the file.

    Returns:
        File size in bytes.

    Raises:
        FileOperationError: If the operation fails.

    Example:
        >>> get_file_size(Path("test.txt"))
        1024
    """
    path = Path(path)

    if not path.exists():
        raise FileOperationError(
            f"File '{path}' does not exist",
            suggestion="Check the file path",
        )

    try:
        return path.stat().st_size
    except OSError as e:
        raise FileOperationError(
            f"Cannot get size of '{path}': {e}",
            suggestion="Check file permissions",
        ) from e


def list_files(
    directory: Path,
    *,
    pattern: str = "*",
    recursive: bool = False,
) -> List[Path]:
    """List files in a directory.

    Args:
        directory: Directory to list files from.
        pattern: Glob pattern to match (default: "*").
        recursive: If True, search recursively.

    Returns:
        List of file paths.

    Raises:
        FileOperationError: If the operation fails.

    Example:
        >>> list_files(Path("src"), pattern="*.py", recursive=True)
        [Path('src/main.py'), Path('src/utils/helper.py')]
    """
    directory = Path(directory)

    if not directory.exists():
        raise FileOperationError(
            f"Directory '{directory}' does not exist",
            suggestion="Check the directory path",
        )

    try:
        if recursive:
            return list(directory.rglob(pattern))
        else:
            return list(directory.glob(pattern))
    except OSError as e:
        raise FileOperationError(
            f"Cannot list files in '{directory}': {e}",
            suggestion="Check directory permissions",
        ) from e
