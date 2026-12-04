FROM python:3.12-slim

# Prevent Python from buffering logs
ENV PYTHONUNBUFFERED=1
ENV PYTHONDONTWRITEBYTECODE=1

# Application configuration
ENV PYTHONPATH=/app
ENV PORT=8080

# Internal service URLs
ENV WILDFIRE_API_URL=http://127.0.0.1:8000
ENV WILDFIRE_AGENT_URL=http://127.0.0.1:8001

WORKDIR /app

# Install system dependencies and tini
RUN apt-get update && apt-get install -y --no-install-recommends \
    tini \
    && rm -rf /var/lib/apt/lists/*

# Install Python dependencies
COPY requirements.txt .
RUN python -m pip install --upgrade pip && \
    python -m pip install --no-cache-dir -r requirements.txt

# Copy application source code and data
COPY backend/ ./backend/
COPY frontend/ ./frontend/
COPY data/ ./data/

# Copy startup script
COPY start.sh .

# Make startup script executable
RUN chmod +x /app/start.sh

# Cloud Run listens on this port
EXPOSE 8080

# Start and manage all three processes
ENTRYPOINT ["/usr/bin/tini", "-g", "--"]
CMD ["/app/start.sh"]
