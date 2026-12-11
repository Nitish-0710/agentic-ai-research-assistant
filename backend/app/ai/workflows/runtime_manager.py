"""In-process background workflow runtime manager, HITL control flags, and SSE event bus."""

from __future__ import annotations

import asyncio
import json
import logging
import threading
from collections.abc import AsyncIterator, Callable
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any

logger = logging.getLogger(__name__)

MAX_RETAINED_RUNS = 50


@dataclass
class WorkflowRunControl:
    """Thread-safe control flags and event stream for a single workflow run."""

    workflow_id: str
    pause_requested: bool = False
    cancel_requested: bool = False
    running: bool = False
    events: list[dict[str, Any]] = field(default_factory=list)
    condition: threading.Condition = field(default_factory=threading.Condition)


def _entry(event_type: str, data: dict[str, Any]) -> dict[str, Any]:
    return {
        "event": event_type,
        "data": {**data, "timestamp": datetime.now(UTC).isoformat()},
    }


class WorkflowRuntimeManager:
    """Manages background workflow execution threads, pause/cancel signals, and SSE streams."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._runs: dict[str, WorkflowRunControl] = {}

    def get_or_create_control(self, workflow_id: str) -> WorkflowRunControl:
        with self._lock:
            ctrl = self._runs.get(workflow_id)
            if ctrl is None:
                self._evict_idle()
                ctrl = WorkflowRunControl(workflow_id=workflow_id)
                self._runs[workflow_id] = ctrl
            return ctrl

    def _evict_idle(self) -> None:
        """Drop the oldest finished runs. Caller holds ``self._lock``."""
        excess = len(self._runs) - MAX_RETAINED_RUNS + 1
        if excess <= 0:
            return
        idle = [key for key, ctrl in self._runs.items() if not ctrl.running]
        for key in idle[:excess]:
            del self._runs[key]

    def emit(self, workflow_id: str, event_type: str, data: dict[str, Any]) -> None:
        ctrl = self.get_or_create_control(workflow_id)
        with ctrl.condition:
            ctrl.events.append(_entry(event_type, data))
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

    def claim(self, workflow_id: str) -> WorkflowRunControl | None:
        """Atomically reserve a workflow for one run, or return None if busy.

        Claim before touching persisted state so that two requests cannot both
        write to it. Follow with ``start_claimed`` or ``release``.
        """
        ctrl = self.get_or_create_control(workflow_id)
        with ctrl.condition:
            if ctrl.running:
                return None
            ctrl.pause_requested = False
            ctrl.cancel_requested = False
            ctrl.running = True
            ctrl.events.clear()
        return ctrl

    def release(
        self, ctrl: WorkflowRunControl, final_event: dict[str, Any] | None = None
    ) -> None:
        """Mark a run finished, publishing its last event in the same step.

        A client that sees ``workflow_finished`` may immediately start another
        run, so the run must no longer be marked busy by then.
        """
        with ctrl.condition:
            if final_event is not None:
                ctrl.events.append(_entry("workflow_finished", final_event))
            ctrl.running = False
            ctrl.condition.notify_all()

    def start_claimed(
        self,
        ctrl: WorkflowRunControl,
        runner_fn: Callable[[WorkflowRunControl], dict[str, Any] | None],
    ) -> None:
        def _worker() -> None:
            final_event: dict[str, Any] | None = None
            try:
                final_event = runner_fn(ctrl)
            except BaseException:
                logger.exception("Workflow run %s crashed", ctrl.workflow_id)
                final_event = {"workflow_id": ctrl.workflow_id, "status": "FAILED"}
            finally:
                self.release(ctrl, final_event)

        threading.Thread(target=_worker, daemon=True).start()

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
