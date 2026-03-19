from pydantic import BaseModel
from typing import Any


class SearchResult(BaseModel):
    """A single web search result."""

    title: str
    url: str
    snippet: str


class CodeExecutionResult(BaseModel):
    """Result from executing Python code."""

    stdout: str
    stderr: str
    exit_code: int
    language: str = "python"


class ToolResult(BaseModel):
    """Structured tool result for consistent frontend rendering."""

    tool_name: str
    success: bool
    data: Any
    display_type: str  # "markdown", "json", "code", "table", "text"
