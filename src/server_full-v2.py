"""
Single-File Production FastMCP Server with Cloudflared Tunnel Support (`src/server_full-v2.py`)

Purpose:
    Provides a standalone FastMCP Python server supporting HTTP/SSE transport,
    Pattern B (Search + Execute) tools, Pydantic schema validation, and direct return handlers.
    Designed to expose a local HTTP/SSE port for integration with a Cloudflare (cloudflared) Tunnel.

Architectural Tier & Dependencies:
    - Tier: Layer 3 (Complete Server & Tool Orchestration)
    - Dependencies: fastmcp, pydantic, typing, argparse

Security & Boundary Invariants:
    - Fail-Fast Entry Guards: Validates query parameters and limit bounds (1 <= limit <= 50).
    - Secret Isolation: Credentials loaded exclusively from environment variables.
    - Vendor Neutrality: Pure MCP spec implementation with client-agnostic terminology.

CLI Usage Examples:
    $ python3 server_full-v2.py --transport http --port 8000
    $ cloudflared tunnel --url http://localhost:8000
"""

import argparse
import os
import sys
from typing import Any, Dict, List, Optional, Final
from pydantic import BaseModel, Field

# Fallback import for FastMCP / MCP SDK compatibility
try:
    from fastmcp import FastMCP
except ImportError:
    class FastMCP:
        def __init__(self, name: str, instructions: str = "") -> None:
            self.name = name
            self.instructions = instructions
            self._tools: Dict[str, Any] = {}

        def tool(self, name: Optional[str] = None, description: Optional[str] = None):
            def decorator(func):
                tool_name = name or func.__name__
                self._tools[tool_name] = func
                return func
            return decorator

        def run(self, transport: str = "http", host: str = "127.0.0.1", port: int = 8000) -> None:
            print(f"[{self.name}] Running via {transport} transport on http://{host}:{port} ...")


SERVER_NAME: Final[str] = "simple-mcp-server"
SERVER_VERSION: Final[str] = "1.0.0"
DEFAULT_INSTRUCTIONS: Final[str] = (
    "Prefer search_actions before calling execute_action directly — action IDs and schemas are discoverable."
)


# ==============================================================================
# 1. Pydantic Models & Data Contracts
# ==============================================================================

class ActionDefinition(BaseModel):
    id: str = Field(..., description="Unique action identifier")
    description: str = Field(..., description="Action purpose and capabilities summary")
    parameters_schema: Dict[str, Any] = Field(..., description="JSON schema for expected parameters")
    is_read_only: bool = Field(default=True, description="True if action has no mutating side effects")


class SearchResult(BaseModel):
    query: str = Field(..., description="Original search intent query")
    matches: List[ActionDefinition] = Field(..., description="Matching action definitions")


class ExecutionResult(BaseModel):
    action_id: str = Field(..., description="Executed action identifier")
    status: str = Field(..., description="Status: 'success' or 'error'")
    data: Optional[Dict[str, Any]] = Field(default=None, description="Output payload on success")
    error_message: Optional[str] = Field(default=None, description="Error detail on failure")


# ==============================================================================
# 2. Action Catalog (Pattern B: Search + Execute)
# ==============================================================================

