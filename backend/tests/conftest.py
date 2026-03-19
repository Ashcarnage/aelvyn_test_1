"""Shared fixtures for all tests."""

import json
import pytest
from unittest.mock import AsyncMock, Mock, MagicMock
from dataclasses import dataclass, field
from httpx import AsyncClient


@dataclass
class MockDependencies:
    http_client: AsyncMock = field(default_factory=AsyncMock)
    user_timezone: str = "UTC"
    max_search_results: int = 3


class MockRunContext:
    """Mock for pydantic_ai RunContext[Dependencies]."""

    def __init__(self, deps: MockDependencies):
        self.deps = deps


@pytest.fixture
def mock_dependencies():
    return MockDependencies()


@pytest.fixture
def mock_http_client(mock_dependencies):
    """Returns (mock_client, mock_response) with mock_client wired into deps."""
    mock_response = AsyncMock()
    mock_response.status_code = 200
    mock_response.text = ""
    mock_response.raise_for_status = Mock()

    mock_client = mock_dependencies.http_client
    mock_client.get = AsyncMock(return_value=mock_response)

    return mock_client, mock_response


@pytest.fixture
def mock_run_context(mock_dependencies):
    return MockRunContext(deps=mock_dependencies)


def parse_tool_result(result_str: str) -> dict:
    """Parse a JSON-serialized ToolResult string."""
    return json.loads(result_str)
