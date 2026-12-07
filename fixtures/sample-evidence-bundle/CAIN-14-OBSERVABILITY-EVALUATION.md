# CAIN 14.0: OBSERVABILITY & REPRODUCIBLE EVALUATION
## OpenTelemetry GenAI Conventions, Agent Evidence Graph & Benchmark Harness

### 1. OpenTelemetry Semantic Conventions for GenAI

CAIN 14.0 implements the OpenTelemetry GenAI (`gen_ai.*`) standards released in September 2026:
- Standardized spans: `gen_ai.system`, `gen_ai.agent.name`, `gen_ai.request.model`, `gen_ai.usage.input_tokens`.
- Span links correlate tool executions directly with committed plan steps and causal trajectories.

### 2. Reproducible Benchmark Harness

Standardized evaluations execute in reproducible container environments with locked seeds:
- Supported benchmarks: OSWorld 2.0, AgentPRM, StepJack.
- Generates cryptographically signed `AgentEvaluationScorecard` certifying task success, safety policy adherence, and zero critical violations.
