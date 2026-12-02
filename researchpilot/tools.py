from __future__ import annotations

import ast
import operator
import re
from dataclasses import dataclass
from typing import Any

import requests


@dataclass
class ToolResult:
    ok: bool
    tool: str
    data: Any = None
    error: str | None = None


class SearchTool:
    """Search the public web using DuckDuckGo's search interface."""

    def search(self, query: str, max_results: int = 5) -> ToolResult:
        try:
            from ddgs import DDGS
            with DDGS() as ddgs:
                rows = list(ddgs.text(query, max_results=max_results))
            normalized = [
                {
                    "title": row.get("title", ""),
                    "url": row.get("href", ""),
                    "snippet": row.get("body", ""),
                }
                for row in rows
            ]
            if not normalized:
                return ToolResult(False, "web_search", error="Search returned no results.")
            return ToolResult(True, "web_search", normalized)
        except Exception as exc:
            return ToolResult(False, "web_search", error=f"{type(exc).__name__}: {exc}")


class PageReaderTool:
    """Fetch and extract readable text from a public webpage."""

    def fetch(self, url: str, max_chars: int = 5000) -> ToolResult:
        if not url.startswith(("http://", "https://")):
            return ToolResult(False, "page_reader", error="Only HTTP(S) URLs are allowed.")
        try:
            from bs4 import BeautifulSoup
            response = requests.get(
                url,
                timeout=12,
                headers={"User-Agent": "ResearchPilot/1.0 (educational project)"},
            )
            response.raise_for_status()
            soup = BeautifulSoup(response.text, "html.parser")
            for node in soup(["script", "style", "nav", "footer", "header"]):
                node.decompose()
            text = re.sub(r"\\s+", " ", soup.get_text(" ", strip=True))
            if not text:
                return ToolResult(False, "page_reader", error="No readable page text found.")
            return ToolResult(True, "page_reader", {
                "url": url,
                "status_code": response.status_code,
                "text": text[:max_chars],
            })
        except Exception as exc:
            return ToolResult(False, "page_reader", error=f"{type(exc).__name__}: {exc}")


class CalculatorTool:
    """Evaluate safe arithmetic expressions without using eval()."""

    _ops = {
        ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul,
        ast.Div: operator.truediv, ast.Pow: operator.pow, ast.USub: operator.neg,
        ast.UAdd: operator.pos, ast.Mod: operator.mod,
    }

    def _eval(self, node):
        if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
            return node.value
        if isinstance(node, ast.BinOp) and type(node.op) in self._ops:
            left, right = self._eval(node.left), self._eval(node.right)
            if isinstance(node.op, ast.Pow) and abs(right) > 8:
                raise ValueError("Exponent magnitude is limited to 8.")
            return self._ops[type(node.op)](left, right)
        if isinstance(node, ast.UnaryOp) and type(node.op) in self._ops:
            return self._ops[type(node.op)](self._eval(node.operand))
        raise ValueError("Unsupported expression. Use basic arithmetic only.")

    def calculate(self, expression: str) -> ToolResult:
        try:
            tree = ast.parse(expression, mode="eval")
            value = self._eval(tree.body)
            return ToolResult(True, "calculator", {"expression": expression, "result": value})
        except Exception as exc:
            return ToolResult(False, "calculator", error=f"{type(exc).__name__}: {exc}")
