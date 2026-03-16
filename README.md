# MCPRecorder

**VCR cassettes for MCP servers — record once, replay forever**

> BuildwithAiGiri MVP #6 | Built by [IntelliForge AI](https://www.intelliforge.tech/)
> Join the community: [WhatsApp](https://chat.whatsapp.com/LDqzLHYMlhg9GiO0yRrUOS?mode=gi_t)

---

## Why MCPRecorder?

Testing AI agents that call **MCP (Model Context Protocol)** servers requires live servers running during every test run. That means:

- Slow CI — every test waits for real HTTP round-trips
- Expensive — you burn API quota on every `pytest` run
- Flaky — tests fail when the upstream MCP server is down

**MCPRecorder solves this the VCR way**: record real interactions once, commit the cassette JSON to git, replay them in CI forever — no live server needed.

---

## Quick Start

```bash
pip install mcprecorder
```

### Record

```bash
# Start recording — route your MCP client to localhost:7375
mcprecorder record my-tests --target http://localhost:8000

# ... run your agent / MCP client, all calls are saved ...
# Press Ctrl-C to stop

# Result: cassettes/my-tests.json (human-readable, git-committable)
```

### Replay (no real server needed)

```bash
mcprecorder replay my-tests
# Proxy runs on localhost:7375 — all calls served from the cassette
```

### Other commands

```bash
mcprecorder list                  # list all cassettes
mcprecorder inspect my-tests      # show recorded interactions
mcprecorder clean my-tests        # delete a cassette
```

---

## pytest Integration

MCPRecorder ships as a **pytest plugin** (auto-registered via `pytest11` entry point).

```python
# tests/test_my_agent.py

def test_list_pets(mcp_cassette):
    """No real MCP server needed — plays back from cassette."""
    with mcp_cassette("petstore_tools", strategy="exact"):
        import httpx
        resp = httpx.post("http://localhost:7375/mcp/tools/call", json={
            "method": "tools/call",
            "params": {"name": "list_pets", "arguments": {"limit": 5}},
            "id": "t1",
        })
        data = resp.json()
        assert len(data) == 5
        assert data[0]["name"] == "Fido"
```

```bash
pytest tests/          # no MCP server needed!
```

---

## Cassette Format

Cassettes are **human-readable JSON**, safe to commit to git:

```json
{
  "name": "petstore_tools",
  "version": "1.0",
  "created_at": "2026-03-16T00:00:00+00:00",
  "mcp_server_url": "http://localhost:8000",
  "_recorded_by": "Recorded by MCPRecorder — BuildwithAiGiri MVP #6",
  "entries": [
    {
      "id": "a1b2c3d4-...",
      "recorded_at": "2026-03-16T00:01:00+00:00",
      "request": {
        "method": "tools/call",
        "tool_name": "list_pets",
        "arguments": {"limit": 5},
        "request_id": "req-001"
      },
      "response": {
        "tool_name": "list_pets",
        "result": [{"id": "1", "name": "Fido", "tag": "dog"}],
        "error": null,
        "duration_ms": 42
      }
    }
  ]
}
```

---

## Match Strategies

Control how the proxy finds a cassette entry for an incoming request:

| Strategy | Behaviour |
|---|---|
| `exact` (default) | `tool_name` **and** `arguments` must match exactly |
| `fuzzy` | `tool_name` must match; all **recorded** args must appear in the request (request may have extras) |
| `method-only` | Match on `tool_name` only — ignore arguments entirely |

```bash
mcprecorder replay my-tests --strategy fuzzy
```

```python
with mcp_cassette("my-tests", strategy="method-only"):
    ...
```

---

## Configuration

Copy `.env.example` to `.env`:

```env
MCPRECORDER_CASSETTES_DIR=./cassettes
MCPRECORDER_DEFAULT_PORT=7375
MCPRECORDER_MATCH_STRATEGY=exact
```

---

## Proxy API

The proxy exposes a small control API alongside the MCP pass-through:

| Endpoint | Method | Description |
|---|---|---|
| `/mcp/{path}` | POST | MCP proxy (record / replay / passthrough) |
| `/recorder/start` | POST | Begin a record or replay session |
| `/recorder/stop` | POST | End the current session |
| `/health` | GET | Health check + current state |

---

## Docker

```bash
docker build -t mcprecorder .
docker run -p 7375:7375 -v $(pwd)/cassettes:/app/cassettes mcprecorder
```

---

## Works Great with MCPForge

**MCPForge** (BuildwithAiGiri MVP #4) generates MCP servers from OpenAPI specs.
**MCPRecorder** records their interactions and replays them in CI — zero live server required.

Workflow:
1. Generate your MCP server with MCPForge
2. Record a cassette with MCPRecorder during development
3. Commit the cassette JSON to git
4. CI replays the cassette — fast, free, deterministic

---

## Project Structure

```
mcprecorder/
├── mcprecorder/         # Core package
│   ├── cli.py           # Typer CLI
│   ├── proxy.py         # FastAPI proxy
│   ├── cassette.py      # Cassette I/O + matching
│   ├── matcher.py       # Standalone match strategies
│   └── recorder.py      # Session manager
├── core/
│   ├── models.py        # Pydantic models
│   └── config.py        # Settings
├── pytest_plugin/
│   └── plugin.py        # mcp_cassette fixture
├── examples/
│   ├── cassettes/       # Pre-recorded example cassette
│   └── test_with_cassette.py
├── tests/               # Unit tests
├── main.py              # python main.py → starts proxy
└── requirements.txt
```

---

## Built By

**IntelliForge AI** — [https://www.intelliforge.tech/](https://www.intelliforge.tech/)

Join the BuildwithAiGiri WhatsApp community: [https://chat.whatsapp.com/LDqzLHYMlhg9GiO0yRrUOS?mode=gi_t](https://chat.whatsapp.com/LDqzLHYMlhg9GiO0yRrUOS?mode=gi_t)

---

*MCPRecorder — BuildwithAiGiri MVP #6*
