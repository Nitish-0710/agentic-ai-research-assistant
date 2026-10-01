from __future__ import annotations

import time
from collections import OrderedDict
from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from app.platform.context_manager.contracts import ContextPackage, ContextRequest


@dataclass
class CacheEntry:
    package: ContextPackage
    workspace_id: str
    created_at: float
    file_paths: set[str]


class ContextCache:
    """In-memory context cache with TTL expiration and bounded capacity

    per TDD §48 and §50.7.
    """

    def __init__(self, default_ttl: float = 300.0, max_entries: int = 256) -> None:
        self.default_ttl = default_ttl
        self.max_entries = max_entries
        self._entries: OrderedDict[tuple, CacheEntry] = OrderedDict()

    def _make_key(self, request: ContextRequest) -> tuple:
        return (
            request.workspace_id,
            request.task_id,
            request.query,
            tuple(sorted(request.required_sources)),
            request.max_results,
            request.conversation_id,
        )

    def get(self, request: ContextRequest) -> ContextPackage | None:
        key = self._make_key(request)
        entry = self._entries.get(key)
        if entry is None:
            return None

        # Check TTL expiration
        if time.monotonic() - entry.created_at > self.default_ttl:
            del self._entries[key]
            return None

        # Move to end for LRU behavior
        self._entries.move_to_end(key)
        return entry.package

    def put(
        self,
        request: ContextRequest,
        package: ContextPackage,
        file_paths: set[str] | None = None,
    ) -> None:
        key = self._make_key(request)
        now = time.monotonic()

        # Evict oldest if capacity reached and key is new
        if key not in self._entries and len(self._entries) >= self.max_entries:
            self._entries.popitem(last=False)

        self._entries[key] = CacheEntry(
            package=package,
            workspace_id=request.workspace_id,
            created_at=now,
            file_paths=file_paths or set(),
        )
        self._entries.move_to_end(key)

    def invalidate_workspace(self, workspace_id: str) -> int:
        keys_to_remove = [
            k for k, v in self._entries.items() if v.workspace_id == workspace_id
        ]
        for k in keys_to_remove:
            del self._entries[k]
        return len(keys_to_remove)

    def invalidate_file(self, workspace_id: str, file_path: str) -> int:
        keys_to_remove = [
            k
            for k, v in self._entries.items()
            if v.workspace_id == workspace_id
            and (not v.file_paths or file_path in v.file_paths)
        ]
        for k in keys_to_remove:
            del self._entries[k]
        return len(keys_to_remove)

    def clear(self) -> None:
        self._entries.clear()

    @property
    def entry_count(self) -> int:
        return len(self._entries)
