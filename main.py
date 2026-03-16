"""
MCPRecorder — BuildwithAiGiri MVP #6
Entry point: python main.py starts the MCPRecorder proxy server.

For the CLI use:  mcprecorder record <cassette> --target <url>
"""
import uvicorn
from core.config import settings

if __name__ == "__main__":
    print(
        "MCPRecorder Proxy — BuildwithAiGiri MVP #6\n"
        "https://www.intelliforge.tech/\n"
        f"Listening on http://0.0.0.0:{settings.default_port}\n"
        "Health: http://localhost:{port}/health\n"
        "Use POST /recorder/start to begin a session.\n".format(
            port=settings.default_port
        )
    )
    uvicorn.run(
        "mcprecorder.proxy:app",
        host="0.0.0.0",
        port=settings.default_port,
        reload=False,
        log_level="info",
    )
