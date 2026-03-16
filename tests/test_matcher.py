"""
MCPRecorder — BuildwithAiGiri MVP #6
Unit tests for mcprecorder.matcher — standalone matching strategy functions.
"""
import pytest

from core.models import MCPRequest, MCPResponse, CassetteEntry
from mcprecorder.matcher import (
    match_exact,
    match_fuzzy,
    match_method_only,
    find_match,
    STRATEGIES,
)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _entry(tool_name: str, arguments: dict) -> CassetteEntry:
    return CassetteEntry(
        id="test-entry",
        recorded_at="2026-03-16T00:00:00+00:00",
        request=MCPRequest(method="tools/call", tool_name=tool_name, arguments=arguments),
        response=MCPResponse(tool_name=tool_name, result={}, duration_ms=5),
    )


def _req(tool_name: str, arguments: dict) -> MCPRequest:
    return MCPRequest(method="tools/call", tool_name=tool_name, arguments=arguments)


# ---------------------------------------------------------------------------
# match_exact
# ---------------------------------------------------------------------------

class TestMatchExact:
    def test_exact_match(self):
        e = _entry("get_pet", {"pet_id": "1"})
        r = _req("get_pet", {"pet_id": "1"})
        assert match_exact(e, r) is True

    def test_wrong_tool_name(self):
        e = _entry("get_pet", {"pet_id": "1"})
        r = _req("list_pets", {"pet_id": "1"})
        assert match_exact(e, r) is False

    def test_extra_arg_in_request(self):
        e = _entry("get_pet", {"pet_id": "1"})
        r = _req("get_pet", {"pet_id": "1", "extra": "y"})
        assert match_exact(e, r) is False

    def test_empty_args_both(self):
        e = _entry("ping", {})
        r = _req("ping", {})
        assert match_exact(e, r) is True


# ---------------------------------------------------------------------------
# match_fuzzy
# ---------------------------------------------------------------------------

class TestMatchFuzzy:
    def test_exact_subset(self):
        e = _entry("list_pets", {"limit": 5})
        r = _req("list_pets", {"limit": 5, "extra": "ignored"})
        assert match_fuzzy(e, r) is True

    def test_missing_recorded_key(self):
        e = _entry("list_pets", {"limit": 5})
        r = _req("list_pets", {})
        assert match_fuzzy(e, r) is False

    def test_wrong_tool_name(self):
        e = _entry("list_pets", {"limit": 5})
        r = _req("get_pet", {"limit": 5})
        assert match_fuzzy(e, r) is False

    def test_empty_recorded_args_matches_any(self):
        e = _entry("ping", {})
        r = _req("ping", {"anything": 123})
        assert match_fuzzy(e, r) is True


# ---------------------------------------------------------------------------
# match_method_only
# ---------------------------------------------------------------------------

class TestMatchMethodOnly:
    def test_same_tool_any_args(self):
        e = _entry("delete_pet", {"pet_id": "1"})
        r = _req("delete_pet", {"pet_id": "999"})
        assert match_method_only(e, r) is True

    def test_different_tool(self):
        e = _entry("delete_pet", {"pet_id": "1"})
        r = _req("create_pet", {"name": "Rex"})
        assert match_method_only(e, r) is False


# ---------------------------------------------------------------------------
# find_match (dispatch)
# ---------------------------------------------------------------------------

class TestFindMatch:
    def _entries(self):
        return [
            _entry("list_pets", {"limit": 5}),
            _entry("get_pet", {"pet_id": "1"}),
        ]

    def test_find_exact(self):
        entries = self._entries()
        r = _req("get_pet", {"pet_id": "1"})
        result = find_match(entries, r, strategy="exact")
        assert result is not None
        assert result.request.tool_name == "get_pet"

    def test_find_fuzzy(self):
        entries = self._entries()
        r = _req("list_pets", {"limit": 5, "extra": "ok"})
        result = find_match(entries, r, strategy="fuzzy")
        assert result is not None

    def test_find_method_only(self):
        entries = self._entries()
        r = _req("list_pets", {"limit": 999})
        result = find_match(entries, r, strategy="method-only")
        assert result is not None

    def test_no_match_returns_none(self):
        entries = self._entries()
        r = _req("unknown_tool", {})
        result = find_match(entries, r, strategy="exact")
        assert result is None

    def test_unknown_strategy_raises(self):
        entries = self._entries()
        r = _req("list_pets", {})
        with pytest.raises(ValueError, match="Unknown match strategy"):
            find_match(entries, r, strategy="nonexistent")

    def test_all_strategies_registered(self):
        assert "exact" in STRATEGIES
        assert "fuzzy" in STRATEGIES
        assert "method-only" in STRATEGIES
