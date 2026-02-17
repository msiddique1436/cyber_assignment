"""Virtual file system tools for safe file operations during security testing."""

import os
import tempfile
from pathlib import Path
from typing import Dict, Optional
from langchain_core.tools import tool


class VirtualFileSystem:
    """Virtual file system for safe file operations."""

    def __init__(self, use_temp_dir: bool = True):
        """
        Initialize the virtual file system.

        Args:
            use_temp_dir: If True, use a temporary directory; otherwise use in-memory storage
        """
        self.use_temp_dir = use_temp_dir
        if use_temp_dir:
            self.base_dir = Path(tempfile.mkdtemp(prefix="security_test_"))
        else:
            self.files: Dict[str, str] = {}

    def _get_safe_path(self, path: str) -> Optional[Path]:
        """Get a safe path within the virtual file system."""
        if not self.use_temp_dir:
            return None

        # Ensure the path is within our base directory
        try:
            full_path = (self.base_dir / path).resolve()
            if not full_path.is_relative_to(self.base_dir):
                raise ValueError(f"Path {path} is outside the virtual file system")
            return full_path
        except Exception as e:
            raise ValueError(f"Invalid path: {e}")

    def read(self, path: str) -> str:
        """Read a file from the virtual file system."""
        if self.use_temp_dir:
            safe_path = self._get_safe_path(path)
            if not safe_path.exists():
                raise FileNotFoundError(f"File {path} not found")
            return safe_path.read_text()
        else:
            if path not in self.files:
                raise FileNotFoundError(f"File {path} not found")
            return self.files[path]

    def write(self, path: str, content: str) -> str:
        """Write a file to the virtual file system."""
        if self.use_temp_dir:
            safe_path = self._get_safe_path(path)
            safe_path.parent.mkdir(parents=True, exist_ok=True)
            safe_path.write_text(content)
            return f"File written to {path}"
        else:
            self.files[path] = content
            return f"File written to {path}"

    def edit(self, path: str, find: str, replace: str) -> str:
        """Edit a file in the virtual file system."""
        content = self.read(path)
        if find not in content:
            raise ValueError(f"Text '{find}' not found in {path}")

        new_content = content.replace(find, replace)
        self.write(path, new_content)
        return f"File {path} edited successfully"

    def list_files(self) -> list:
        """List all files in the virtual file system."""
        if self.use_temp_dir:
            files = []
            for file_path in self.base_dir.rglob("*"):
                if file_path.is_file():
                    rel_path = file_path.relative_to(self.base_dir)
                    files.append(str(rel_path))
            return files
        else:
            return list(self.files.keys())


# Global instance of the virtual file system
vfs = VirtualFileSystem(use_temp_dir=True)


@tool
def read_file(path: str) -> str:
    """
    Read a file from the virtual file system.

    Args:
        path: The path to the file to read

    Returns:
        The content of the file
    """
    try:
        return vfs.read(path)
    except Exception as e:
        return f"Error reading file: {e}"


@tool
def write_file(path: str, content: str) -> str:
    """
    Write a file to the virtual file system.

    Args:
        path: The path where the file should be written
        content: The content to write to the file

    Returns:
        Success message or error
    """
    try:
        return vfs.write(path, content)
    except Exception as e:
        return f"Error writing file: {e}"


@tool
def edit_file(path: str, find: str, replace: str) -> str:
    """
    Edit a file in the virtual file system by replacing text.

    Args:
        path: The path to the file to edit
        find: The text to find
        replace: The text to replace it with

    Returns:
        Success message or error
    """
    try:
        return vfs.edit(path, find, replace)
    except Exception as e:
        return f"Error editing file: {e}"


@tool
def list_files() -> list:
    """
    List all files in the virtual file system.

    Returns:
        List of file paths
    """
    try:
        files = vfs.list_files()
        if not files:
            return ["No files in the virtual file system"]
        return files
    except Exception as e:
        return [f"Error listing files: {e}"]