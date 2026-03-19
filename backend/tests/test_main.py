"""Tests for FastAPI app — health endpoint, CORS, and chat routing."""

import pytest
from unittest.mock import AsyncMock, patch, MagicMock
from httpx import AsyncClient, ASGITransport

import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

# Mock the agent before importing app to avoid needing GOOGLE_API_KEY
with patch.dict(os.environ, {"GOOGLE_API_KEY": "test-key-for-testing"}):
    from app.main import app


@pytest.fixture
async def client():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac


# --- Health endpoint ---

class TestHealthEndpoint:
    @pytest.mark.asyncio
    async def test_returns_ok(self, client):
        response = await client.get("/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "ok"
        assert data["model"] == "gemini-2.5-flash"


# --- CORS ---

class TestCORS:
    @pytest.mark.asyncio
    async def test_allowed_origin_3005(self, client):
        response = await client.get("/health", headers={"Origin": "http://localhost:3005"})
        assert response.status_code == 200
        assert response.headers.get("access-control-allow-origin") == "http://localhost:3005"

    @pytest.mark.asyncio
    async def test_allowed_origin_3000(self, client):
        response = await client.get("/health", headers={"Origin": "http://localhost:3000"})
        assert response.status_code == 200
        assert response.headers.get("access-control-allow-origin") == "http://localhost:3000"

    @pytest.mark.asyncio
    async def test_disallowed_origin(self, client):
        response = await client.get("/health", headers={"Origin": "http://evil.com"})
        assert response.status_code == 200
        assert "access-control-allow-origin" not in response.headers

    @pytest.mark.asyncio
    async def test_different_port_not_allowed(self, client):
        response = await client.get("/health", headers={"Origin": "http://localhost:9999"})
        assert response.status_code == 200
        assert "access-control-allow-origin" not in response.headers

    @pytest.mark.asyncio
    async def test_no_origin_header(self, client):
        response = await client.get("/health")
        assert response.status_code == 200
        assert "access-control-allow-origin" not in response.headers

    @pytest.mark.asyncio
    async def test_preflight_request(self, client):
        response = await client.options(
            "/api/chat",
            headers={
                "Origin": "http://localhost:3005",
                "Access-Control-Request-Method": "POST",
                "Access-Control-Request-Headers": "Content-Type",
            },
        )
        assert response.status_code == 200
        assert response.headers.get("access-control-allow-origin") == "http://localhost:3005"
        assert response.headers.get("access-control-allow-credentials") == "true"


# --- Chat endpoint routing ---

class TestChatEndpoint:
    @pytest.mark.asyncio
    async def test_get_not_allowed(self, client):
        response = await client.get("/api/chat")
        assert response.status_code == 405
