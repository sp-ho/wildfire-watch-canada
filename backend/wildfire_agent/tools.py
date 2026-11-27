
import os

import requests


API_BASE_URL = os.getenv(
    "WILDFIRE_API_URL",
    "http://localhost:8000",
).rstrip("/")


def _get_api_data(endpoint: str) -> dict:
    """Retrieve JSON data from the Wildfire Watch Canada API."""
    url = f"{API_BASE_URL}{endpoint}"

    try:
        response = requests.get(url, timeout=20)
        response.raise_for_status()
        data = response.json()

        return {
            "status": "success",
            "data": data,
        }

    except requests.exceptions.RequestException as exc:
        return {
            "status": "error",
            "message": (
                "The wildfire API is currently unavailable."
            ),
            "details": str(exc),
        }

    except ValueError:
        return {
            "status": "error",
            "message": "The API returned an invalid JSON response.",
        }


def get_active_fires() -> dict:
    """Retrieve reported wildfire records from the CWFIS API."""
    return _get_api_data("/api/v1/fires/")


def get_hotspot_clusters() -> dict:
    """Retrieve aggregated satellite hotspot clusters from NASA FIRMS."""
    return _get_api_data("/api/v1/hotspots/clusters/")


def get_wildfire_analytics() -> dict:
    """Retrieve wildfire dashboard analytics and activity summaries."""
    return _get_api_data("/api/v1/analytics/summary")
