from collections.abc import Callable
from pathlib import Path
from typing import Any


class FileWatcherFoundation:
    """Minimal file watcher foundation per TDD §41.

    Maintains root path and running state. Actual OS file watching,
    event queues, ingestion, parsing, and indexing are intentionally deferred.
    """

    def __init__(
        self,
        root_path: str | Path,
        event_handler: Callable[[str, str], Any] | None = None,
    ) -> None:
        self._root_path = Path(root_path).resolve()
        self._is_running = False
        self._event_handler = event_handler

    @property
    def root_path(self) -> Path:
        """The monitored root path."""
        return self._root_path

    @property
    def is_running(self) -> bool:
        """Whether the watcher is currently running."""
        return self._is_running

    def register_handler(self, handler: Callable[[str, str], Any]) -> None:
        """Register a handler callback for file change events."""
        self._event_handler = handler

    def dispatch_event(self, event_type: str, relative_path: str) -> Any:
        """Dispatch a file watcher event to the registered handler if running."""
        if self._is_running and self._event_handler is not None:
            return self._event_handler(event_type, relative_path)
        return None

    def start(self) -> None:
        """Start file monitoring foundation."""
        self._is_running = True

    def stop(self) -> None:
        """Stop file monitoring foundation."""
        self._is_running = False

