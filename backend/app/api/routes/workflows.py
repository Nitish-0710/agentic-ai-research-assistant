from uuid import UUID

from fastapi import APIRouter, Depends, Query, status
from fastapi.responses import StreamingResponse

from app.ai.evidence.ledger import build_ledger
from app.ai.workflows.runtime_manager import get_workflow_runtime_manager
from app.api.dependencies.auth import get_current_user
from app.api.dependencies.workflow import get_workflow_service
from app.models.user import UserModel
from app.schemas.workflow import (
    CheckpointListResponse,
    CheckpointRead,
    WorkflowCreateRequest,
    WorkflowExecuteRequest,
    WorkflowExportResponse,
    WorkflowListResponse,
    WorkflowRead,
    WorkflowRestoreRequest,
    WorkflowResumeRequest,
    WorkflowReviseRequest,
    WorkflowRevisionDecision,
    WorkflowSummary,
    serialize_workflow_state,
)
from app.services.workflow_service import WorkflowService

router = APIRouter(prefix="/workflows", tags=["workflows"])


@router.get("", response_model=WorkflowListResponse)
def list_workflows(
    workspace_id: UUID = Query(...),
    current_user: UserModel = Depends(get_current_user),
    service: WorkflowService = Depends(get_workflow_service),
) -> WorkflowListResponse:
    """List all workflows/chats for a workspace."""
    items = service.list_workflows(current_user=current_user, workspace_id=workspace_id)
    return WorkflowListResponse(
        items=[WorkflowSummary.model_validate(item) for item in items]
    )


@router.post("", response_model=WorkflowRead, status_code=status.HTTP_201_CREATED)
def create_workflow(
    payload: WorkflowCreateRequest,
    current_user: UserModel = Depends(get_current_user),
    service: WorkflowService = Depends(get_workflow_service),
) -> WorkflowRead:
    """Create a new research workflow within a workspace owned by the authenticated user per Phase 11.3 §3."""
    state = service.create_workflow(
        current_user=current_user,
        workspace_id=payload.workspace_id,
        goal=payload.goal,
        success_criteria=payload.success_criteria,
    )
    serialized = serialize_workflow_state(state)
    return WorkflowRead.model_validate(serialized)


@router.post("/{workflow_id}/execute", response_model=WorkflowRead)
def execute_workflow(
    workflow_id: UUID,
    payload: WorkflowExecuteRequest = WorkflowExecuteRequest(),
    current_user: UserModel = Depends(get_current_user),
    service: WorkflowService = Depends(get_workflow_service),
) -> WorkflowRead:
    """Execute workflow using the existing WorkflowExecutionEngine & LangGraph runtime per Phase 11.3 §4."""
    state = service.execute_workflow(
        current_user=current_user,
        workflow_id=workflow_id,
        max_iterations=payload.max_iterations,
        background=payload.background,
    )
    serialized = serialize_workflow_state(state)
    return WorkflowRead.model_validate(serialized)


@router.post("/{workflow_id}/pause", response_model=WorkflowRead)
def pause_workflow(
    workflow_id: UUID,
    current_user: UserModel = Depends(get_current_user),
    service: WorkflowService = Depends(get_workflow_service),
) -> WorkflowRead:
    """Pause a running workflow at the next safe iteration boundary."""
    state = service.pause_workflow(current_user=current_user, workflow_id=workflow_id)
    return WorkflowRead.model_validate(serialize_workflow_state(state))


@router.post("/{workflow_id}/resume", response_model=WorkflowRead)
def resume_workflow(
    workflow_id: UUID,
    payload: WorkflowResumeRequest = WorkflowResumeRequest(),
    current_user: UserModel = Depends(get_current_user),
    service: WorkflowService = Depends(get_workflow_service),
) -> WorkflowRead:
    """Resume a paused or WAITING_FOR_USER workflow."""
    state = service.resume_workflow(
        current_user=current_user,
        workflow_id=workflow_id,
        approved=payload.approved,
        user_input=payload.user_input,
        max_iterations=payload.max_iterations,
        background=payload.background,
    )
    return WorkflowRead.model_validate(serialize_workflow_state(state))


