"""
Automated Verification Test Suite (`test_server.py`)

Standard library unittest suite covering nominal paths, boundary conditions,
invalid inputs, and error handlers for action_catalog.py and server.py.
"""

import unittest
from typing import Dict, Any
from action_catalog import ActionCatalog, SearchResult, ExecutionResult
from server import MCPServer, SERVER_NAME, SERVER_VERSION


class TestActionCatalog(unittest.TestCase):

    def setUp(self) -> None:
        self.catalog = ActionCatalog()

    def test_action_catalog_search_nominal(self) -> None:
        result: SearchResult = self.catalog.search_actions("search", limit=5)
        self.assertEqual(result.query, "search")
        self.assertGreaterEqual(len(result.matches), 1)
        self.assertEqual(result.matches[0].id, "search_items")

    def test_action_catalog_search_empty_query(self) -> None:
        with self.assertRaises(ValueError):
            self.catalog.search_actions("", limit=5)

    def test_action_catalog_search_invalid_limit(self) -> None:
        with self.assertRaises(ValueError):
            self.catalog.search_actions("items", limit=100)

    def test_action_catalog_execute_nominal(self) -> None:
        res: ExecutionResult = self.catalog.execute_action("get_item_details", {"item_id": "42"})
        self.assertEqual(res.status, "success")
        self.assertEqual(res.action_id, "get_item_details")
        self.assertIsNotNone(res.data)
        self.assertEqual(res.data["item_id"], "42")

    def test_action_catalog_execute_not_found(self) -> None:
        res: ExecutionResult = self.catalog.execute_action("unknown_action", {})
        self.assertEqual(res.status, "error")
        self.assertIn("NOT_FOUND", res.error_message or "")


class TestMCPServer(unittest.TestCase):

    def setUp(self) -> None:
        self.server = MCPServer()

    def test_mcp_server_status(self) -> None:
        status: Dict[str, Any] = self.server.get_server_status()
        self.assertEqual(status["name"], SERVER_NAME)
        self.assertEqual(status["version"], SERVER_VERSION)
        self.assertEqual(status["status"], "healthy")
        self.assertGreaterEqual(status["registered_actions"], 3)

    def test_mcp_server_search_handler(self) -> None:
        res = self.server.handle_search_actions("item")
        self.assertIn("matches", res)
        self.assertGreaterEqual(len(res["matches"]), 1)

    def test_mcp_server_execute_handler(self) -> None:
        res = self.server.handle_execute_action("search_items", {"query": "test"})
        self.assertEqual(res["status"], "success")
        self.assertIn("data", res)


if __name__ == "__main__":
    unittest.main()
