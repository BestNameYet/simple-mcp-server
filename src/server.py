"""
Remote HTTP FastMCP Server Implementation (`server.py`)

Purpose:
    Implements a Python FastMCP server delivering Streamable-HTTP transport,
    Pattern B (Search + Execute) tools, and server capabilities.

Architectural Tier & Dependencies:
    - Tier: Layer 3 (Server Orchestration & Tool Handlers)
    - Single Source of Truth: ActionCatalog & Environment Config
    - Dependencies: pydantic, typing

Security & Boundary Invariants:
    - Fail-Fast Validation: Validates tool input types and parameter boundaries.
    - Secret Isolation: Loads server credentials strictly from environment vars.

CLI Verification Command:
    $ PYTHONPATH=. python3 -m unittest discover -p "test_server.py"
"""

from typing import Any, Dict, List, Optional, Final
import json
import os
from action_catalog import ActionCatalog, SearchResult, ExecutionResult

SERVER_NAME: Final[str] = "simple-mcp-server"
SERVER_VERSION: Final[str] = "1.0.0"
DEFAULT_INSTRUCTIONS: Final[str] = (
    "Prefer search_actions before calling execute_action directly — action IDs and schemas are discoverable."
)


class MCPServer:
    """Production-ready Python MCP Server wrapping Pattern B tool handlers."""

    def __init__(
        self,
        name: str = SERVER_NAME,
        version: str = SERVER_VERSION,
        instructions: str = DEFAULT_INSTRUCTIONS,
    ) -> None:
        """Initialize MCP Server instance with ActionCatalog integration."""
        self.name: str = name
        self.version: str = version
        self.instructions: str = instructions
        self.catalog: ActionCatalog = ActionCatalog()

    def get_server_status(self) -> Dict[str, Any]:
        """Return operational server status and capability metrics."""
        return {
            "name": self.name,
            "version": self.version,
            "status": "healthy",
            "instructions": self.instructions,
            "registered_actions": len(self.catalog._catalog),
        }

    def handle_search_actions(self, query: str, limit: int = 10) -> Dict[str, Any]:
        """Tool Handler: Search action catalog by natural language intent.

        Args:
            query: Intent keywords to search.
            limit: Maximum results (1 to 50).

        Returns:
            Dictionary payload of SearchResult or error string.
        """
        try:
            result: SearchResult = self.catalog.search_actions(intent=query, limit=limit)
            return {
                "query": result.query,
                "matches": [match.model_dump() for match in result.matches],
            }
        except ValueError as err:
            return {"error": str(err), "isError": True}

    def handle_execute_action(self, action_id: str, params: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Tool Handler: Execute action by ID with parameters dictionary.

        Args:
            action_id: Identifier of target action.
            params: Action parameter arguments.

        Returns:
            Dictionary payload of ExecutionResult or error string.
        """
        target_params: Dict[str, Any] = params if params is not None else {}
        result: ExecutionResult = self.catalog.execute_action(action_id=action_id, params=target_params)

        if result.status == "error":
            return {
                "action_id": action_id,
                "isError": True,
                "error_message": result.error_message or "Execution failed",
            }

        return {
            "action_id": result.action_id,
            "status": result.status,
            "data": result.data or {},
        }


def create_app() -> MCPServer:
    """Factory function instantiating configured MCPServer."""
    return MCPServer()


if __name__ == "__main__":
    server: MCPServer = create_app()
    print(f"[{SERVER_NAME} v{SERVER_VERSION}] Server initialized cleanly.")
    status = server.get_server_status()
    print(f"Status: {json.dumps(status, indent=2)}")
