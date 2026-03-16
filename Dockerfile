# MCPRecorder — BuildwithAiGiri MVP #6
# VCR cassettes for MCP servers
FROM python:3.11-slim

LABEL maintainer="IntelliForge AI <hello@intelliforge.tech>"
LABEL description="MCPRecorder — VCR cassettes for MCP servers"

WORKDIR /app

# Install dependencies first (layer cache)
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy source
COPY . .

# Create default cassettes directory
RUN mkdir -p /app/cassettes

# Expose proxy port
EXPOSE 7375

ENV MCPRECORDER_CASSETTES_DIR=/app/cassettes
ENV MCPRECORDER_DEFAULT_PORT=7375
ENV MCPRECORDER_MATCH_STRATEGY=exact

# Default: start the proxy server
CMD ["python", "main.py"]
