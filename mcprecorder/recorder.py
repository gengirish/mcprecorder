"""
MCPRecorder — BuildwithAiGiri MVP #6
High-level record/replay session manager.

RecorderSession wraps the proxy state and provides a clean context-manager API
that the CLI and pytest plugin both use.
"""
import asyncio
import threading
import time
from typing import Optional

import uvicorn

from core.models import Cassette
from mcprecorder import cassette as cassette_io
from core.config import settings


class RecorderSession:
    """
    Manages a single record or replay session backed by the FastAPI proxy.

    Usage (programmatic)::

        session = RecorderSession(port=7375)
        session.start_record("my-tests", target_url="http://localhost:8000")
        # ... make MCP calls through localhost:7375 ...
        session.stop()

    As a context manager::

        with RecorderSession() as session:
            session.start_replay("my-tests", strategy="exact")
            # ... run tests ...
    """

    def __init__(self, port: int = settings.default_port):
        self.port = port
        self._server_thread: Optional[threading.Thread] = None
        self._server: Optional[uvicorn.Server] = None

    # ------------------------------------------------------------------
    # Proxy lifecycle
    # ------------------------------------------------------------------

    def _run_server(self) -> None:
        """Target function for the background thread."""
        # Import here to avoid circular imports at module load time
        from mcprecorder.proxy import app

        config = uvicorn.Config(
            app,
            host="0.0.0.0",
            port=self.port,
            log_level="warning",
        )
        self._server = uvicorn.Server(config)
        self._server.run()

    def start_server(self) -> None:
        """Start the proxy in a background thread."""
        if self._server_thread and self._server_thread.is_alive():
            return  # already running
        self._server_thread = threading.Thread(
            target=self._run_server, daemon=True
        )
        self._server_thread.start()
        # Give uvicorn a moment to bind the port
        time.sleep(0.5)

    def stop_server(self) -> None:
        """Gracefully shut down the proxy."""
        if self._server:
            self._server.should_exit = True
        if self._server_thread:
            self._server_thread.join(timeout=5)

    # ------------------------------------------------------------------
    # Session control (mirrors proxy /recorder/* endpoints but in-process)
    # ------------------------------------------------------------------

    def start_record(self, cassette_name: str, target_url: str) -> Cassette:
        """Create a new cassette and switch proxy to record mode."""
        from mcprecorder import proxy

        proxy._target_url = target_url
        proxy._mode = "record"
        proxy._cassette = cassette_io.new(cassette_name, target_url)
        self.start_server()
        return proxy._cassette

    def start_replay(
        self, cassette_name: str, strategy: str = settings.match_strategy
    ) -> Cassette:
        """Load a cassette and switch proxy to replay mode."""
        from mcprecorder import proxy

        proxy._cassette = cassette_io.load(cassette_name)
        proxy._mode = "replay"
        proxy._match_strategy = strategy
        self.start_server()
        return proxy._cassette

    def stop(self) -> int:
        """Stop recording/replaying and return number of entries."""
        from mcprecorder import proxy

        entries = len(proxy._cassette.entries) if proxy._cassette else 0
        proxy._mode = "passthrough"
        proxy._cassette = None
        self.stop_server()
        return entries

    # ------------------------------------------------------------------
    # Context manager
    # ------------------------------------------------------------------

    def __enter__(self) -> "RecorderSession":
        return self

    def __exit__(self, *_) -> None:
        self.stop()
