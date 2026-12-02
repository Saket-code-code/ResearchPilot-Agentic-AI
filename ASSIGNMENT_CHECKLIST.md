# Assignment coverage checklist

| Assignment requirement | ResearchPilot implementation |
|---|---|
| Natural-language goal input | `researchpilot/cli.py` |
| Visible planning trace | `ResearchAgent.create_plan()` and `[PLAN]` console output |
| At least two distinct tools | Web search, page reader, safe calculator |
| Self-correction / induced failure | `--demo-failure`, retry loop, page-level skip-and-continue |
| Structured final result | Markdown report and JSON trace |
| Source code + README | Project root and `researchpilot/` |
| Architecture diagram | `docs/architecture.png` and `.mmd` |
| 2–3 sample transcripts | Three illustrative transcripts in `examples/` |
| One-page write-up | `docs/design_notes.md` |
