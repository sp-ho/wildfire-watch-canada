#!/bin/sh

set -eu

echo "Starting Wildfire Watch Canada..."

# Start FastAPI backend
echo "Starting FastAPI on port 8000..."
uvicorn backend.wildfire_api.main:app \
    --host 127.0.0.1 \
    --port 8000 &

API_PID=$!

# Start Google ADK agent from backend directory
echo "Starting Google ADK agent on port 8001..."
(
    cd /app/backend
    exec adk web --host 127.0.0.1 --port 8001
) &

AGENT_PID=$!

# Stop background services when the container exits
cleanup() {
    echo "Stopping Wildfire Watch services..."
    kill "$API_PID" "$AGENT_PID" 2>/dev/null || true
}

trap cleanup EXIT INT TERM

# Start Streamlit on Cloud Run's assigned port
echo "Starting Streamlit on port ${PORT}..."

streamlit run frontend/streamlit_app/app.py \
    --server.address=0.0.0.0 \
    --server.port="${PORT}" \
    --server.headless=true
