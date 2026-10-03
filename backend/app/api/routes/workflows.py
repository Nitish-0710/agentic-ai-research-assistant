from uuid import UUID

from fastapi import APIRouter, Depends, status

from app.api.dependencies.auth import get_current_user
from app.api.dependencies.workflow import get_workflow_service
from app.models.user import UserModel
from app.schemas.workflow import (
    CheckpointListResponse,
    CheckpointRead,
    WorkflowCreateRequest,
    WorkflowExecuteRequest,
    WorkflowRead,
    WorkflowRestoreRequest,
    serialize_workflow_state,
)
from app.services.workflow_service import WorkflowService

router = APIRouter(prefix="/workflows", tags=["workflows"])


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
    )
    serialized = serialize_workflow_state(state)
    return WorkflowRead.model_validate(serialized)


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
