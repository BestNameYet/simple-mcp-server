"""
Action Catalog & Tool Handler (`action_catalog.py`)

Purpose:
    Implements Pattern B (Search + Execute) action catalog for wrapping upstream API operations.

Architectural Tier & Dependencies:
    - Tier: Layer 2 (Action Catalog & Tool Integration)
    - Single Source of Truth: In-Memory Action Catalog Specifications
    - Dependencies: pydantic, typing

Security & Boundary Invariants:
    - Fail-Fast Entry Guards: Validates non-empty queries and parameter bounds.
    - Read/Write Isolation: Explicitly marks read-only vs mutating actions.

CLI Verification Command:
    $ PYTHONPATH=. python3 -m unittest discover -p "test_server.py"
"""

from typing import Any, Dict, List, Optional, Final
from pydantic import BaseModel, Field


class ActionDefinition(BaseModel):
    id: str = Field(..., description="Unique action identifier")
    description: str = Field(..., description="Action purpose and operational summary")
    parameters_schema: Dict[str, Any] = Field(..., description="JSON schema for expected parameters")
    is_read_only: bool = Field(default=True, description="Indicates if action has no mutating side effects")


class SearchResult(BaseModel):
    query: str = Field(..., description="Original search query string")
    matches: List[ActionDefinition] = Field(..., description="Matching action definitions")


class ExecutionResult(BaseModel):
    action_id: str = Field(..., description="Executed action identifier")
    status: str = Field(..., description="Execution status: 'success' or 'error'")
    data: Optional[Dict[str, Any]] = Field(default=None, description="Output payload on success")
    error_message: Optional[str] = Field(default=None, description="Error detail on failure")


class ActionCatalog:
    """Manages action definitions and handles search + execution operations."""

    def __init__(self) -> None:
        """Initialize action catalog with baseline registered actions."""
        self._catalog: Dict[str, ActionDefinition] = {}
        self._register_default_actions()

    def _register_default_actions(self) -> None:
        """Register default system actions into internal store."""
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
        """Search actions matching a natural language intent string.

        Args:
            intent: Query string to match against action IDs and descriptions.
            limit: Maximum number of matches to return (1 <= limit <= 50).

        Returns:
            SearchResult payload containing query and list of matching actions.

        Raises:
            ValueError: If intent is empty or limit is out of range.
        """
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
        """Execute a registered action by ID with provided parameters.

        Args:
            action_id: Unique action identifier.
            params: Parameters dictionary corresponding to action schema.

        Returns:
            ExecutionResult containing execution status and output or error.
        """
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
