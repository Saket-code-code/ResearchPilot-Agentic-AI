from researchpilot.agent import AgentConfig, ResearchAgent
from researchpilot.tools import ToolResult


class FakeSearch:
    def search(self, query, max_results=5):
        return ToolResult(True, "web_search", [
            {"title": "Example source", "url": "https://example.com", "snippet": "Example evidence"}
        ])


class FakePage:
    def fetch(self, url):
        return ToolResult(True, "page_reader", {"url": url, "text": "Example extracted page content"})


def test_agent_runs_and_writes_outputs(tmp_path):
    agent = ResearchAgent(
        AgentConfig(output_dir=str(tmp_path)),
        search_tool=FakeSearch(),
        page_tool=FakePage(),
    )
    result = agent.run("Research example topic")
    assert len(result["sources"]) == 1
    assert result["calculations"][0]["result"] == 21
    assert (tmp_path / result["report_path"].split("/")[-1]).exists()


def test_report_contains_extractive_findings_without_api_key(monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    agent = ResearchAgent(AgentConfig(output_dir="unused"))
    from researchpilot.agent import RunState
    state = RunState(goal="Research retrieval augmented generation")
    state.sources.append({
        "title": "RAG overview",
        "url": "https://example.com/rag",
        "snippet": "Retrieval augmented generation combines retrieval with language models to ground answers in external evidence.",
        "extracted_text": (
            "Retrieval augmented generation combines a retriever with a language model. "
            "The approach can improve factual grounding by supplying relevant external documents."
        ),
    })
    report = agent._build_report(state)
    assert "## Key findings by source" in report
    assert "https://example.com/rag" in report
    assert "## Cross-source signals" in report
