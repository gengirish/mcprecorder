"""
MCPRecorder — BuildwithAiGiri MVP #6
FastAPI proxy server: intercepts MCP calls for record/replay.
"""
import time
import uuid
from datetime import datetime, timezone
from typing import Optional

import httpx
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from core.models import CassetteEntry, Cassette, MCPRequest, MCPResponse
from mcprecorder.cassette import find_match, save, new as new_cassette, load

app = FastAPI(title="MCPRecorder Proxy", version="1.0.0")

# ---------------------------------------------------------------------------
# Global session state (mutated by /recorder/* endpoints and RecorderSession)
# ---------------------------------------------------------------------------
_mode: str = "passthrough"          # "record" | "replay" | "passthrough"
_cassette: Optional[Cassette] = None
_target_url: str = ""
_match_strategy: str = "exact"


# ---------------------------------------------------------------------------
# MCP proxy endpoint
# ---------------------------------------------------------------------------

@app.post("/mcp/{path:path}")
async def proxy_mcp(path: str, request: Request):
    """Main proxy: forward MCP calls, record or replay as configured."""
    body = await request.json()

    # Parse as MCPRequest (best-effort; MCP JSON-RPC structure)
    params = body.get("params", {})
    tool_name = params.get("name", path)
    arguments = params.get("arguments", {})
    mcp_req = MCPRequest(
        method=body.get("method", "tools/call"),
        tool_name=tool_name,
        arguments=arguments,
        request_id=str(body.get("id", "")),
    )

    # ---- REPLAY mode -------------------------------------------------------
    if _mode == "replay" and _cassette is not None:
        entry = find_match(_cassette, mcp_req, _match_strategy)
        if entry:
            return JSONResponse(content=entry.response.result)
        # Cache miss — return a structured error
        return JSONResponse(
            status_code=404,
            content={
                "error": (
                    f"No cassette match for tool '{tool_name}' "
                    f"with args {arguments} "
                    f"(strategy='{_match_strategy}')"
                )
            },
        )

    # ---- RECORD / PASSTHROUGH: forward to real server ----------------------
    if not _target_url:
        return JSONResponse(
            status_code=503,
            content={"error": "No target MCP server configured. Start a session first."},
        )

    start = time.time()
    async with httpx.AsyncClient(timeout=30.0) as client:
        resp = await client.post(
            f"{_target_url}/{path}",
            json=body,
            headers={
                k: v for k, v in request.headers.items()
                if k.lower() not in ("host", "content-length")
            },
        )
    duration_ms = int((time.time() - start) * 1000)
    result = resp.json()

    # ---- Record the interaction --------------------------------------------
    if _mode == "record" and _cassette is not None:
        entry = CassetteEntry(
            id=str(uuid.uuid4()),
            recorded_at=datetime.now(timezone.utc).isoformat(),
            request=mcp_req,
            response=MCPResponse(
                tool_name=tool_name,
                result=result,
                duration_ms=duration_ms,
            ),
        )
        _cassette.entries.append(entry)
        save(_cassette)

    return JSONResponse(content=result)


# ---------------------------------------------------------------------------
# Recorder control endpoints
# ---------------------------------------------------------------------------

@app.post("/recorder/start")
async def start_session(
    cassette_name: str,
    target_url: str,
    mode: str = "record",
    strategy: str = "exact",
):
    """Start a record or replay session."""
    global _mode, _cassette, _target_url, _match_strategy

    _target_url = target_url
    _mode = mode
    _match_strategy = strategy

    if mode == "replay":
        _cassette = load(cassette_name)
    else:
        _cassette = new_cassette(cassette_name, target_url)

    return {
        "status": "ok",
        "mode": _mode,
        "cassette": cassette_name,
        "strategy": _match_strategy,
    }


@app.post("/recorder/stop")
async def stop_session():
    """Stop the current session and return summary."""
    global _mode, _cassette

    entries = len(_cassette.entries) if _cassette else 0
    cassette_name = _cassette.name if _cassette else None
    _mode = "passthrough"
    _cassette = None

    return {
        "status": "stopped",
        "cassette": cassette_name,
        "entries_recorded": entries,
    }


@app.get("/health")
async def health():
    """Health check — also reports current proxy state."""
    return {
        "status": "ok",
        "mode": _mode,
        "cassette": _cassette.name if _cassette else None,
        "strategy": _match_strategy,
        "target_url": _target_url or None,
    }
