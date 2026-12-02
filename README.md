# ResearchPilot — Agentic AI Engineer Intern Assignment

ResearchPilot is a small Python research agent that accepts a natural-language goal, creates a visible plan, orchestrates multiple tools, recovers from an induced failure, and saves a Markdown report plus a JSON execution trace.

## Why this project?

The assignment asks for an agent that can decompose a high-level goal, use at least two tools, self-correct after a failure, and produce a structured result without a provided dataset. ResearchPilot chooses open-web research as its domain. It sources information at run time rather than relying on a bundled dataset.

## Features

- Natural-language goal via command line or interactive prompt.
- Visible seven-step execution plan.
- Three distinct tools:
  1. **Web search** — DuckDuckGo search through `ddgs`.
  2. **Page reader** — HTTP retrieval and text extraction using `requests` and BeautifulSoup.
  3. **Calculator** — safe arithmetic parser using Python's AST (no `eval`).
- Retry logic and a deliberately injectable temporary search failure.
- Evidence-focused Markdown brief with extractive key points, cross-source topic signals, and a JSON trace containing plan, events, sources, calculations, and recovery notes.
- Optional OpenAI Responses API synthesis when `OPENAI_API_KEY` is configured; the project still works without a key.
- Unit tests for arithmetic safety and agent orchestration.

## Requirements

- Python 3.10+
- Internet access for live search and page retrieval
- `pip`

## Setup

```bash
# 1. Create and activate a virtual environment
python -m venv .venv

# Windows PowerShell
.venv\Scripts\Activate.ps1

# macOS / Linux
source .venv/bin/activate

# 2. Install dependencies
pip install -r requirements.txt
```

## Optional AI-assisted synthesis

The default report uses extractive sentence selection and does not require an API key. To enable an additional model-generated synthesis, set an OpenAI API key in the current PowerShell session (do not commit or share the key):

```powershell
$env:OPENAI_API_KEY = "your-api-key"
$env:OPENAI_MODEL = "gpt-4.1-mini"
```

Then run the CLI as usual. If the API call fails, the extractive findings remain in the report.

## Run

```bash
python -m researchpilot.cli "Research recent developments in small language models"
```

To demonstrate recovery from an induced temporary search failure:

```bash
python -m researchpilot.cli "Research recent developments in small language models" --demo-failure
```

The agent intentionally fails the first search call, logs the failure, retries, and continues if the retry succeeds.

To choose a report directory:

```bash
python -m researchpilot.cli "Compare current approaches to retrieval augmented generation" --output artifacts
```

The agent creates:
- `output/research_report_<timestamp>.md`
- `output/run_<timestamp>.json`

## Run tests

```bash
pytest -q
```

Tests use fake search/page-reader responses, so they do not require internet access. The live CLI uses public web search and does require internet access.

## Architecture

See [`docs/architecture.png`](docs/architecture.png) and [`docs/architecture.mmd`](docs/architecture.mmd).

## Example runs

Three illustrative transcripts are included in [`examples/`](examples/). The transcripts use clearly labelled deterministic/mock tool responses so they can be read without internet access. Run the CLI to produce live transcripts from the current web.

## Design notes and limitations

See [`docs/design_notes.md`](docs/design_notes.md).

## Assumptions

- The chosen domain is public-web research.
- Search results and page contents are untrusted external data.
- The arithmetic calculation is a tool-use demonstration, not an inferred statistic.
- No dataset or fixed answer corpus is bundled.
- The planner is rule-based and transparent so the project works without a paid model/API key. The default source summaries are extractive. An optional OpenAI synthesis can be enabled with an environment variable; neither the visible plan nor tool logs are represented as hidden model reasoning.

## Safety and reliability

- The calculator supports only numeric constants and basic arithmetic operators.
- The page reader accepts only HTTP and HTTPS URLs and has a request timeout.
- Tool failures are logged; unreadable pages are skipped rather than crashing the run.
- The agent distinguishes unavailable evidence from source-backed findings.
- Search snippets and extracted page text should be checked against original sources.
