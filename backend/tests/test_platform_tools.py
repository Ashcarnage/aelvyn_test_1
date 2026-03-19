"""Tests for platform tools — web_search, fetch_url, execute_python, calculate, get_current_datetime."""

import asyncio
import json
import math
import pytest
from unittest.mock import AsyncMock, Mock, patch, MagicMock

import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from app.platform_tools import web_search, fetch_url, execute_python, calculate, get_current_datetime
from tests.conftest import parse_tool_result


def _mock_ddgs(results):
    """Helper: patch DDGS().text() to return given results list."""
    mock_ddgs_instance = MagicMock()
    mock_ddgs_instance.text.return_value = results
    return patch("duckduckgo_search.DDGS", return_value=mock_ddgs_instance)


# --- web_search ---

class TestWebSearch:
    @pytest.mark.asyncio
    async def test_happy_path_multiple_results(self, mock_run_context):
        ddgs_results = [
            {"title": "Title 1", "href": "url1", "body": "Snippet 1"},
            {"title": "Title 2", "href": "url2", "body": "Snippet 2"},
        ]
        with _mock_ddgs(ddgs_results):
            result = parse_tool_result(await web_search(mock_run_context, "test query", num_results=2))
        assert result["success"] is True
        assert "Title 1" in result["data"]
        assert "Title 2" in result["data"]
        assert result["display_type"] == "markdown"

    @pytest.mark.asyncio
    async def test_no_results(self, mock_run_context):
        with _mock_ddgs([]):
            result = parse_tool_result(await web_search(mock_run_context, "no results"))
        assert result["success"] is True
        assert result["data"] == "No results found."
        assert result["display_type"] == "text"

    @pytest.mark.asyncio
    async def test_ddgs_error(self, mock_run_context):
        mock_ddgs_instance = MagicMock()
        mock_ddgs_instance.text.side_effect = Exception("Rate limited")
        with patch("duckduckgo_search.DDGS", return_value=mock_ddgs_instance):
            result = parse_tool_result(await web_search(mock_run_context, "error"))
        assert result["success"] is False
        assert "Search failed" in result["data"]

    @pytest.mark.asyncio
    async def test_num_results_capped_by_max(self, mock_run_context):
        # max_search_results is 3 in fixture; request 10 → should cap to 3
        ddgs_results = [
            {"title": "T1", "href": "u1", "body": "S1"},
            {"title": "T2", "href": "u2", "body": "S2"},
            {"title": "T3", "href": "u3", "body": "S3"},
        ]
        mock_ddgs_instance = MagicMock()
        mock_ddgs_instance.text.return_value = ddgs_results
        with patch("duckduckgo_search.DDGS", return_value=mock_ddgs_instance):
            result = parse_tool_result(await web_search(mock_run_context, "q", num_results=10))
        assert result["success"] is True
        # Verify max_results was capped to 3
        mock_ddgs_instance.text.assert_called_once_with("q", max_results=3)

    @pytest.mark.asyncio
    async def test_zero_num_results(self, mock_run_context):
        mock_ddgs_instance = MagicMock()
        mock_ddgs_instance.text.return_value = []
        with patch("duckduckgo_search.DDGS", return_value=mock_ddgs_instance):
            result = parse_tool_result(await web_search(mock_run_context, "q", num_results=0))
        assert result["success"] is True
        assert result["data"] == "No results found."

    @pytest.mark.asyncio
    async def test_missing_fields_in_ddgs_result(self, mock_run_context):
        ddgs_results = [{"title": "Only Title"}]  # missing href and body
        with _mock_ddgs(ddgs_results):
            result = parse_tool_result(await web_search(mock_run_context, "q"))
        assert result["success"] is True
        assert "Only Title" in result["data"]


# --- fetch_url ---

