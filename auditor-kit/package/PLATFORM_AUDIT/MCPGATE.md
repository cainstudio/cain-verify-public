# mcpgate.online: inspection procedure

**Role (as claimed):** the enforcement point ("MCPGATE ENFORCES"). Model Context Protocol (JSON-RPC 2.0) gateway that requires a single-use, parameter-bound capability token before forwarding a tool call; also a Kubernetes boundary appliance (Helm chart `deploy/helm/mcpgate-boundary`, private repository).

| # | Check | How | Distinguish |
|---|---|---|---|
| 1 | Transport and kit release | `site_probe.py` (the same kit bytes as the other two sites) | |
| 2 | Malformed request handling | `POST /mcp` with `{}` must be refused (4xx) | Edge refusal only |
| 3 | Enforcement semantics | FULL_AUDIT_RUNBOOK §B table: needs an authorised tenant and tokens | Not testable from the package |
| 4 | Bypass | Can the downstream tool server be reached without MCPGate? Needs network topology and an operator interview | This is the decisive question for "non-bypassable" |
| 5 | Installation and configuration | Helm chart and configuration review: needs repository access | |
| 6 | Supported integrations | List what the site says (LangGraph, AutoGen, CrewAI, MCP), and for each record whether you saw it work | Listed ≠ working |
| 7 | Failure modes | What happens when CAIN (the decision service) is unreachable? It must fail closed (no forward). Test on staging | |