@router.post("/{workflow_id}/cancel", response_model=WorkflowRead)
def cancel_workflow(
    workflow_id: UUID,
    current_user: UserModel = Depends(get_current_user),
    service: WorkflowService = Depends(get_workflow_service),
) -> WorkflowRead:
    """Cancel an active or paused workflow."""
    state = service.cancel_workflow(current_user=current_user, workflow_id=workflow_id)
    return WorkflowRead.model_validate(serialize_workflow_state(state))


@router.post("/{workflow_id}/revise", response_model=WorkflowRead)
def revise_workflow(
    workflow_id: UUID,
    payload: WorkflowReviseRequest,
    current_user: UserModel = Depends(get_current_user),
    service: WorkflowService = Depends(get_workflow_service),
) -> WorkflowRead:
    """Propose a change to the draft from a follow-up message."""
    state = service.revise_workflow(current_user, workflow_id, payload.instruction)
    return WorkflowRead.model_validate(serialize_workflow_state(state))


@router.post("/{workflow_id}/revision", response_model=WorkflowRead)
def resolve_revision(
    workflow_id: UUID,
    payload: WorkflowRevisionDecision,
    current_user: UserModel = Depends(get_current_user),
    service: WorkflowService = Depends(get_workflow_service),
) -> WorkflowRead:
    """Accept or discard the proposed change."""
    state = service.resolve_revision(current_user, workflow_id, payload.accept)
    return WorkflowRead.model_validate(serialize_workflow_state(state))


@router.post("/{workflow_id}/export", response_model=WorkflowExportResponse)
def export_workflow(
    workflow_id: UUID,
    current_user: UserModel = Depends(get_current_user),
    service: WorkflowService = Depends(get_workflow_service),
) -> WorkflowExportResponse:
    """Save the latest draft as .tex, .bib and .docx in the workspace."""
    files = service.export_workflow(current_user=current_user, workflow_id=workflow_id)
    return WorkflowExportResponse(files=files)


@router.post("/{workflow_id}/draft-file", response_model=WorkflowRead)
def save_draft_file(
    workflow_id: UUID,
    current_user: UserModel = Depends(get_current_user),
    service: WorkflowService = Depends(get_workflow_service),
) -> WorkflowRead:
    """Save the draft as a Markdown file in the workspace, at the owner's request."""
    state = service.save_draft_file(current_user=current_user, workflow_id=workflow_id)
    return WorkflowRead.model_validate(serialize_workflow_state(state))


@router.get("/{workflow_id}/events")
async def stream_workflow_events(
    workflow_id: UUID,
    current_user: UserModel = Depends(get_current_user),
    service: WorkflowService = Depends(get_workflow_service),
) -> StreamingResponse:
    """Stream real-time Server-Sent Events (SSE) for a workflow execution."""
    service.get_workflow(current_user=current_user, workflow_id=workflow_id)
    runtime_mgr = get_workflow_runtime_manager()
    return StreamingResponse(
        runtime_mgr.stream_events(str(workflow_id)),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
        },
    )


@router.get("/{workflow_id}/sources")
def list_sources(
    workflow_id: UUID,
    current_user: UserModel = Depends(get_current_user),
    service: WorkflowService = Depends(get_workflow_service),
) -> list[dict]:
    """Everything the draft may cite, so the owner can read behind a marker."""
    state = service.get_workflow(current_user, workflow_id)
    return [
        {
            "id": entry["id"],
            "label": entry["label"],
            "text": entry["text"],
            "url": (entry.get("paper") or {}).get("url"),
        }
        for entry in build_ledger(state.get("agent_results", []))
    ]


@router.get("/{workflow_id}", response_model=WorkflowRead)
def get_workflow(
    workflow_id: UUID,
    current_user: UserModel = Depends(get_current_user),
    service: WorkflowService = Depends(get_workflow_service),
) -> WorkflowRead:
    """Retrieve details and status of a workflow with workspace ownership authorization per Phase 11.3 §5."""
    state = service.get_workflow(
        current_user=current_user,
        workflow_id=workflow_id,
    )
    serialized = serialize_workflow_state(state)
    return WorkflowRead.model_validate(serialized)