class TestFetchUrl:
    @pytest.mark.asyncio
    async def test_extract_text(self, mock_run_context, mock_http_client):
        _, mock_response = mock_http_client
        mock_response.text = "<html><body><h1>Hello</h1><p>World</p><script>alert('x')</script><nav>NAV</nav></body></html>"
        result = parse_tool_result(await fetch_url(mock_run_context, "http://example.com"))
        assert result["success"] is True
        assert "Hello" in result["data"]
        assert "World" in result["data"]
        assert "alert" not in result["data"]
        assert "NAV" not in result["data"]

    @pytest.mark.asyncio
    async def test_no_extract_text(self, mock_run_context, mock_http_client):
        _, mock_response = mock_http_client
        mock_response.text = "<html><script>raw()</script><body>Content</body></html>"
        result = parse_tool_result(await fetch_url(mock_run_context, "http://example.com", extract_text=False))
        assert result["success"] is True
        assert "script" in result["data"]
        assert "Content" in result["data"]

    @pytest.mark.asyncio
    async def test_truncation_at_4000(self, mock_run_context, mock_http_client):
        _, mock_response = mock_http_client
        mock_response.text = f"<html><body>{'A' * 5000}</body></html>"
        result = parse_tool_result(await fetch_url(mock_run_context, "http://example.com"))
        assert result["success"] is True
        assert len(result["data"]) <= 4000

    @pytest.mark.asyncio
    async def test_fetch_error(self, mock_run_context, mock_http_client):
        mock_client, _ = mock_http_client
        mock_client.get.side_effect = Exception("Connection refused")
        result = parse_tool_result(await fetch_url(mock_run_context, "http://bad.url"))
        assert result["success"] is False
        assert "Failed to fetch URL" in result["data"]

    @pytest.mark.asyncio
    async def test_empty_html(self, mock_run_context, mock_http_client):
        _, mock_response = mock_http_client
        mock_response.text = ""
        result = parse_tool_result(await fetch_url(mock_run_context, "http://example.com"))
        assert result["success"] is True


# --- execute_python ---

class TestExecutePython:
    @pytest.mark.asyncio
    async def test_simple_print(self, mock_run_context):
        with patch("app.platform_tools.asyncio.create_subprocess_exec") as mock_sub:
            mock_proc = AsyncMock()
            mock_proc.communicate.return_value = (b"Hello!\n", b"")
            mock_proc.returncode = 0
            mock_sub.return_value = mock_proc

            result = parse_tool_result(await execute_python(mock_run_context, "print('Hello!')"))
            assert result["success"] is True
            assert result["data"]["stdout"] == "Hello!\n"
            assert result["data"]["exit_code"] == 0
            assert result["display_type"] == "code"

    @pytest.mark.asyncio
    async def test_code_with_stderr(self, mock_run_context):
        with patch("app.platform_tools.asyncio.create_subprocess_exec") as mock_sub:
            mock_proc = AsyncMock()
            mock_proc.communicate.return_value = (b"", b"NameError: name 'x' is not defined\n")
            mock_proc.returncode = 1
            mock_sub.return_value = mock_proc

            result = parse_tool_result(await execute_python(mock_run_context, "print(x)"))
            assert result["success"] is False
            assert "NameError" in result["data"]["stderr"]
            assert result["data"]["exit_code"] == 1

    @pytest.mark.asyncio
    async def test_timeout(self, mock_run_context):
        with patch("app.platform_tools.asyncio.create_subprocess_exec") as mock_sub:
            mock_proc = AsyncMock()
            mock_proc.communicate.side_effect = [asyncio.TimeoutError, (b"", b"")]
            mock_proc.kill = Mock()
            mock_sub.return_value = mock_proc

            result = parse_tool_result(await execute_python(mock_run_context, "import time; time.sleep(10)"))
            assert result["success"] is False
            assert "timed out" in result["data"]["stderr"]
            assert result["data"]["exit_code"] == -1
            mock_proc.kill.assert_called_once()

    @pytest.mark.asyncio
    async def test_empty_code(self, mock_run_context):
        with patch("app.platform_tools.asyncio.create_subprocess_exec") as mock_sub:
            mock_proc = AsyncMock()
            mock_proc.communicate.return_value = (b"", b"")
            mock_proc.returncode = 0
            mock_sub.return_value = mock_proc

            result = parse_tool_result(await execute_python(mock_run_context, ""))
            assert result["success"] is True
            assert result["data"]["stdout"] == ""


