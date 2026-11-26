import requests

from datetime import datetime, timezone
from unittest.mock import patch

from fastapi.testclient import TestClient

from backend.wildfire_api.main import app
from backend.wildfire_api.services.dashboard_data_service import (
    DashboardSnapshot,
)

client = TestClient(app)


def create_mock_snapshot():
    return DashboardSnapshot(
        fires=[],
        hotspots=[],
        clusters=[],
        fetched_at=datetime.now(timezone.utc),
        cwfis_fetched_at=datetime.now(timezone.utc),
        firms_fetched_at=datetime.now(timezone.utc),
        cwfis_status="success",
        firms_status="success",
    )


def test_health_endpoint():
    response = client.get("/api/v1/health/")

    assert response.status_code == 200


@patch(
    "backend.wildfire_api.services.dashboard_data_service.get_dashboard_snapshot"
)
def test_fires_endpoint(mock_snapshot):
    mock_snapshot.return_value = create_mock_snapshot()

    response = client.get("/api/v1/fires/")

    assert response.status_code == 200
    assert isinstance(response.json(), list)


@patch(
    "backend.wildfire_api.services.dashboard_data_service.get_dashboard_snapshot"
)
def test_hotspots_endpoint(mock_snapshot):
    mock_snapshot.return_value = create_mock_snapshot()

    response = client.get("/api/v1/hotspots/")

    assert response.status_code == 200
    assert isinstance(response.json(), list)


@patch(
    "backend.wildfire_api.services.dashboard_data_service.get_dashboard_snapshot"
)
def test_hotspot_clusters_endpoint(mock_snapshot):
    mock_snapshot.return_value = create_mock_snapshot()

    response = client.get("/api/v1/hotspots/clusters/")

    assert response.status_code == 200
    assert isinstance(response.json(), list)


@patch(
    "backend.wildfire_api.services.dashboard_data_service.get_dashboard_snapshot"
)
def test_analytics_endpoint(mock_snapshot):
    mock_snapshot.return_value = create_mock_snapshot()

    response = client.get("/api/v1/analytics/summary")

    assert response.status_code == 200

    data = response.json()

    assert "active_fire_count" in data
    assert "hotspot_observation_count" in data
    assert "hotspot_cluster_count" in data
    assert "observations_by_date" in data
    assert data["cwfis_status"] == "success"
    assert data["firms_status"] == "success"


@patch(
    "backend.wildfire_api.api.routes.refresh.get_dashboard_snapshot"
)
def test_refresh_endpoint(mock_snapshot):
    mock_snapshot.return_value = create_mock_snapshot()

    response = client.post("/api/v1/refresh/")

    assert response.status_code == 200

    data = response.json()

    assert data["message"] == "Dashboard data refreshed successfully"
    assert data["cwfis_status"] == "success"
    assert data["firms_status"] == "success"

    mock_snapshot.assert_called_once_with(force_refresh=True)

@patch(
    "backend.wildfire_api.api.routes.refresh.get_dashboard_snapshot"
)
def test_refresh_endpoint_external_service_error(mock_snapshot):
    mock_snapshot.side_effect = requests.RequestException(
        "NASA FIRMS service unavailable"
    )

    response = client.post("/api/v1/refresh/")

    assert response.status_code == 502
    assert "External data source request failed" in response.json()["detail"]


@patch(
    "backend.wildfire_api.api.routes.refresh.get_dashboard_snapshot"
)
def test_refresh_endpoint_unexpected_error(mock_snapshot):
    mock_snapshot.side_effect = RuntimeError(
        "Unexpected application error"
    )

    response = client.post("/api/v1/refresh/")

    assert response.status_code == 500
    assert response.json()["detail"] == "Unexpected application error"