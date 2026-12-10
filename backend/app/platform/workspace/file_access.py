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
        """Retrieve metadata for a file or directory within the workspace root."""
        resolved = self.resolve_path(path)
        if not resolved.exists():
            raise FileNotFoundError(f"Path not found: '{path}'")

        stat = resolved.stat()
        if resolved == self.root_path:
            rel_path = ""
        else:
            rel_path = str(resolved.relative_to(self.root_path)).replace("\\", "/")
        return {
            "name": resolved.name or self.root_path.name,
            "relative_path": rel_path,
            "size": stat.st_size if not resolved.is_dir() else 0,
            "modified_at": stat.st_mtime,
            "is_dir": resolved.is_dir(),
            "is_file": resolved.is_file(),
            "extension": resolved.suffix if not resolved.is_dir() else "",
        }

    def write_text(
        self, path: str | Path, content: str, encoding: str = "utf-8"
    ) -> dict[str, object]:
        """Safely write text content to a file within the workspace root."""
        resolved = self.resolve_path(path)
        if resolved == self.root_path:
            raise IsADirectoryError("Cannot write file content to workspace root directory")
        if resolved.exists() and resolved.is_dir():
            raise IsADirectoryError(f"Target is an existing directory: '{path}'")

        resolved.parent.mkdir(parents=True, exist_ok=True)
        resolved.write_text(content, encoding=encoding)
        return self.get_file_info(path)

    def write_bytes(self, path: str | Path, data: bytes) -> dict[str, object]:
        """Safely write raw bytes to a file within the workspace root."""
        resolved = self.resolve_path(path)
        if resolved == self.root_path:
            raise IsADirectoryError("Cannot write bytes to workspace root directory")
        if resolved.exists() and resolved.is_dir():
            raise IsADirectoryError(f"Target is an existing directory: '{path}'")

        resolved.parent.mkdir(parents=True, exist_ok=True)
        resolved.write_bytes(data)
        return self.get_file_info(path)

    def create_file(
        self, path: str | Path, content: str = "", encoding: str = "utf-8"
    ) -> dict[str, object]:
        """Safely create a new file within the workspace root."""
        resolved = self.resolve_path(path)
        if resolved == self.root_path:
            raise IsADirectoryError("Cannot create a file named as workspace root")
        if resolved.exists() and resolved.is_dir():
            raise FileExistsError(f"A directory with name '{path}' already exists")

        resolved.parent.mkdir(parents=True, exist_ok=True)
        resolved.write_text(content, encoding=encoding)
        return self.get_file_info(path)

    def create_directory(self, path: str | Path) -> dict[str, object]:
        """Safely create a directory within the workspace root."""
        resolved = self.resolve_path(path)
        if resolved.exists() and resolved.is_file():
            raise FileExistsError(f"A file with name '{path}' already exists")

        resolved.mkdir(parents=True, exist_ok=True)
        return self.get_file_info(path)

    def rename(self, old_path: str | Path, new_path: str | Path) -> dict[str, object]:
        """Safely rename or move a file/directory within the workspace root."""
        resolved_old = self.resolve_path(old_path)
        resolved_new = self.resolve_path(new_path)

        if resolved_old == self.root_path:
            raise ValueError("Cannot rename workspace root directory")
        if resolved_new == self.root_path:
            raise ValueError("Target cannot be the workspace root directory")

        if not resolved_old.exists():
            raise FileNotFoundError(f"Source path not found: '{old_path}'")
        if resolved_new.exists() and resolved_old != resolved_new:
            raise FileExistsError(f"Destination path already exists: '{new_path}'")

        resolved_new.parent.mkdir(parents=True, exist_ok=True)
        resolved_old.rename(resolved_new)
        return self.get_file_info(new_path)

    def delete(self, path: str | Path) -> bool:
        """Safely delete a file or directory within the workspace root."""
        resolved = self.resolve_path(path)
        if resolved == self.root_path:
            raise ValueError("Cannot delete workspace root directory")

        if not resolved.exists():
            raise FileNotFoundError(f"Path not found: '{path}'")

        if resolved.is_dir():
            import shutil
            shutil.rmtree(resolved)
        else:
            resolved.unlink()

        return True

    def get_tree(
        self, path: str | Path = "", recursive: bool = True, max_depth: int = 20
    ) -> list[dict[str, object]]:
        """Retrieve structured file/folder tree items for the workspace root or a subpath."""
        resolved = self.resolve_path(path)
        if not resolved.exists():
            raise FileNotFoundError(f"Directory not found: '{path}'")
        if not resolved.is_dir():
            raise NotADirectoryError(f"Not a directory: '{path}'")

        IGNORED_TREE_DIRS = {
            ".git",
            ".venv",
            "venv",
            "node_modules",
            "__pycache__",
            "target",
            ".pytest_cache",
            ".ruff_cache",
            ".mypy_cache",
        }

        def _build_nodes(current_dir: Path, current_depth: int) -> list[dict[str, object]]:
            nodes: list[dict[str, object]] = []
            try:
                entries = sorted(
                    current_dir.iterdir(),
                    key=lambda e: (0 if e.is_dir() else 1, e.name.lower()),
                )
            except OSError:
                return nodes

            for entry in entries:
                is_directory = entry.is_dir()
                if is_directory and entry.name in IGNORED_TREE_DIRS:
                    continue
                rel_path = str(entry.relative_to(self.root_path)).replace("\\", "/")
                stat = entry.stat() if entry.exists() else None

                node: dict[str, object] = {
                    "name": entry.name,
                    "relative_path": rel_path,
                    "is_dir": is_directory,
                    "is_file": not is_directory,
                    "size": stat.st_size if stat and not is_directory else 0,
                    "modified_at": stat.st_mtime if stat else 0.0,
                    "extension": entry.suffix if not is_directory else "",
                }

                if is_directory and recursive and current_depth < max_depth:
                    node["children"] = _build_nodes(entry, current_depth + 1)
                elif is_directory:
                    node["children"] = None

                nodes.append(node)

            return nodes

        return _build_nodes(resolved, 1)

