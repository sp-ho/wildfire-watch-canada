from unittest.mock import patch

from backend.wildfire_api.services import dashboard_data_service


def test_dashboard_snapshot_reuses_cache():

    # Reset the cache before testing
    dashboard_data_service._cached_snapshot = None
    dashboard_data_service._cache_expires_at = 0.0

    with (
        patch(
            "backend.wildfire_api.services.dashboard_data_service.get_active_fires",
            return_value=[],
        ) as mock_fires,

        patch(
            "backend.wildfire_api.services.dashboard_data_service.get_fire_hotspots",
            return_value=[],
        ) as mock_hotspots,
    ):

        # First request: fetch data
        first_snapshot = dashboard_data_service.get_dashboard_snapshot()

        # Second request: reuse cached data
        second_snapshot = dashboard_data_service.get_dashboard_snapshot()

        # Both requests should return the same snapshot
        assert first_snapshot is second_snapshot

        # External data sources should only be called once
        mock_fires.assert_called_once()
        mock_hotspots.assert_called_once()

def test_dashboard_snapshot_refreshes_after_ttl(monkeypatch):

    # Reset the cache
    dashboard_data_service._cached_snapshot = None
    dashboard_data_service._cache_expires_at = 0.0

    # Use a controllable clock instead of waiting 5 minutes
    clock = {"now": 1000.0}

    monkeypatch.setattr(
        dashboard_data_service,
        "monotonic",
        lambda: clock["now"],
    )

    with (
        patch(
            "backend.wildfire_api.services.dashboard_data_service.get_active_fires",
            return_value=[],
        ) as mock_fires,

        patch(
            "backend.wildfire_api.services.dashboard_data_service.get_fire_hotspots",
            return_value=[],
        ) as mock_hotspots,
    ):

        # First request creates the cache
        first_snapshot = dashboard_data_service.get_dashboard_snapshot()

        # Advance time beyond the 300-second TTL
        clock["now"] += 301

        # Second request should fetch fresh data
        second_snapshot = dashboard_data_service.get_dashboard_snapshot()

        assert first_snapshot is not second_snapshot

        # Both data sources should have been called twice
        assert mock_fires.call_count == 2
        assert mock_hotspots.call_count == 2

def test_dashboard_snapshot_forced_refresh():

    # Reset the cache
    dashboard_data_service._cached_snapshot = None
    dashboard_data_service._cache_expires_at = 0.0

    with (
        patch(
            "backend.wildfire_api.services.dashboard_data_service.get_active_fires",
            return_value=[],
        ) as mock_fires,

        patch(
            "backend.wildfire_api.services.dashboard_data_service.get_fire_hotspots",
            return_value=[],
        ) as mock_hotspots,
    ):

        # First request creates the cache
        first_snapshot = dashboard_data_service.get_dashboard_snapshot()

        # Force a refresh before the cache expires
        refreshed_snapshot = dashboard_data_service.get_dashboard_snapshot(
            force_refresh=True
        )

        assert first_snapshot is not refreshed_snapshot

        # Both sources should have been called twice
        assert mock_fires.call_count == 2
        assert mock_hotspots.call_count == 2

def test_failed_refresh_preserves_previous_snapshot():

    # Reset the cache
    dashboard_data_service._cached_snapshot = None
    dashboard_data_service._cache_expires_at = 0.0

    with (
        patch(
            "backend.wildfire_api.services.dashboard_data_service.get_active_fires",
            return_value=[],
        ) as mock_fires,

        patch(
            "backend.wildfire_api.services.dashboard_data_service.get_fire_hotspots",
            return_value=[],
        ) as mock_hotspots,
    ):

        # Create a valid snapshot
        original_snapshot = dashboard_data_service.get_dashboard_snapshot()

        # Expire the cache
        dashboard_data_service._cache_expires_at = 0.0

        # Simulate NASA FIRMS failure
        mock_hotspots.side_effect = RuntimeError(
            "NASA FIRMS service unavailable"
        )

        try:
            dashboard_data_service.get_dashboard_snapshot()
            assert False, "Expected refresh to fail"
        except RuntimeError as error:
            assert str(error) == "NASA FIRMS service unavailable"

        # Previous snapshot must remain unchanged
        assert dashboard_data_service._cached_snapshot is original_snapshot

        # CWFIS and NASA FIRMS were each attempted twice
        assert mock_fires.call_count == 2
        assert mock_hotspots.call_count == 2