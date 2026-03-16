"""
MCPRecorder — BuildwithAiGiri MVP #6
Core Pydantic models for MCP request/response and cassette format.
"""
from pydantic import BaseModel
from typing import Any, Optional


class MCPRequest(BaseModel):
    method: str               # e.g. "tools/call"
    tool_name: str            # e.g. "get_pet"
    arguments: dict[str, Any]
    request_id: Optional[str] = None


class MCPResponse(BaseModel):
    tool_name: str
    result: Any
    error: Optional[str] = None
    duration_ms: int


class CassetteEntry(BaseModel):
    id: str
    recorded_at: str
    request: MCPRequest
    response: MCPResponse


class Cassette(BaseModel):
    name: str
    version: str = "1.0"
    created_at: str
    mcp_server_url: str
    entries: list[CassetteEntry] = []