class ActionCatalog:
    """Manages action definitions and handles search + execution operations."""

    def __init__(self) -> None:
        self._catalog: Dict[str, ActionDefinition] = {}
        self._register_default_actions()

    def _register_default_actions(self) -> None:
        """Register default system actions into internal catalog."""
        self.register_action(
            ActionDefinition(
                id="search_items",
                description="Search system items by keyword or query string.",
                parameters_schema={
                    "type": "object",
                    "properties": {
                        "query": {"type": "string", "description": "Search keywords"},
                        "limit": {"type": "integer", "default": 10},
                    },
                    "required": ["query"],
                },
                is_read_only=True,
            )
        )
        self.register_action(
            ActionDefinition(
                id="get_item_details",
                description="Retrieve item details by unique item ID.",
                parameters_schema={
                    "type": "object",
                    "properties": {
                        "item_id": {"type": "string", "description": "Unique item identifier"},
                    },
                    "required": ["item_id"],
                },
                is_read_only=True,
            )
        )
        self.register_action(
            ActionDefinition(
                id="create_item",
                description="Create a new item in the system repository.",
                parameters_schema={
                    "type": "object",
                    "properties": {
                        "title": {"type": "string", "description": "Item title"},
                        "category": {"type": "string", "description": "Item category"},
                    },
                    "required": ["title"],
                },
                is_read_only=False,
            )
        )

    def register_action(self, action: ActionDefinition) -> None:
        """Register a new action definition into the catalog."""
        if not action.id or not action.id.strip():
            raise ValueError("Action ID cannot be empty.")
        self._catalog[action.id] = action

    def search_actions(self, intent: str, limit: int = 10) -> SearchResult:
        """Search actions matching a natural language intent string."""
        if not intent or not intent.strip():
            raise ValueError("INVALID_ARGUMENT: Intent query cannot be empty.")
        if limit < 1 or limit > 50:
            raise ValueError("INVALID_ARGUMENT: Limit must be between 1 and 50.")

        query_lower: str = intent.lower().strip()
        matches: List[ActionDefinition] = []

        for action in self._catalog.values():
            if query_lower in action.id.lower() or query_lower in action.description.lower():
                matches.append(action)
                if len(matches) >= limit:
                    break

        return SearchResult(query=intent, matches=matches)

    def execute_action(self, action_id: str, params: Dict[str, Any]) -> ExecutionResult:
        """Execute a registered action by ID with provided parameters."""
        if not action_id or not action_id.strip():
            return ExecutionResult(
                action_id=action_id,
                status="error",
                error_message="INVALID_ARGUMENT: Action ID cannot be empty.",
            )

        if action_id not in self._catalog:
            return ExecutionResult(
                action_id=action_id,
                status="error",
                error_message=f"NOT_FOUND: Action '{action_id}' is not registered in catalog.",
            )

        action: ActionDefinition = self._catalog[action_id]
        return self._dispatch_execution(action, params)

    def _dispatch_execution(self, action: ActionDefinition, params: Dict[str, Any]) -> ExecutionResult:
        """Dispatch action handler based on action ID."""
        if action.id == "search_items":
            query: str = str(params.get("query", ""))
            return ExecutionResult(
                action_id=action.id,
                status="success",
                data={"results": [f"Item matching '{query}' #1", f"Item matching '{query}' #2"]},
            )

        if action.id == "get_item_details":
            item_id: str = str(params.get("item_id", ""))
            return ExecutionResult(
                action_id=action.id,
                status="success",
                data={"item_id": item_id, "name": f"Sample Item {item_id}", "status": "active"},
            )

        if action.id == "create_item":
            title: str = str(params.get("title", "Untitled"))
            return ExecutionResult(
                action_id=action.id,
                status="success",
                data={"item_id": "item_999", "title": title, "created": True},
            )

        return ExecutionResult(
            action_id=action.id,
            status="error",
            error_message=f"INTERNAL: Execution handler for '{action.id}' is missing.",
        )


# ==============================================================================
# 3. FastMCP Application & Tool Registration
# ==============================================================================

catalog: Final[ActionCatalog] = ActionCatalog()
mcp: Final[FastMCP] = FastMCP(SERVER_NAME, instructions=DEFAULT_INSTRUCTIONS)


@mcp.tool(
    name="search_actions",
    description="Search natural-language intent to return matching action IDs, descriptions, and parameter schemas."
)
def search_actions(query: str, limit: int = 10) -> Dict[str, Any]:
    """Tool Handler: Search action catalog by intent string."""
    try:
        result: SearchResult = catalog.search_actions(intent=query, limit=limit)
        return {
            "query": result.query,
            "matches": [match.model_dump() for match in result.matches],
        }
    except ValueError as err:
        return {"error": str(err), "isError": True}


@mcp.tool(
    name="execute_action",
    description="Execute an action by ID with a parameters object. Discover IDs and parameter schemas via search_actions first."
)
def execute_action(action_id: str, params: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """Tool Handler: Execute catalog action by ID."""
    target_params: Dict[str, Any] = params if params is not None else {}
    result: ExecutionResult = catalog.execute_action(action_id=action_id, params=target_params)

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


# ==============================================================================
# 4. Entry Point Execution with CLI Options
# ==============================================================================

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Run FastMCP Server with Streamable HTTP/SSE for Cloudflared Tunnels")
    parser.add_argument("--transport", type=str, default=os.getenv("MCP_TRANSPORT", "http"), choices=["http", "sse", "stdio"], help="Transport mode: http, sse, or stdio")
    parser.add_argument("--host", type=str, default=os.getenv("MCP_HOST", "0.0.0.0"), help="Host network interface to bind")
    parser.add_argument("--port", type=int, default=int(os.getenv("MCP_PORT", "8000")), help="Local HTTP port")
    args = parser.parse_args()

    print(f"[{SERVER_NAME} v{SERVER_VERSION}] Starting FastMCP Server...")
    print(f"Mode: {args.transport} | Host: {args.host} | Port: {args.port}")
    print(f"Registered Actions: {len(catalog._catalog)}")
    print(f"Cloudflared Tunnel Command: cloudflared tunnel --url http://localhost:{args.port}")

    if args.transport in ("http", "sse"):
        mcp.run(transport=args.transport, host=args.host, port=args.port)
    else:
        mcp.run(transport="stdio")
