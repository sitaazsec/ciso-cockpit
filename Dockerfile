# ---------------------------------------------------------------------------
# CISO Cockpit — Starter Dockerfile
# Full Docker Compose orchestration is Sprint 5 work.
# This image is sufficient to run the dashboard standalone.
# ---------------------------------------------------------------------------
FROM python:3.11-slim

WORKDIR /app

# Install uv
RUN pip install --no-cache-dir uv

# Copy dependency manifest first so Docker layer-caches the install
COPY pyproject.toml .

# Install runtime dependencies only (no dev extras)
RUN uv sync --no-dev

# Copy application source
COPY . .

# Expose Dash default port
EXPOSE 8050

# Run the dashboard
CMD ["uv", "run", "python", "-m", "app.main"]
