from pathlib import Path


class FileWatcherFoundation:
    """Minimal file watcher foundation per TDD §41.

    Maintains root path and running state. Actual OS file watching,
    event queues, ingestion, parsing, and indexing are intentionally deferred.
    """

    def __init__(self, root_path: str | Path) -> None:
        self._root_path = Path(root_path).resolve()
        self._is_running = False

    @property
    def root_path(self) -> Path:
        """The monitored root path."""
        return self._root_path

    @property
    def is_running(self) -> bool:
        """Whether the watcher is currently running."""
        return self._is_running

    def start(self) -> None:
        """Start file monitoring foundation."""
        self._is_running = True

    def stop(self) -> None:
        """Stop file monitoring foundation."""
        self._is_running = False
