import { McpServer } from "@modelcontextprotocol/sdk/server/mcp.js";
import { z } from "zod";

// ==============================================================================
// 1. Action Catalog Definitions (Pattern B)
// ==============================================================================

interface ActionDefinition {
  id: string;
  description: string;
  parameters_schema: Record<string, any>;
  is_read_only: boolean;
}

const CATALOG: ActionDefinition[] = [
  {
    id: "search_items",
    description: "Search system items by keyword or query string.",
    parameters_schema: {
      type: "object",
      properties: {
        query: { type: "string", description: "Search keywords" },
        limit: { type: "integer", default: 10 },
      },
      required: ["query"],
    },
    is_read_only: true,
  },
  {
    id: "get_item_details",
    description: "Retrieve item details by unique item ID.",
    parameters_schema: {
      type: "object",
      properties: {
        item_id: { type: "string", description: "Unique item identifier" },
      },
      required: ["item_id"],
    },
    is_read_only: true,
  },
  {
    id: "create_item",
    description: "Create a new item in the system repository.",
    parameters_schema: {
      type: "object",
      properties: {
        title: { type: "string", description: "Item title" },
        category: { type: "string", description: "Item category" },
      },
      required: ["title"],
    },
    is_read_only: false,
  },
];

// ==============================================================================
// 2. MCP Server & Tool Initialization
// ==============================================================================

export function createMcpServer() {
  const server = new McpServer(
    {
      name: "simple-mcp-server",
      version: "1.0.0",
    },
    {
      instructions:
        "Prefer search_actions before calling execute_action directly — action IDs and schemas are discoverable.",
    }
  );

  // Tool 1: search_actions
  server.tool(
    "search_actions",
    "Search natural-language intent to return matching action IDs, descriptions, and parameter schemas.",
    {
      query: z.string().describe("Search keywords or natural language intent"),
      limit: z.number().min(1).max(50).default(10).describe("Maximum matches to return"),
    },
    async ({ query, limit }) => {
      const qLower = query.toLowerCase().trim();
      const matches = CATALOG.filter(
        (action) =>
          action.id.toLowerCase().includes(qLower) ||
          action.description.toLowerCase().includes(qLower)
      ).slice(0, limit);

      return {
        content: [
          {
            type: "text",
            text: JSON.stringify({ query, matches }, null, 2),
          },
        ],
      };
    }
  );

  // Tool 2: execute_action
  server.tool(
    "execute_action",
    "Execute an action by ID with a parameters object. Discover IDs and parameter schemas via search_actions first.",
    {
      action_id: z.string().describe("Target action ID from search_actions"),
      params: z.record(z.any()).optional().describe("Parameter values dictionary"),
    },
    async ({ action_id, params = {} }) => {
      const action = CATALOG.find((a) => a.id === action_id);

      if (!action) {
        return {
          isError: true,
          content: [
            {
              type: "text",
              text: JSON.stringify({
                action_id,
                status: "error",
                error_message: `NOT_FOUND: Action '${action_id}' is not registered in catalog.`,
              }),
            },
          ],
        };
      }

      // Handler dispatch
      let data: any = {};
      if (action_id === "search_items") {
        const query = params.query || "";
        data = { results: [`Item matching '${query}' #1`, `Item matching '${query}' #2`] };
      } else if (action_id === "get_item_details") {
        const itemId = params.item_id || "unknown";
        data = { item_id: itemId, name: `Sample Item ${itemId}`, status: "active" };
      } else if (action_id === "create_item") {
        const title = params.title || "Untitled";
        data = { item_id: "item_999", title, created: true };
      }

      return {
        content: [
          {
            type: "text",
            text: JSON.stringify({ action_id, status: "success", data }, null, 2),
          },
        ],
      };
    }
  );

  return server;
}