@router.delete("/{workflow_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_workflow(
    workflow_id: UUID,
    current_user: UserModel = Depends(get_current_user),
    service: WorkflowService = Depends(get_workflow_service),
) -> None:
    """Delete a workflow/chat permanently."""
    service.delete_workflow(current_user=current_user, workflow_id=workflow_id)


@router.get("/{workflow_id}/checkpoints", response_model=CheckpointListResponse)
def list_checkpoints(
    workflow_id: UUID,
    current_user: UserModel = Depends(get_current_user),
    service: WorkflowService = Depends(get_workflow_service),
) -> CheckpointListResponse:
    """List all checkpoint records for a workflow per Phase 11.3 §6."""
    cps = service.list_checkpoints(
        current_user=current_user,
        workflow_id=workflow_id,
    )
    items: list[CheckpointRead] = []
    for cp in cps:
        snapshot_dict = (
            serialize_workflow_state(cp.state_snapshot)
            if cp.state_snapshot
            else None
        )
        items.append(
            CheckpointRead(
                id=str(cp.id),
                workflow_id=str(cp.workflow_id),
                iteration=cp.iteration,
                status=cp.status,
                created_at=cp.created_at,
                state_snapshot=snapshot_dict,
            )
        )
    return CheckpointListResponse(items=items)


@router.get("/{workflow_id}/checkpoints/latest", response_model=CheckpointRead)
def get_latest_checkpoint(
    workflow_id: UUID,
    current_user: UserModel = Depends(get_current_user),
    service: WorkflowService = Depends(get_workflow_service),
) -> CheckpointRead:
    """Retrieve latest checkpoint for a workflow per Phase 11.3 §6."""
    cp = service.get_checkpoint(
        current_user=current_user,
        workflow_id=workflow_id,
    )
    snapshot_dict = (
        serialize_workflow_state(cp.state_snapshot)
        if cp.state_snapshot
        else None
    )
    return CheckpointRead(
        id=str(cp.id),
        workflow_id=str(cp.workflow_id),
        iteration=cp.iteration,
        status=cp.status,
        created_at=cp.created_at,
        state_snapshot=snapshot_dict,
    )


@router.get("/{workflow_id}/checkpoints/{iteration}", response_model=CheckpointRead)
def get_checkpoint_by_iteration(
    workflow_id: UUID,
    iteration: int,
    current_user: UserModel = Depends(get_current_user),
    service: WorkflowService = Depends(get_workflow_service),
) -> CheckpointRead:
    """Retrieve a specific iteration checkpoint for a workflow per Phase 11.3 §6."""
    cp = service.get_checkpoint(
        current_user=current_user,
        workflow_id=workflow_id,
        iteration=iteration,
    )
    snapshot_dict = (
        serialize_workflow_state(cp.state_snapshot)
        if cp.state_snapshot
        else None
    )
    return CheckpointRead(
        id=str(cp.id),
        workflow_id=str(cp.workflow_id),
        iteration=cp.iteration,
        status=cp.status,
        created_at=cp.created_at,
        state_snapshot=snapshot_dict,
    )


@router.post("/{workflow_id}/restore", response_model=WorkflowRead)
def restore_workflow_checkpoint(
    workflow_id: UUID,
    payload: WorkflowRestoreRequest = WorkflowRestoreRequest(),
    current_user: UserModel = Depends(get_current_user),
    service: WorkflowService = Depends(get_workflow_service),
) -> WorkflowRead:
    """Restore workflow state from a checkpoint per Phase 11.3 §6."""
    state = service.restore_from_checkpoint(
        current_user=current_user,
        workflow_id=workflow_id,
        iteration=payload.iteration,
    )
    serialized = serialize_workflow_state(state)
    return WorkflowRead.model_validate(serialized)
