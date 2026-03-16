"""
MCPRecorder — BuildwithAiGiri MVP #6
Example: using MCPRecorder cassette fixture in pytest.

Run with:
    cd /tmp/ws/mcprecorder
    pytest examples/test_with_cassette.py -v
"""
import pytest
import httpx

PROXY_URL = "http://localhost:7375"


def test_list_pets_via_cassette(mcp_cassette):
    """No real MCP server needed — plays back the recorded cassette."""
    with mcp_cassette("petstore_tools", strategy="exact"):
        resp = httpx.post(
            f"{PROXY_URL}/mcp/tools/call",
            json={
                "method": "tools/call",
                "params": {"name": "list_pets", "arguments": {"limit": 5}},
                "id": "test-1",
            },
        )
        assert resp.status_code == 200
        data = resp.json()
        assert isinstance(data, list)
        assert len(data) == 5
        names = [pet["name"] for pet in data]
        assert "Fido" in names


def test_get_pet_via_cassette(mcp_cassette):
    """Retrieve a single pet by ID from the cassette."""
    with mcp_cassette("petstore_tools", strategy="exact"):
        resp = httpx.post(
            f"{PROXY_URL}/mcp/tools/call",
            json={
                "method": "tools/call",
                "params": {"name": "get_pet", "arguments": {"pet_id": "1"}},
                "id": "test-2",
            },
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["id"] == "1"
        assert data["name"] == "Fido"


def test_create_pet_via_cassette(mcp_cassette):
    """Create a pet — replayed from cassette, no HTTP call made."""
    with mcp_cassette("petstore_tools", strategy="exact"):
        resp = httpx.post(
            f"{PROXY_URL}/mcp/tools/call",
            json={
                "method": "tools/call",
                "params": {"name": "create_pet", "arguments": {"name": "Fido", "tag": "dog"}},
                "id": "test-3",
            },
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["name"] == "Fido"
        assert data["status"] == "available"


def test_delete_pet_via_cassette(mcp_cassette):
    """Delete a pet — replayed from cassette."""
    with mcp_cassette("petstore_tools", strategy="exact"):
        resp = httpx.post(
            f"{PROXY_URL}/mcp/tools/call",
            json={
                "method": "tools/call",
                "params": {"name": "delete_pet", "arguments": {"pet_id": "1"}},
                "id": "test-4",
            },
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["success"] is True


def test_cassette_miss_returns_404(mcp_cassette):
    """A request with no matching entry should return a 404 error."""
    with mcp_cassette("petstore_tools", strategy="exact"):
        resp = httpx.post(
            f"{PROXY_URL}/mcp/tools/call",
            json={
                "method": "tools/call",
                "params": {"name": "unknown_tool", "arguments": {}},
                "id": "test-5",
            },
        )
        assert resp.status_code == 404
        data = resp.json()
        assert "error" in data
