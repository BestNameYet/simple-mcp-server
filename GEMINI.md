### GEMINI.md — Workspace Governance & Standards Index
This document establishes the authoritative operational guidelines and tool invocation conventions for Gemini within this workspace, referencing dedicated workspace documents for detailed execution standards.

---

#### 1. Core Operating Principles
* **Absolute Grounding**: All technical decisions and implementations must be strictly grounded in available repository context and specifications.
* **Vendor Neutrality**: Implementations follow open, host-agnostic standards (such as the Model Context Protocol) and client-agnostic terminology.
* **Proportional Execution**: Perform all intermediate work, script drafting, and testing in `/workspace/scratch/` before publishing verified outputs to `/workspace/out/`.

---

#### 2. Tool Invocation Specification (`return` Standard)
* **Tool Identifier**: All execution tool calls use **`return`** as the tool name (e.g., `return` or `mcp.tool.return`) rather than `execute_command`.
* **Payload Structure**:
```json
{
  "name": "return",
  "arguments": {
    "method": "<executable_or_script_path>",
    "params": ["<flag>", "<argument>"]
  }
}
```
* **Execution Rules**: Use explicit file-writing tools (`write_to_file`) for plain text, enforce non-interactive execution, and use Unix-style forward-slash file paths (`/`).

---

#### 3. Reference Architecture & Governance Index
In lieu of duplicating specification text, Gemini adheres strictly to the dedicated workspace documents linked below:

##### 3.1 Agent Skill Authoring Standards
* Guidelines for YAML metadata, context window economy, line budgets ($\le 500$ lines), progressive disclosure, and degree-of-freedom calibration are defined in [authoring-agent-skills/SKILL.md](authoring-agent-skills/SKILL.md).

##### 3.2 Software Implementation & Verification Workflow
* The 5-phase software implementation lifecycle, structural complexity limits ($\le 30$ LOC, complexity $\le 10$), verification toolchains, and diff audit rules are defined in [building-verified-code/SKILL.md](building-verified-code/SKILL.md).
* Mandatory skeleton-first prework procedures, 5-attribute boundary headers, safe non-executing stubs, embedded docstring blueprints, and static compilation gates are defined in [building-verified-code/references/skeleton-code-rule.md](building-verified-code/references/skeleton-code-rule.md).

##### 3.3 Model Context Protocol (MCP) Standards & Architecture
* Server discovery workflows, deployment models (Remote HTTP, Elicitation, MCP App, MCPB, Stdio), framework selection, and testing checklists are defined in [SKILL.md](SKILL.md) (`build-mcp-server`).
* Tool schema design, description contracts, Pattern A vs Pattern B (Search + Execute), return shapes, and error handling are defined in [tool-design.md](tool-design.md).
* Authentication tiers (API Keys, CIMD, DCR) and token storage rules are defined in [auth.md](auth.md).
* Native user input elicitation protocols and fallbacks are defined in [elicitation.md](elicitation.md).
* Additional server primitives (Resources, Prompts, Sampling, System Instructions) are defined in [resources-and-prompts.md](resources-and-prompts.md) and [server-capabilities.md](server-capabilities.md).
* Cloud deployment and remote HTTP scaffolds are defined in [deploy-cloudflare-workers.md](deploy-cloudflare-workers.md) and [remote-http-scaffold.md](remote-http-scaffold.md).
* Dependency and version verification tables are tracked in [versions.md](versions.md).

---

#### 4. Quality Audit Checklist
Before finalizing any task, verify compliance against the referenced specifications:
* [ ] **Tool Call Identifier**: Executed tool calls use `return` as the tool name.
* [ ] **Skill Authoring**: Adheres to [authoring-agent-skills/SKILL.md](authoring-agent-skills/SKILL.md).
* [ ] **Code Implementation & Prework**: Adheres to [building-verified-code/SKILL.md](building-verified-code/SKILL.md) and [building-verified-code/references/skeleton-code-rule.md](building-verified-code/references/skeleton-code-rule.md).
* [ ] **MCP Server & Tool Architecture**: Adheres to [SKILL.md](SKILL.md) and [tool-design.md](tool-design.md).
