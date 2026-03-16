"""
MCPRecorder — BuildwithAiGiri MVP #6
pytest plugin: provides the ``mcp_cassette`` fixture.

Registered automatically via the ``pytest11`` entry point in pyproject.toml.

Usage in tests::

    def test_list_pets(mcp_cassette):
        with mcp_cassette("petstore_tools", strategy="exact"):
            import httpx
            resp = httpx.post("http://localhost:7375/mcp/tools/call", json={
                "method": "tools/call",
                "params": {"name": "list_pets", "arguments": {"limit": 5}},
                "id": "t1",
            })
            assert resp.status_code == 200
"""
import contextlib
import threading
import time
from typing import Generator

import pytest

from core.config import settings


# ---------------------------------------------------------------------------
# Shared proxy instance (one per pytest session)
# ---------------------------------------------------------------------------

_proxy_started = False
_proxy_lock = threading.Lock()


def _ensure_proxy_running(port: int) -> None:
    global _proxy_started
    with _proxy_lock:
        if _proxy_started:
            return
        import uvicorn
        from mcprecorder.proxy import app as proxy_app

        config = uvicorn.Config(
            proxy_app,
            host="0.0.0.0",
            port=port,
            log_level="error",
        )
        server = uvicorn.Server(config)
        t = threading.Thread(target=server.run, daemon=True)
        t.start()
        time.sleep(0.6)
        _proxy_started = True


# ---------------------------------------------------------------------------
# Fixture
# ---------------------------------------------------------------------------

@pytest.fixture
def mcp_cassette():
    """
    Factory fixture that returns a context manager.

    Example::

        def test_something(mcp_cassette):
            with mcp_cassette("my-cassette", strategy="exact", port=7375):
                # MCP calls go to the replay proxy at localhost:<port>
                ...
    """

    @contextlib.contextmanager
    def _cassette_ctx(
        name: str,
        strategy: str = settings.match_strategy,
        port: int = settings.default_port,
    ) -> Generator[None, None, None]:
        from mcprecorder import proxy
        from mcprecorder.cassette import load

        _ensure_proxy_running(port)

        # Load and activate cassette in replay mode
        cassette = load(name)
        proxy._cassette = cassette
        proxy._mode = "replay"
        proxy._match_strategy = strategy

        try:
            yield
        finally:
            proxy._mode = "passthrough"
            proxy._cassette = None

    return _cassette_ctx
