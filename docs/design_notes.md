# Design decisions, limitations, and next steps

## Design decisions

ResearchPilot targets public-web research because it naturally requires decomposition, external information retrieval, evidence collection, and synthesis without a supplied dataset. The agent separates orchestration (`agent.py`) from tools (`tools.py`) so tools can be replaced or mocked independently. Its visible plan is generated before execution. Every tool invocation and recovery event is recorded in a JSON trace.

Three tools are implemented: live web search, webpage retrieval, and a restricted arithmetic calculator. Search failures are retried, and the `--demo-failure` flag injects one temporary failure to make recovery observable and repeatable. Page-level failures are isolated: an unreadable page is skipped and documented while the rest of the run continues. The final report includes source URLs, extractive key points selected from source text, recurring cross-source terms (labelled as research signals rather than verified consensus), and explicit limitations. An optional OpenAI Responses API call can add a model-assisted synthesis when an API key is configured; the default workflow remains usable without one.

The execution planner is deliberately rule-based so the submission runs without an API key and keeps tool control deterministic. When an OpenAI API key is configured, an optional LLM synthesis step summarizes only the collected evidence and is instructed not to invent facts. The project does not claim to expose hidden model reasoning; it prints an operational plan and tool trace.

## Limitations

Search quality depends on the public search provider and network availability. Some websites block automated requests, require JavaScript, or restrict access. Extracted text is truncated and may omit tables or context. The default synthesis is extractive and presents selected source sentences rather than claiming fully verified conclusions. The optional model-assisted layer may still make mistakes and must be checked against the linked evidence. It does not yet perform semantic deduplication, source credibility scoring, or contradiction detection. The injected failure tests recovery logic but is not a real network outage.

## What I would improve with more time

I would add an optional LLM-based planner and evidence synthesizer with structured JSON outputs, schema validation, and bounded tool permissions. I would add source credibility and recency scoring, duplicate detection, claim-to-source attribution, and contradiction checks. I would also add asynchronous retrieval, caching, richer integration tests with mocked timeouts/HTTP errors, and a small evaluation set of user-generated research goals. Finally, I would add a lightweight web UI for reviewing the plan, approving tool calls, and exporting reports.
