"""
MCPRecorder — BuildwithAiGiri MVP #6
Unit tests for cassette I/O: load, save, new, find_match.
"""
import json
import tempfile
from pathlib import Path

import pytest

from core.models import Cassette, CassetteEntry, MCPRequest, MCPResponse


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _make_entry(tool_name: str, arguments: dict, result=None) -> CassetteEntry:
    return CassetteEntry(
        id="test-id",
        recorded_at="2026-03-16T00:00:00+00:00",
        request=MCPRequest(
            method="tools/call",
            tool_name=tool_name,
            arguments=arguments,
        ),
        response=MCPResponse(
            tool_name=tool_name,
            result=result or {"ok": True},
            duration_ms=10,
        ),
    )


def _make_cassette(name: str = "test") -> Cassette:
    return Cassette(
        name=name,
        created_at="2026-03-16T00:00:00+00:00",
        mcp_server_url="http://localhost:8000",
        entries=[
            _make_entry("list_pets", {"limit": 5}, [{"id": "1", "name": "Fido"}]),
            _make_entry("get_pet", {"pet_id": "1"}, {"id": "1", "name": "Fido"}),
        ],
    )


# ---------------------------------------------------------------------------
# Tests: save / load round-trip
# ---------------------------------------------------------------------------

def test_save_and_load_roundtrip(monkeypatch, tmp_path):
    """Cassette saved to disk should be loadable back unchanged."""
    monkeypatch.setenv("MCPRECORDER_CASSETTES_DIR", str(tmp_path))
    # Reload settings with the patched env
    import importlib
    import core.config
    importlib.reload(core.config)
    import mcprecorder.cassette as cassette_mod
    importlib.reload(cassette_mod)

    cas = _make_cassette("roundtrip")
    saved_path = cassette_mod.save(cas)
    assert saved_path.exists()

    loaded = cassette_mod.load("roundtrip")
    assert loaded.name == cas.name
    assert len(loaded.entries) == len(cas.entries)
    assert loaded.entries[0].request.tool_name == "list_pets"


def test_save_includes_branding_tag(monkeypatch, tmp_path):
    """Saved cassette JSON must include the MCPRecorder branding tag."""
    monkeypatch.setenv("MCPRECORDER_CASSETTES_DIR", str(tmp_path))
    import importlib
    import core.config
    importlib.reload(core.config)
    import mcprecorder.cassette as cassette_mod
    importlib.reload(cassette_mod)

    cas = _make_cassette("branded")
    path = cassette_mod.save(cas)
    data = json.loads(path.read_text())
    assert "_recorded_by" in data
    assert "MCPRecorder" in data["_recorded_by"]


def test_load_missing_cassette_raises(monkeypatch, tmp_path):
    """Loading a non-existent cassette should raise FileNotFoundError."""
    monkeypatch.setenv("MCPRECORDER_CASSETTES_DIR", str(tmp_path))
    import importlib
    import core.config
    importlib.reload(core.config)
    import mcprecorder.cassette as cassette_mod
    importlib.reload(cassette_mod)

    with pytest.raises(FileNotFoundError, match="does_not_exist"):
        cassette_mod.load("does_not_exist")


def test_new_cassette_is_empty():
    """new() should create an empty cassette with correct metadata."""
    from mcprecorder.cassette import new
    cas = new("empty", "http://mcp-server")
    assert cas.name == "empty"
    assert cas.mcp_server_url == "http://mcp-server"
    assert cas.entries == []


# ---------------------------------------------------------------------------
# Tests: find_match
# ---------------------------------------------------------------------------

def test_find_match_exact_hit():
    from mcprecorder.cassette import find_match
    cas = _make_cassette()
    req = MCPRequest(method="tools/call", tool_name="list_pets", arguments={"limit": 5})
    entry = find_match(cas, req, strategy="exact")
    assert entry is not None
    assert entry.request.tool_name == "list_pets"


def test_find_match_exact_miss_wrong_args():
    from mcprecorder.cassette import find_match
    cas = _make_cassette()
    req = MCPRequest(method="tools/call", tool_name="list_pets", arguments={"limit": 99})
    entry = find_match(cas, req, strategy="exact")
    assert entry is None


def test_find_match_method_only():
    from mcprecorder.cassette import find_match
    cas = _make_cassette()
    req = MCPRequest(method="tools/call", tool_name="list_pets", arguments={"limit": 999})
    entry = find_match(cas, req, strategy="method-only")
    assert entry is not None  # ignores args


def test_find_match_fuzzy_subset():
    from mcprecorder.cassette import find_match
    cas = _make_cassette()
    # Request has extra key; recorded only has "limit": 5
    req = MCPRequest(method="tools/call", tool_name="list_pets", arguments={"limit": 5, "extra": "x"})
    entry = find_match(cas, req, strategy="fuzzy")
    assert entry is not None


def test_find_match_fuzzy_missing_recorded_key():
    from mcprecorder.cassette import find_match
    cas = _make_cassette()
    # Recorded has limit=5 but request doesn't supply it
    req = MCPRequest(method="tools/call", tool_name="list_pets", arguments={})
    entry = find_match(cas, req, strategy="fuzzy")
    assert entry is None


def test_find_match_unknown_tool():
    from mcprecorder.cassette import find_match
    cas = _make_cassette()
    req = MCPRequest(method="tools/call", tool_name="nonexistent", arguments={})
    assert find_match(cas, req) is None
