import os
from pathlib import Path

from app.platform.workspace.validation import PathTraversalError


class ControlledFileAccess:
    """Provides controlled, sandboxed filesystem access strictly confined to an

    authorized workspace root.
    """

    def __init__(self, root_path: str | Path) -> None:
        self.root_path = Path(root_path).resolve()
        self._norm_root = os.path.normcase(os.path.abspath(str(self.root_path)))

    def resolve_path(self, path: str | Path) -> Path:
        """Resolve a path and verify it does not escape the authorized workspace root.

        Rejects parent directory traversals ('..'), absolute escapes, and
        Windows drive hopping.
        """
        if path is None:
            raise PathTraversalError("Path cannot be None")

        path_obj = Path(path)

        if str(path).strip() in ("", "."):
            return self.root_path

        if path_obj.is_absolute():
            candidate = path_obj.resolve()
        else:
            candidate = (self.root_path / path_obj).resolve()

        norm_candidate = os.path.normcase(os.path.abspath(str(candidate)))

        is_inside = norm_candidate == self._norm_root or norm_candidate.startswith(
            self._norm_root + os.sep
        )

        if not is_inside:
            raise PathTraversalError(
                f"Path '{path}' escapes authorized workspace root '{self.root_path}'"
            )

        return candidate

    def is_safe_path(self, path: str | Path) -> bool:
        """Return True if path is safely within the workspace root, False otherwise."""
        try:
            self.resolve_path(path)
            return True
        except (PathTraversalError, OSError):
            return False

    def exists(self, path: str | Path) -> bool:
        """Check whether a resolved path exists."""
        resolved = self.resolve_path(path)
        return resolved.exists()

    def is_file(self, path: str | Path) -> bool:
        """Check whether a resolved path is a regular file."""
        resolved = self.resolve_path(path)
        return resolved.is_file()

    def is_dir(self, path: str | Path) -> bool:
        """Check whether a resolved path is a directory."""
        resolved = self.resolve_path(path)
        return resolved.is_dir()

    def read_text(self, path: str | Path, encoding: str = "utf-8") -> str:
        """Safely read text content of a file within the workspace root."""
        resolved = self.resolve_path(path)
        if not resolved.exists():
            raise FileNotFoundError(f"File not found: '{path}'")
        if not resolved.is_file():
            raise IsADirectoryError(f"Expected a file but found a directory: '{path}'")
        return resolved.read_text(encoding=encoding)

    def read_bytes(self, path: str | Path) -> bytes:
        """Safely read raw bytes of a file within the workspace root."""
        resolved = self.resolve_path(path)
        if not resolved.exists():
            raise FileNotFoundError(f"File not found: '{path}'")
        if not resolved.is_file():
            raise IsADirectoryError(f"Expected a file but found a directory: '{path}'")
        return resolved.read_bytes()

    def list_dir(self, path: str | Path = "") -> list[Path]:
        """List directory contents within the workspace root as relative paths."""
        resolved = self.resolve_path(path)
        if not resolved.exists():
            raise FileNotFoundError(f"Directory not found: '{path}'")
        if not resolved.is_dir():
            raise NotADirectoryError(f"Not a directory: '{path}'")

        items: list[Path] = []
        for entry in sorted(resolved.iterdir()):
            items.append(entry.relative_to(self.root_path))
        return items

    def get_file_info(self, path: str | Path) -> dict[str, object]:
        """Retrieve metadata for a file within the workspace root."""
        resolved = self.resolve_path(path)
        if not resolved.exists():
            raise FileNotFoundError(f"Path not found: '{path}'")

        stat = resolved.stat()
        if resolved == self.root_path:
            rel_path = ""
        else:
            rel_path = str(resolved.relative_to(self.root_path))
        return {
            "name": resolved.name,
            "relative_path": rel_path,
            "size": stat.st_size,
            "modified_at": stat.st_mtime,
            "is_dir": resolved.is_dir(),
            "is_file": resolved.is_file(),
            "extension": resolved.suffix,
        }
