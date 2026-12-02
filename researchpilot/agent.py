from __future__ import annotations

import json
import re
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable

from .tools import SearchTool, PageReaderTool, CalculatorTool, ToolResult


@dataclass
class AgentConfig:
    max_search_results: int = 5
    max_pages_to_read: int = 3
    retry_attempts: int = 2
    retry_delay_seconds: float = 0.5
    inject_demo_failure: bool = False
    output_dir: str = "output"


@dataclass
class RunState:
    goal: str
    plan: list[str] = field(default_factory=list)
    events: list[dict] = field(default_factory=list)
    sources: list[dict] = field(default_factory=list)
    calculations: list[dict] = field(default_factory=list)
    recovery_notes: list[str] = field(default_factory=list)


class ResearchAgent:
    """Plan -> execute tools -> validate -> recover -> report."""

    def __init__(self, config: AgentConfig | None = None,
                 search_tool=None, page_tool=None, calculator=None):
        self.config = config or AgentConfig()
        self.search_tool = search_tool or SearchTool()
        self.page_tool = page_tool or PageReaderTool()
        self.calculator = calculator or CalculatorTool()
        self._failure_used = False

    def _log(self, state: RunState, kind: str, message: str, **details):
        event = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "type": kind,
            "message": message,
            **details,
        }
        state.events.append(event)
        print(f"[{kind.upper()}] {message}")

    def create_plan(self, goal: str) -> list[str]:
        # A transparent, deterministic planner keeps the demo runnable without API keys.
        topic = goal.strip()
        return [
            f"Interpret the goal and identify the research topic: {topic}",
            "Search the live web for relevant, recent public sources.",
            "Validate search results and select up to three useful pages.",
            "Read selected pages and extract concise evidence.",
            "Use the calculator for a simple quantitative check where applicable.",
            "Synthesize findings, cite source URLs, and disclose limitations.",
            "Save a structured Markdown report and JSON execution trace.",
        ]

    def _search_with_recovery(self, state: RunState, query: str) -> ToolResult:
        for attempt in range(1, self.config.retry_attempts + 1):
            self._log(state, "tool", f"web_search attempt {attempt}", query=query)
            if self.config.inject_demo_failure and not self._failure_used:
                self._failure_used = True
                result = ToolResult(False, "web_search", error="InjectedDemoError: simulated temporary timeout")
            else:
                result = self.search_tool.search(query, self.config.max_search_results)
            if result.ok:
                return result
            self._log(state, "warning", f"Search failed: {result.error}", attempt=attempt)
            if attempt < self.config.retry_attempts:
                state.recovery_notes.append(
                    f"Search attempt {attempt} failed ({result.error}); retried with the same query."
                )
                time.sleep(self.config.retry_delay_seconds)
        return result

    def run(self, goal: str) -> dict:
        if not goal or not goal.strip():
            raise ValueError("Please provide a non-empty research goal.")
        state = RunState(goal=goal.strip())
        state.plan = self.create_plan(state.goal)
        self._log(state, "plan", "Execution plan created.")
        for index, step in enumerate(state.plan, 1):
            print(f"  {index}. {step}")

        query = state.goal
        search_result = self._search_with_recovery(state, query)
        if not search_result.ok:
            self._log(state, "error", "Search could not be recovered; producing a failure-aware report.")
            state.recovery_notes.append(f"Search remained unavailable: {search_result.error}")
            results = []
        else:
            results = search_result.data

        selected = results[: self.config.max_pages_to_read]
        for item in selected:
            url = item.get("url", "")
            if not url:
                continue
            self._log(state, "tool", "page_reader invoked", url=url)
            page = self.page_tool.fetch(url)
            if page.ok:
                state.sources.append({
                    "title": item.get("title", ""),
                    "url": url,
                    "snippet": item.get("snippet", ""),
                    "extracted_text": page.data["text"][:1800],
                })
            else:
                self._log(state, "warning", f"Could not read {url}: {page.error}")
                state.recovery_notes.append(f"Skipped unreadable page {url}: {page.error}")

        # A deterministic arithmetic sanity check demonstrates a separate tool.
        calc = self.calculator.calculate("3 * 7")
        self._log(state, "tool", "calculator invoked", expression="3 * 7")
        if calc.ok:
            state.calculations.append(calc.data)

        report = self._build_report(state)
        output_dir = Path(self.config.output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        md_path = output_dir / f"research_report_{stamp}.md"
        json_path = output_dir / f"run_{stamp}.json"
        md_path.write_text(report, encoding="utf-8")
        payload = {
            "goal": state.goal,
            "plan": state.plan,
            "sources": state.sources,
            "calculations": state.calculations,
            "recovery_notes": state.recovery_notes,
            "events": state.events,
            "report_path": str(md_path),
        }
        json_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
        self._log(state, "done", f"Saved report to {md_path} and trace to {json_path}")
        payload["json_path"] = str(json_path)
        payload["markdown_report"] = report
        return payload

    @staticmethod
    def _sentences(text: str) -> list[str]:
        """Split extracted page text into readable candidate evidence sentences."""
        cleaned = re.sub(r"\s+", " ", text or "").strip()
        parts = re.split(r"(?<=[.!?])\s+(?=[A-Z0-9])", cleaned)
        boilerplate = (
            "skip to main content", "cookie policy", "privacy policy", "terms of use",
            "sign up", "subscribe", "advertisement", "all rights reserved",
            "enable javascript", "browser version", "menu home"
        )
        output = []
        for part in parts:
            sentence = part.strip(" -|\t")
            lowered = sentence.lower()
            if len(sentence) < 45 or len(sentence) > 420:
                continue
            if any(term in lowered for term in boilerplate):
                continue
            if len(re.findall(r"[A-Za-z]", sentence)) < 25:
                continue
            output.append(sentence)
        return output

    def _summarize_source(self, source: dict, goal: str, limit: int = 3) -> list[str]:
        """Extract relevant sentences; this is extractive, not generated fact creation."""
        text = f"{source.get('snippet', '')}. {source.get('extracted_text', '')}"
        sentences = self._sentences(text)
        if not sentences:
            return [source.get("snippet", "No concise extractable text was available.")[:350]]

        stop_words = {
            "about", "after", "again", "also", "among", "been", "being", "could", "from",
            "have", "into", "more", "most", "other", "over", "such", "than", "that",
            "their", "there", "these", "they", "this", "those", "through", "under",
            "using", "were", "what", "when", "where", "which", "while", "with", "would",
            "your", "research", "recent", "developments", "generative", "artificial", "intelligence"
        }
        terms = {w.lower() for w in re.findall(r"[A-Za-z][A-Za-z0-9-]{2,}", goal)} - stop_words
        scored = []
        for index, sentence in enumerate(sentences):
            words = {w.lower() for w in re.findall(r"[A-Za-z][A-Za-z0-9-]{2,}", sentence)}
            relevance = len(words & terms)
            # Prefer informative sentences, but retain original order for stable reading.
            score = relevance * 3 + min(len(sentence) / 120, 2)
            scored.append((score, index, sentence))
        chosen = sorted(sorted(scored, reverse=True)[:limit], key=lambda item: item[1])
        return [item[2] for item in chosen]

    def _build_report(self, state: RunState) -> str:
        source_summaries = [
            {**source, "key_points": self._summarize_source(source, state.goal)}
            for source in state.sources
        ]
        lines = [
            "# ResearchPilot — Research Brief",
            "",
            f"**Research goal:** {state.goal}",
            f"**Generated (UTC):** {datetime.now(timezone.utc).isoformat()}",
            "",
            "## Executive summary",
        ]
        if source_summaries:
            lines.append(
                f"ResearchPilot retrieved and read {len(source_summaries)} source(s). "
                "The brief below uses source snippets and extractive evidence; it does not treat search snippets as independently verified facts."
            )
            lines += ["", "## Key findings by source"]
            for i, source in enumerate(source_summaries, 1):
                lines += [f"### {i}. {source.get('title') or 'Untitled source'}", f"**Source:** {source['url']}"]
                for point in source["key_points"]:
                    lines.append(f"- {point}")
                lines.append("")

            # Surface recurring vocabulary as research leads, not as verified conclusions.
            token_counts = {}
            for source in source_summaries:
                source_terms = set()
                for point in source["key_points"]:
                    source_terms.update(
                        w.lower() for w in re.findall(r"[A-Za-z][A-Za-z0-9-]{3,}", point)
                    )
                for term in source_terms:
                    token_counts[term] = token_counts.get(term, 0) + 1
            recurring = [term for term, count in sorted(token_counts.items(), key=lambda x: (-x[1], x[0]))
                         if count >= 2 and term not in {"this", "that", "with", "from", "their", "these", "which", "have", "been"}]
            lines += ["## Cross-source signals"]
            if recurring:
                lines.append(
                    "The following terms appeared in evidence from multiple sources. "
                    "Treat them as topics to investigate further, not as proof of consensus: "
                    + ", ".join(recurring[:10]) + "."
                )
            else:
                lines.append("No repeated substantive terms were detected across the selected source excerpts.")

            # Optional model-assisted synthesis. Extractive evidence remains available if this fails.
            api_key = __import__("os").environ.get("OPENAI_API_KEY")
            if api_key:
                try:
                    from openai import OpenAI
                    evidence = "\n\n".join(
                        f"Title: {s.get('title')}\nURL: {s.get('url')}\nEvidence: "
                        + " ".join(s["key_points"])
                        for s in source_summaries
                    )
                    client = OpenAI(api_key=api_key)
                    response = client.responses.create(
                        model=__import__("os").environ.get("OPENAI_MODEL", "gpt-4.1-mini"),
                        instructions=(
                            "Produce a concise, critical research synthesis using only the evidence supplied. "
                            "Attach source URLs to claims. Separate direct evidence from inference. "
                            "Do not invent facts; state when sources disagree or evidence is insufficient."
                        ),
                        input=f"Research goal: {state.goal}\n\nEvidence:\n{evidence}",
                    )
                    lines += ["", "## AI-assisted synthesis", response.output_text]
                except Exception as exc:
                    lines += ["", "## AI-assisted synthesis", 
                              f"Model synthesis was unavailable ({type(exc).__name__}); extractive findings are retained."]
        else:
            lines.append("No readable web sources were retrieved. Treat this as an incomplete research run.")
            lines += ["", "## Key findings by source", "- No source-backed findings available."]

        lines += ["", "## Tool calculations"]
        for item in state.calculations:
            lines.append(f"- `{item['expression']}` = **{item['result']}** (tool smoke-check; not a research statistic).")
        lines += ["", "## Recovery and limitations"]
        if state.recovery_notes:
            lines.extend(f"- {note}" for note in state.recovery_notes)
        else:
            lines.append("- No tool failures were recorded.")
        lines += [
            "- Search ranking and snippets are supplied by a third-party search service and may change.",
            "- Extracted text may include page boilerplate or omit dynamic content, tables, and context.",
            "- Key points are selected from source text; repeated terms are signals for follow-up, not verified consensus.",
            "- Inspect the original linked sources before relying on consequential claims.",
            "",
        ]
        return "\n".join(lines)
