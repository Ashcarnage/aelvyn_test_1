"""Tests for AG-UI middleware utility functions.

Only tests the pure utility functions (_ts, _sse, _extract_user_message, _build_message_history)
which don't require the agent/model to be initialized.
"""

import json
import os
import re
import sys
import pytest
from unittest.mock import patch

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

# Mock the agent at import time to avoid needing GOOGLE_API_KEY
with patch.dict(os.environ, {"GOOGLE_API_KEY": "test-key-for-testing"}):
    from app.middleware import _ts, _sse, _extract_user_message, _build_message_history


# --- _ts() ---

class TestTimestamp:
    def test_returns_iso_format(self):
        ts = _ts()
        assert isinstance(ts, str)
        assert re.match(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}", ts)

    def test_contains_utc_offset(self):
        ts = _ts()
        assert "+00:00" in ts or "Z" in ts


# --- _sse() ---

class TestSSEEncoding:
    def test_simple_dict(self):
        result = _sse({"type": "RUN_STARTED", "runId": "123"})
        assert result.startswith("data: ")
        assert result.endswith("\n\n")
        parsed = json.loads(result.strip().removeprefix("data: "))
        assert parsed["type"] == "RUN_STARTED"
        assert parsed["runId"] == "123"

    def test_empty_dict(self):
        result = _sse({})
        assert result == "data: {}\n\n"

    def test_special_characters(self):
        result = _sse({"text": 'Hello "world" & <friends>'})
        parsed = json.loads(result.strip().removeprefix("data: "))
        assert parsed["text"] == 'Hello "world" & <friends>'

    def test_nested_dict(self):
        data = {"type": "CUSTOM", "value": {"progress": 50, "items": [1, 2]}}
        result = _sse(data)
        parsed = json.loads(result.strip().removeprefix("data: "))
        assert parsed["value"]["progress"] == 50

    def test_unicode(self):
        result = _sse({"msg": "Hello"})
        parsed = json.loads(result.strip().removeprefix("data: "))
        assert parsed["msg"] == "Hello"


# --- _extract_user_message() ---

class TestExtractUserMessage:
    def test_single_string_message(self):
        msgs = [{"role": "user", "content": "Hello!"}]
        assert _extract_user_message(msgs) == "Hello!"

    def test_last_user_message(self):
        msgs = [
            {"role": "user", "content": "First"},
            {"role": "assistant", "content": "Response"},
            {"role": "user", "content": "Second"},
        ]
        assert _extract_user_message(msgs) == "Second"

    def test_list_content(self):
        msgs = [{"role": "user", "content": [{"text": "Part 1"}, {"text": "Part 2"}]}]
        assert _extract_user_message(msgs) == "Part 1 Part 2"

    def test_empty_messages(self):
        assert _extract_user_message([]) == ""

    def test_no_user_message(self):
        msgs = [{"role": "assistant", "content": "Hi"}]
        assert _extract_user_message(msgs) == ""

    def test_user_no_content_key(self):
        msgs = [{"role": "user"}]
        assert _extract_user_message(msgs) == ""

    def test_user_empty_string(self):
        msgs = [{"role": "user", "content": ""}]
        assert _extract_user_message(msgs) == ""

    def test_user_empty_list(self):
        msgs = [{"role": "user", "content": []}]
        assert _extract_user_message(msgs) == ""

    def test_content_not_string_or_list(self):
        msgs = [{"role": "user", "content": 123}]
        assert _extract_user_message(msgs) == ""


# --- _build_message_history() ---

class TestBuildMessageHistory:
    def test_user_assistant_exchange(self):
        msgs = [
            {"role": "user", "content": "Q1"},
            {"role": "assistant", "content": "A1"},
            {"role": "user", "content": "Q2"},
        ]
        history = _build_message_history(msgs)
        assert len(history) == 2  # excludes last user msg

    def test_empty_messages(self):
        assert _build_message_history([]) == []

    def test_single_message_returns_empty(self):
        msgs = [{"role": "user", "content": "Hello"}]
        assert _build_message_history(msgs) == []

    def test_ignores_non_user_assistant_roles(self):
        msgs = [
            {"role": "system", "content": "System"},
            {"role": "user", "content": "Q1"},
            {"role": "tool", "content": "Result"},
            {"role": "user", "content": "Q2"},
        ]
        history = _build_message_history(msgs)
        assert len(history) == 1  # only user "Q1"

    def test_messages_no_content(self):
        msgs = [
            {"role": "user"},
            {"role": "user", "content": "Latest"},
        ]
        history = _build_message_history(msgs)
        assert len(history) == 1
