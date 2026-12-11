"""Quick questions about a workspace, remembered for the next chat."""

from __future__ import annotations

import logging
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.ai.llm.exceptions import LLMError
from app.ai.orchestrator.dispatch import _run_coroutine
from app.ai.orchestrator.registry import get_default_agent_registry
from app.ai.quick import answer
from app.api.dependencies.auth import get_current_user, verify_workspace_ownership
from app.api.dependencies.workspace import get_workspace_service
from app.api.dependencies.database import get_db
from app.models.user import UserModel
from app.repositories.project_memory_repository import ProjectMemoryRepository
from app.services.workspace_service import WorkspaceService

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/workspaces", tags=["ask"])


class AskRequest(BaseModel):
    question: str = Field(min_length=2, max_length=2000)


class AskResponse(BaseModel):
    answer: str
    sources: list[str] = []


@router.post("/{workspace_id}/ask", response_model=AskResponse)
def ask_workspace(
    workspace_id: UUID,
    payload: AskRequest,
    current_user: UserModel = Depends(get_current_user),
    workspaces: WorkspaceService = Depends(get_workspace_service),
    session: Session = Depends(get_db),
) -> AskResponse:
    workspace = workspaces.get_workspace(workspace_id=workspace_id)
    verify_workspace_ownership(workspace, current_user)

    memory = ProjectMemoryRepository(session)
    earlier = [m.content for m in memory.list_by_workspace(workspace_id, limit=6)][::-1]
    llm = get_default_agent_registry().get("writing_agent").llm_service
    try:
        found = _run_coroutine(
            answer(llm, str(workspace.root_path), payload.question, earlier)
        )
    except LLMError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)
        ) from exc

    memory.create_or_update(
        workspace_id,
        key=f"qa:{uuid4().hex}",
        content=f"Q: {payload.question}\nA: {found['answer'][:600]}",
        category="QUESTION",
    )
    return AskResponse(**found)
