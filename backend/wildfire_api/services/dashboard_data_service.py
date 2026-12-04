from dataclasses import dataclass
from datetime import datetime, timezone
from threading import Lock
from time import monotonic

from backend.wildfire_api.models.fire import Wildfire
from backend.wildfire_api.models.hotspot import FireHotspot
from backend.wildfire_api.models.hotspot_cluster import HotspotCluster

from backend.wildfire_api.services.wildfire_service import get_active_fires
from backend.wildfire_api.services.firms_service import get_fire_hotspots
from backend.wildfire_api.services.hotspot_cluster_service import (
    aggregate_hotspot_clusters,
)


# Implement in-memory cache TTL duration: 5 minutes
CACHE_TTL_SECONDS = 300


@dataclass
class DashboardSnapshot:
    fires: list[Wildfire]
    hotspots: list[FireHotspot]
    clusters: list[HotspotCluster]

    fetched_at: datetime

    cwfis_fetched_at: datetime
    firms_fetched_at: datetime

    cwfis_status: str
    firms_status: str


# Shared cache for this backend process
_cached_snapshot: DashboardSnapshot | None = None   # The caller has not requested a refresh
_cache_expires_at = 0.0                             # Cached data exists
_cache_lock = Lock()                                # Cached data has not expired


def get_dashboard_snapshot(
    force_refresh: bool = False,
) -> DashboardSnapshot:
    global _cached_snapshot, _cache_expires_at

    # Return cached data if it is still valid
    if (
        not force_refresh
        and _cached_snapshot is not None
        and monotonic() < _cache_expires_at
    ):
        return _cached_snapshot

    # Prevent multiple requests from refreshing the cache simultaneously
    with _cache_lock:

        # Check again because another request may have refreshed it
        if (
            not force_refresh
            and _cached_snapshot is not None
            and monotonic() < _cache_expires_at
        ):
            return _cached_snapshot

        # Retrieve CWFIS active fire data
        fires = get_active_fires()
        cwfis_fetched_at = datetime.now(timezone.utc)

        # Retrieve NASA FIRMS satellite observations
        hotspots = get_fire_hotspots()
        firms_fetched_at = datetime.now(timezone.utc)

        # Aggregate satellite observations into clusters
        clusters = aggregate_hotspot_clusters(hotspots)

        # Build and store a new snapshot
        snapshot = DashboardSnapshot(
            fires=fires,
            hotspots=hotspots,
            clusters=clusters,

            fetched_at=datetime.now(timezone.utc),

            cwfis_fetched_at=cwfis_fetched_at,
            firms_fetched_at=firms_fetched_at,

            cwfis_status="success",
            firms_status="success",
        )
        _cached_snapshot = snapshot
        _cache_expires_at = monotonic() + CACHE_TTL_SECONDS # use monotonic() to avoid issues with system clock changes

        return snapshot