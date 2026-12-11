"""Per-run cancellation and token accounting, shared by everything one run calls.

Context variables carry these through agents and graph nodes without every
signature having to pass them along.
"""

from __future__ import annotations

import asyncio
from collections.abc import Callable, Coroutine
from contextvars import ContextVar
from dataclasses import dataclass
from typing import Any

_POLL_SECONDS = 0.2


class WorkflowCancelled(BaseException):
    """The user cancelled the run.

    Derives from BaseException so that the broad ``except Exception`` fallbacks
    in agents, planner and evaluator cannot swallow it and carry on.
    """


@dataclass
class UsageMeter:
    total_tokens: int = 0


cancel_check: ContextVar[Callable[[], bool] | None] = ContextVar(
    "cancel_check", default=None
)
usage_meter: ContextVar[UsageMeter | None] = ContextVar("usage_meter", default=None)


# receives (what is being done, new text) so the app can show a run as it happens
live_sink: ContextVar[Callable[[str, str], None] | None] = ContextVar(
    "live_sink", default=None
)
# set only while text worth reading is being written
live_label: ContextVar[str | None] = ContextVar("live_label", default=None)


def announce(label: str, stream: bool = False) -> None:
    sink = live_sink.get()
    live_label.set(label if stream else None)
    if sink is not None:
        sink(label, "")


def record_tokens(total_tokens: int) -> None:
    meter = usage_meter.get()
    if meter is not None:
        meter.total_tokens += total_tokens


async def run_cancellable(coro: Coroutine[Any, Any, Any]) -> Any:
    """Await ``coro``, abandoning it as soon as the current run is cancelled."""
    is_cancelled = cancel_check.get()
    if is_cancelled is None:
        return await coro

    task = asyncio.ensure_future(coro)
    while not task.done():
        if is_cancelled():
            task.cancel()
            try:
                await task
            except BaseException:  # the task is being thrown away
                pass
            raise WorkflowCancelled
        await asyncio.wait({task}, timeout=_POLL_SECONDS)
    return task.result()
