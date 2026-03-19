"""Tests for Pydantic schemas."""

import pytest
from pydantic import ValidationError

import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from app.schemas import SearchResult, CodeExecutionResult, ToolResult


# --- SearchResult ---

class TestSearchResult:
    def test_happy_path(self):
        r = SearchResult(title="Test", url="https://example.com", snippet="A snippet")
        assert r.title == "Test"
        assert r.url == "https://example.com"
        assert r.snippet == "A snippet"

    def test_empty_strings(self):
        r = SearchResult(title="", url="", snippet="")
        assert r.title == ""

    def test_missing_field(self):
        with pytest.raises(ValidationError):
            SearchResult(title="Test", url="https://example.com")

    def test_very_long_strings(self):
        r = SearchResult(title="a" * 10000, url="b" * 10000, snippet="c" * 10000)
        assert len(r.title) == 10000

    def test_model_dump(self):
        r = SearchResult(title="T", url="U", snippet="S")
        d = r.model_dump()
        assert d == {"title": "T", "url": "U", "snippet": "S"}


# --- CodeExecutionResult ---

class TestCodeExecutionResult:
    def test_happy_path_default_language(self):
        r = CodeExecutionResult(stdout="Hello", stderr="", exit_code=0)
        assert r.language == "python"
        assert r.exit_code == 0

    def test_custom_language(self):
        r = CodeExecutionResult(stdout="", stderr="", exit_code=0, language="java")
        assert r.language == "java"

    def test_negative_exit_code(self):
        r = CodeExecutionResult(stdout="", stderr="killed", exit_code=-9)
        assert r.exit_code == -9

    def test_missing_exit_code(self):
        with pytest.raises(ValidationError):
            CodeExecutionResult(stdout="", stderr="")

    def test_non_zero_with_stderr(self):
        r = CodeExecutionResult(stdout="", stderr="NameError", exit_code=1)
        assert r.exit_code == 1
        assert "NameError" in r.stderr


# --- ToolResult ---

class TestToolResult:
    def test_happy_path_dict_data(self):
        r = ToolResult(tool_name="search", success=True, data={"count": 5}, display_type="json")
        assert r.data == {"count": 5}

    def test_string_data(self):
        r = ToolResult(tool_name="calc", success=True, data="2+2=4", display_type="text")
        assert r.data == "2+2=4"

    def test_none_data(self):
        r = ToolResult(tool_name="test", success=True, data=None, display_type="text")
        assert r.data is None

    def test_missing_tool_name(self):
        with pytest.raises(ValidationError):
            ToolResult(success=True, data={}, display_type="json")

    def test_nested_pydantic_model_data(self):
        sr = SearchResult(title="N", url="http://n.com", snippet="nested")
        r = ToolResult(tool_name="nested", success=True, data=sr, display_type="json")
        assert r.data.title == "N"

    def test_model_dump_roundtrip(self):
        r = ToolResult(tool_name="t", success=False, data="err", display_type="text")
        d = r.model_dump()
        assert d["tool_name"] == "t"
        assert d["success"] is False
