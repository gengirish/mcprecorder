"""
MCPRecorder — BuildwithAiGiri MVP #6
Request matching strategies used by the cassette finder.

This module exposes the strategy logic as standalone functions so they can be
unit-tested independently of the full cassette I/O layer.
"""
from core.models import MCPRequest, CassetteEntry
from typing import Optional


def match_exact(entry: CassetteEntry, request: MCPRequest) -> bool:
    """tool_name and all arguments must match exactly."""
    return (
        entry.request.tool_name == request.tool_name
        and entry.request.arguments == request.arguments
    )


def match_fuzzy(entry: CassetteEntry, request: MCPRequest) -> bool:
    """
    tool_name must match. Every key/value recorded in the cassette entry must
    appear in the incoming request (the request may have extra args).
    """
    if entry.request.tool_name != request.tool_name:
        return False
    return all(
        request.arguments.get(k) == v
        for k, v in entry.request.arguments.items()
    )


def match_method_only(entry: CassetteEntry, request: MCPRequest) -> bool:
    """Match on tool_name only; ignore arguments entirely."""
    return entry.request.tool_name == request.tool_name


# Registry mapping strategy name → callable
STRATEGIES: dict[str, object] = {
    "exact": match_exact,
    "fuzzy": match_fuzzy,
    "method-only": match_method_only,
}


def find_match(
    entries: list[CassetteEntry],
    request: MCPRequest,
    strategy: str = "exact",
) -> Optional[CassetteEntry]:
    """
    Iterate over entries and return the first one that satisfies *strategy*.
    Returns None if no match is found.
    """
    matcher_fn = STRATEGIES.get(strategy)
    if matcher_fn is None:
        raise ValueError(
            f"Unknown match strategy '{strategy}'. "
            f"Choose from: {', '.join(STRATEGIES)}"
        )
    for entry in entries:
        if matcher_fn(entry, request):  # type: ignore[operator]
            return entry
    return None
