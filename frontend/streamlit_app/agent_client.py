
import os
import requests
import uuid


ADK_BASE_URL = os.getenv(
    "ADK_BASE_URL",
    "http://localhost:8001",
).rstrip("/")

APP_NAME = "wildfire_agent" # folder containing the agent.py file
USER_ID = "wildfire_dashboard_user"


def create_session():
    """Create a new ADK session for the dashboard user."""
    session_id = str(uuid.uuid4())

    url = (
        f"{ADK_BASE_URL}/apps/{APP_NAME}"
        f"/users/{USER_ID}/sessions/{session_id}"
    )

    response = requests.post(url, json={}, timeout=20)
    response.raise_for_status()

    return session_id


def send_message(session_id: str, message: str):
    """Send a message to the ADK agent and return its response."""
    url = f"{ADK_BASE_URL}/run"

    payload = {
        "app_name": APP_NAME,
        "user_id": USER_ID,
        "session_id": session_id,
        "new_message": {
            "role": "user",
            "parts": [
                {"text": message}
            ],
        },
    }

    response = requests.post(url, json=payload, timeout=120)
    response.raise_for_status()

    events = response.json()

    # Collect text from the agent's response events.
    text_parts = []

    for event in events:
        content = event.get("content", {})
        for part in content.get("parts", []):
            text = part.get("text")
            if text:
                text_parts.append(text)

    return "\n".join(text_parts).strip()
