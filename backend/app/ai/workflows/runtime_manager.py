"""In-process background workflow runtime manager, HITL control flags, and SSE event bus."""

from __future__ import annotations

import asyncio
import json
import threading
from collections.abc import AsyncIterator, Callable
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any


@dataclass
class WorkflowRunControl:
    """Thread-safe control flags and event stream for a single workflow run."""

    workflow_id: str
    pause_requested: bool = False
    cancel_requested: bool = False
    running: bool = False
    events: list[dict[str, Any]] = field(default_factory=list)
    condition: threading.Condition = field(default_factory=threading.Condition)


class WorkflowRuntimeManager:
    """Manages background workflow execution threads, pause/cancel signals, and SSE streams."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._runs: dict[str, WorkflowRunControl] = {}

    def get_or_create_control(self, workflow_id: str) -> WorkflowRunControl:
        with self._lock:
            ctrl = self._runs.get(workflow_id)
            if ctrl is None:
                ctrl = WorkflowRunControl(workflow_id=workflow_id)
                self._runs[workflow_id] = ctrl
            return ctrl

    def emit(self, workflow_id: str, event_type: str, data: dict[str, Any]) -> None:
        ctrl = self.get_or_create_control(workflow_id)
        entry = {
            "event": event_type,
            "data": {**data, "timestamp": datetime.now(UTC).isoformat()},
        }
        with ctrl.condition:
            ctrl.events.append(entry)
            ctrl.condition.notify_all()

    def request_pause(self, workflow_id: str) -> WorkflowRunControl:
        ctrl = self.get_or_create_control(workflow_id)
        with ctrl.condition:
            ctrl.pause_requested = True
            ctrl.condition.notify_all()
        self.emit(workflow_id, "pause_requested", {"workflow_id": workflow_id})
        return ctrl

    def request_cancel(self, workflow_id: str) -> WorkflowRunControl:
        ctrl = self.get_or_create_control(workflow_id)
        with ctrl.condition:
            ctrl.cancel_requested = True
            ctrl.condition.notify_all()
        self.emit(workflow_id, "cancel_requested", {"workflow_id": workflow_id})
        return ctrl

    def is_running(self, workflow_id: str) -> bool:
        ctrl = self.get_or_create_control(workflow_id)
        with ctrl.condition:
            return ctrl.running

    def start_background(
        self,
        workflow_id: str,
        runner_fn: Callable[[WorkflowRunControl], None],
    ) -> WorkflowRunControl:
        ctrl = self.get_or_create_control(workflow_id)
        with ctrl.condition:
            if ctrl.running:
                return ctrl
            ctrl.pause_requested = False
            ctrl.cancel_requested = False
            ctrl.running = True
            ctrl.events.clear()

        def _worker() -> None:
            try:
                runner_fn(ctrl)
            finally:
                with ctrl.condition:
                    ctrl.running = False
                    ctrl.condition.notify_all()

        threading.Thread(target=_worker, daemon=True).start()
        return ctrl

    async def stream_events(
        self, workflow_id: str, poll_interval: float = 0.25
    ) -> AsyncIterator[str]:
        """Async generator yielding Server-Sent Events (SSE) for a workflow."""
        ctrl = self.get_or_create_control(workflow_id)
        cursor = 0

        while True:
            batch: list[dict[str, Any]] = []
            is_running = False
            with ctrl.condition:
                if cursor < len(ctrl.events):
                    batch = ctrl.events[cursor:]
                    cursor = len(ctrl.events)
                is_running = ctrl.running

            for ev in batch:
                payload = json.dumps(ev["data"])
                yield f"event: {ev['event']}\ndata: {payload}\n\n"
                if ev["event"] == "workflow_finished":
                    return

            if not is_running and cursor >= len(ctrl.events):
                return

            await asyncio.sleep(poll_interval)


_runtime_manager = WorkflowRuntimeManager()


def get_workflow_runtime_manager() -> WorkflowRuntimeManager:
    """Return the process-wide WorkflowRuntimeManager singleton."""
    return _runtime_manager
