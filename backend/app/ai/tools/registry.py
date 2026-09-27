from __future__ import annotations

from app.ai.tools.base import BaseTool
from app.ai.tools.contracts import ToolRequest, ToolResponse
from app.ai.tools.exceptions import ToolNotFoundError, ToolPermissionError


class ToolRegistry:
    """In-memory registry and permission manager for controlled tools per TDD §28.5."""

    def __init__(self) -> None:
        self._tools: dict[str, BaseTool] = {}

    def register(self, tool: BaseTool) -> None:
        """Register a BaseTool instance. Rejects duplicate registrations."""
        if not hasattr(tool, "name") or not tool.name or not tool.name.strip():
            raise ValueError("Tool must define a non-empty 'name' attribute.")

        if tool.name in self._tools:
            raise ValueError(
                f"Tool with name '{tool.name}' is already registered in ToolRegistry."
            )

        self._tools[tool.name] = tool

    def unregister(self, tool_name: str) -> bool:
        """Unregister a tool by name. Returns True if removed, False otherwise."""
        if tool_name in self._tools:
            del self._tools[tool_name]
            return True
        return False

    def get(self, tool_name: str) -> BaseTool | None:
        """Retrieve a registered BaseTool instance by name."""
        return self._tools.get(tool_name)

    def list_tools(self) -> list[BaseTool]:
        """List all registered BaseTool instances."""
        return list(self._tools.values())

    async def execute_tool(
        self,
        request: ToolRequest,
        allowed_tools: list[str] | None = None,
    ) -> ToolResponse:
        """Validate agent permissions and execute a registered tool per TDD §28.4/§28.5."""
        tool = self.get(request.tool_name)
        if tool is None:
            raise ToolNotFoundError(
                f"Tool '{request.tool_name}' is not registered in ToolRegistry."
            )

        if allowed_tools is None or request.tool_name not in allowed_tools:
            raise ToolPermissionError(
                f"Agent '{request.agent_id}' is not authorized to execute tool '{request.tool_name}'"
            )

        return await tool.execute(request)