# --- calculate ---

class TestCalculate:
    @pytest.mark.asyncio
    async def test_simple_arithmetic(self, mock_run_context):
        result = parse_tool_result(await calculate(mock_run_context, "10 + 5 * 2"))
        assert result["success"] is True
        assert "= 20" in result["data"]

    @pytest.mark.asyncio
    async def test_math_functions(self, mock_run_context):
        result = parse_tool_result(await calculate(mock_run_context, "sqrt(16)"))
        assert result["success"] is True
        assert "= 4.0" in result["data"]

    @pytest.mark.asyncio
    async def test_pi_and_trig(self, mock_run_context):
        result = parse_tool_result(await calculate(mock_run_context, "round(sin(pi / 2), 2)"))
        assert result["success"] is True
        assert "= 1.0" in result["data"]

    @pytest.mark.asyncio
    async def test_negative_numbers(self, mock_run_context):
        result = parse_tool_result(await calculate(mock_run_context, "abs(-10) + (-5)"))
        assert result["success"] is True
        assert "= 5" in result["data"]

    @pytest.mark.asyncio
    async def test_unsafe_function_blocked(self, mock_run_context):
        result = parse_tool_result(await calculate(mock_run_context, "exec('import os')"))
        assert result["success"] is False
        assert "not allowed" in result["data"]

    @pytest.mark.asyncio
    async def test_syntax_error(self, mock_run_context):
        result = parse_tool_result(await calculate(mock_run_context, "10 + * 5"))
        assert result["success"] is False
        assert "Calculation error" in result["data"]

    @pytest.mark.asyncio
    async def test_undefined_name(self, mock_run_context):
        result = parse_tool_result(await calculate(mock_run_context, "x + 5"))
        assert result["success"] is False

    @pytest.mark.asyncio
    async def test_empty_expression(self, mock_run_context):
        result = parse_tool_result(await calculate(mock_run_context, ""))
        assert result["success"] is False

    @pytest.mark.asyncio
    async def test_factorial(self, mock_run_context):
        result = parse_tool_result(await calculate(mock_run_context, "factorial(5)"))
        assert result["success"] is True
        assert "= 120" in result["data"]


# --- get_current_datetime ---

class TestGetCurrentDatetime:
    @pytest.mark.asyncio
    async def test_utc(self, mock_run_context):
        mock_run_context.deps.user_timezone = "UTC"
        result = parse_tool_result(await get_current_datetime(mock_run_context))
        assert result["success"] is True
        assert result["display_type"] == "text"
        assert "UTC" in result["data"] or "+00:00" in result["data"]

    @pytest.mark.asyncio
    async def test_specific_timezone(self, mock_run_context):
        mock_run_context.deps.user_timezone = "America/New_York"
        result = parse_tool_result(await get_current_datetime(mock_run_context))
        assert result["success"] is True
        # Should contain timezone abbreviation (EST or EDT)
        assert "E" in result["data"]

    @pytest.mark.asyncio
    async def test_invalid_timezone_falls_back_to_utc(self, mock_run_context):
        mock_run_context.deps.user_timezone = "Invalid/Zone"
        result = parse_tool_result(await get_current_datetime(mock_run_context))
        assert result["success"] is True
        assert "UTC" in result["data"] or "+00:00" in result["data"]

    @pytest.mark.asyncio
    async def test_empty_timezone_falls_back(self, mock_run_context):
        mock_run_context.deps.user_timezone = ""
        result = parse_tool_result(await get_current_datetime(mock_run_context))
        assert result["success"] is True
