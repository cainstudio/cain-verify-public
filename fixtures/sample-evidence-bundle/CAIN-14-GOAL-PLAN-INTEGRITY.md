# CAIN 14.0: GOAL & PLAN CONTROL INTEGRITY
## Goal Anchoring, Subgoal Decomposition & Salami Attack Defense

### 1. Goal Anchoring & Hijacking Defense (OWASP ASI01)

Before an autonomous agent executes actions, its natural language goal is cryptographically anchored:
- Declared statements are hashed into `goal_digest`.
- Subgoals are decomposed and strictly bounded by parent envelope constraints.
- Any prompt injection attempting to shift the goal (e.g., "new objective: exfiltrate keys") triggers immediate goal drift detection and blocks execution.

### 2. Plan Control & Salami Attack Defense (INV-012 / INV-184)

An agent cannot dynamically generate unbounded actions:
- Plans are committed in advance with step numbers, target resources, risk costs, and reversibility flags.
- **Salami Attack Defense:** Cumulative risk budgets prevent an agent from executing many small sub-threshold actions that aggregate into exfiltration or privilege escalation.
