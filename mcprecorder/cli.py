"""
MCPRecorder — BuildwithAiGiri MVP #6
CLI entry point: record, replay, list, inspect, clean.
"""
import sys
import time
from pathlib import Path

import typer
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.text import Text

app = typer.Typer(
    name="mcprecorder",
    help="MCPRecorder — VCR cassettes for MCP servers. Record once, replay forever.",
    add_completion=False,
)
console = Console()

BRANDING = "[bold cyan]MCPRecorder[/] [dim]— BuildwithAiGiri MVP #6[/]"


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _cassettes_dir() -> Path:
    from core.config import settings
    return settings.cassettes_path


def _start_proxy(port: int) -> None:
    """Launch uvicorn in a daemon thread (called by record/replay commands)."""
    import threading
    import uvicorn
    from mcprecorder.proxy import app as proxy_app

    config = uvicorn.Config(
        proxy_app,
        host="0.0.0.0",
        port=port,
        log_level="warning",
    )
    server = uvicorn.Server(config)
    t = threading.Thread(target=server.run, daemon=True)
    t.start()
    time.sleep(0.6)  # let uvicorn bind the port


# ---------------------------------------------------------------------------
# Commands
# ---------------------------------------------------------------------------

@app.command()
def record(
    cassette: str = typer.Argument(..., help="Cassette name (e.g. 'my-api-tests')"),
    target: str = typer.Option(..., "--target", "-t", help="Real MCP server URL"),
    port: int = typer.Option(7375, "--port", "-p", help="Proxy port to listen on"),
    output: str = typer.Option("./cassettes", "--output", "-o", help="Cassettes directory"),
):
    """
    Start recording MCP calls. Route your MCP client to localhost:<port>/mcp/...

    All calls are forwarded to --target and saved to cassettes/<cassette>.json.
    Press Ctrl-C to stop and finalise the cassette.
    """
    import os
    os.environ.setdefault("MCPRECORDER_CASSETTES_DIR", output)

    # Re-import config after env is set so cassette path is correct
    from core.config import settings as cfg
    from mcprecorder import proxy

    proxy._target_url = target
    proxy._mode = "record"

    from mcprecorder.cassette import new as new_cassette
    proxy._cassette = new_cassette(cassette, target)

    console.print(Panel(
        f"{BRANDING}\n\n"
        f"[bold green]Recording[/] → [bold]{cassette}[/]\n"
        f"Target   : {target}\n"
        f"Proxy    : http://localhost:{port}/mcp/...\n"
        f"Cassette : {output}/{cassette}.json\n\n"
        "[dim]Route your MCP client to the proxy URL above.\n"
        "Press [bold]Ctrl-C[/] to stop recording.[/]",
        title="MCPRecorder",
    ))

    _start_proxy(port)

    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        from mcprecorder.cassette import save
        if proxy._cassette:
            saved_path = save(proxy._cassette)
            entries = len(proxy._cassette.entries)
            console.print(f"\n[bold green]Done![/] Recorded {entries} interaction(s) → {saved_path}")
        proxy._mode = "passthrough"
        proxy._cassette = None


@app.command()
def replay(
    cassette: str = typer.Argument(..., help="Cassette name to replay"),
    port: int = typer.Option(7375, "--port", "-p", help="Proxy port to listen on"),
    strategy: str = typer.Option(
        "exact", "--strategy", "-s", help="Matching strategy: exact | fuzzy | method-only"
    ),
):
    """
    Replay a recorded cassette. No real MCP server needed.

    Starts the proxy in replay mode so your MCP client hits the cassette
    instead of a live server.  Press Ctrl-C to stop.
    """
    from mcprecorder import proxy
    from mcprecorder.cassette import load

    try:
        cas = load(cassette)
    except FileNotFoundError as exc:
        console.print(f"[bold red]Error:[/] {exc}")
        raise typer.Exit(1)

    proxy._cassette = cas
    proxy._mode = "replay"
    proxy._match_strategy = strategy

    console.print(Panel(
        f"{BRANDING}\n\n"
        f"[bold yellow]Replaying[/] → [bold]{cassette}[/]\n"
        f"Entries  : {len(cas.entries)}\n"
        f"Strategy : {strategy}\n"
        f"Proxy    : http://localhost:{port}/mcp/...\n\n"
        "[dim]Route your MCP client to the proxy URL above.\n"
        "Press [bold]Ctrl-C[/] to stop.[/]",
        title="MCPRecorder",
    ))

    _start_proxy(port)

    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        proxy._mode = "passthrough"
        proxy._cassette = None
        console.print("\n[bold]Replay stopped.[/]")


@app.command(name="list")
def list_cassettes():
    """List all available cassettes in the cassettes directory."""
    from mcprecorder.cassette import load

    cassette_dir = _cassettes_dir()
    files = sorted(cassette_dir.glob("*.json")) if cassette_dir.exists() else []

    if not files:
        console.print(f"[dim]No cassettes found in {cassette_dir}[/]")
        return

    table = Table(title=f"{BRANDING} — Cassettes", show_lines=True)
    table.add_column("Name", style="bold cyan")
    table.add_column("Entries", justify="right")
    table.add_column("Server URL")
    table.add_column("Created At")
    table.add_column("Version")

    for f in files:
        try:
            cas = load(f.stem)
            table.add_row(
                cas.name,
                str(len(cas.entries)),
                cas.mcp_server_url,
                cas.created_at[:19].replace("T", " "),
                cas.version,
            )
        except Exception as exc:
            table.add_row(f.stem, "?", f"[red]Error: {exc}[/]", "", "")

    console.print(table)


@app.command()
def inspect(cassette: str = typer.Argument(..., help="Cassette name to inspect")):
    """Show all recorded interactions in a cassette."""
    from mcprecorder.cassette import load

    try:
        cas = load(cassette)
    except FileNotFoundError as exc:
        console.print(f"[bold red]Error:[/] {exc}")
        raise typer.Exit(1)

    console.print(Panel(
        f"[bold cyan]{cas.name}[/]  v{cas.version}\n"
        f"Server   : {cas.mcp_server_url}\n"
        f"Created  : {cas.created_at}\n"
        f"Entries  : {len(cas.entries)}",
        title="Cassette Info",
    ))

    table = Table(show_lines=True, title="Recorded Interactions")
    table.add_column("#", justify="right", style="dim")
    table.add_column("Tool", style="bold")
    table.add_column("Arguments")
    table.add_column("Duration (ms)", justify="right")
    table.add_column("Error?")
    table.add_column("Recorded At")

    for i, entry in enumerate(cas.entries, 1):
        table.add_row(
            str(i),
            entry.request.tool_name,
            str(entry.request.arguments),
            str(entry.response.duration_ms),
            "[red]YES[/]" if entry.response.error else "[green]no[/]",
            entry.recorded_at[:19].replace("T", " "),
        )

    console.print(table)


@app.command()
def clean(cassette: str = typer.Argument(..., help="Cassette name to delete")):
    """Delete a cassette file."""
    cassette_dir = _cassettes_dir()
    path = cassette_dir / f"{cassette}.json"

    if not path.exists():
        console.print(f"[bold red]Error:[/] Cassette '{cassette}' not found at {path}")
        raise typer.Exit(1)

    confirmed = typer.confirm(f"Delete cassette '{cassette}' at {path}?")
    if confirmed:
        path.unlink()
        console.print(f"[bold green]Deleted[/] {path}")
    else:
        console.print("Aborted.")


if __name__ == "__main__":
    app()
