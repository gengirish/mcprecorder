"""
MCPRecorder — BuildwithAiGiri MVP #6
Cassette file I/O: load, save, create new, find matching entry.
Cassettes are human-readable JSON files, git-committable.
"""
import json
from pathlib import Path
from datetime import datetime, timezone

from core.models import Cassette, CassetteEntry, MCPRequest
from core.config import settings

CASSETTES_DIR = settings.cassettes_path

# Header written into every cassette as a top-level metadata field
CASSETTE_RECORDER_TAG = "Recorded by MCPRecorder — BuildwithAiGiri MVP #6"


def _cassettes_dir() -> Path:
    """Return the cassettes directory, respecting env config."""
    return settings.cassettes_path


def load(name: str) -> Cassette:
    """Load a cassette by name from the cassettes directory."""
    path = _cassettes_dir() / f"{name}.json"
    if not path.exists():
        raise FileNotFoundError(f"Cassette '{name}' not found at {path}")
    return Cassette.model_validate_json(path.read_text())


def save(cassette: Cassette) -> Path:
    """Persist a cassette to disk as formatted JSON."""
    cassettes_dir = _cassettes_dir()
    cassettes_dir.mkdir(parents=True, exist_ok=True)
    path = cassettes_dir / f"{cassette.name}.json"

    # Build the JSON dict and inject the branding tag
    data = json.loads(cassette.model_dump_json(indent=2))
    data["_recorded_by"] = CASSETTE_RECORDER_TAG

    path.write_text(json.dumps(data, indent=2))
    return path


def new(name: str, server_url: str) -> Cassette:
    """Create a new empty cassette (not yet persisted)."""
    return Cassette(
        name=name,
        created_at=datetime.now(timezone.utc).isoformat(),
        mcp_server_url=server_url,
    )


def find_match(
    cassette: Cassette,
    request: MCPRequest,
    strategy: str = "exact",
) -> CassetteEntry | None:
    """
    Find a cassette entry matching the incoming request.

    Strategies
    ----------
    exact       : tool_name AND arguments must match exactly (default)
    fuzzy       : tool_name must match; all recorded args must appear in request
    method-only : first entry with matching tool_name, ignores arguments
    """
    for entry in cassette.entries:
        if entry.request.tool_name != request.tool_name:
            continue

        if strategy == "method-only":
            return entry

        if strategy == "fuzzy":
            # All recorded argument key/values must be present in the request
            if all(
                request.arguments.get(k) == v
                for k, v in entry.request.arguments.items()
            ):
                return entry

        else:  # exact
            if entry.request.arguments == request.arguments:
                return entry

    return None
