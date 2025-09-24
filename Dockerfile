FROM python:3.11-slim

# Set working directory
WORKDIR /app

# Copy dependency files
COPY pyproject.toml ./

# Install dependencies
RUN pip install --no-cache-dir -e .

# Copy application source
COPY . .

# Default command to start MCP server
CMD ["python", "mcp-allure-server.py"]
