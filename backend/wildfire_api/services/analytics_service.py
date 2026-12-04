import logging

logger = logging.getLogger(__name__)

from collections import Counter
from datetime import datetime, timezone

from backend.wildfire_api.models.analytics import (
    DailyHotspotCount,
    WildfireAnalyticsSummary,
)
from backend.wildfire_api.services.dashboard_data_service import (
    get_dashboard_snapshot,
)

def get_wildfire_analytics_summary():
    snapshot = get_dashboard_snapshot()

    fires = snapshot.fires
    hotspots = snapshot.hotspots
    clusters = snapshot.clusters

    # Count the number of hotspot observations for each acquisition date
    date_counts = Counter(
        hotspot.acquisition_date
        for hotspot in hotspots
    )

    # Convert the resulting dictionary into a list of DailyHotspotCount objects, sorted by date
    # produce a structured data format that can be easily consumed by the frontend for visualization
    daily_counts = [
        DailyHotspotCount(
            acquisition_date=acquisition_date,
            observation_count=count,
        )
        for acquisition_date, count in sorted(date_counts.items())
    ]

    largest_cluster_size = max(
        (cluster.hotspot_count for cluster in clusters),
        default=0,
    )

    frp_values = [
        hotspot.frp
        for hotspot in hotspots
        if hotspot.frp is not None
    ]

    highest_frp = max(frp_values) if frp_values else None

    return WildfireAnalyticsSummary(
        generated_at=datetime.now(timezone.utc),
        active_fire_count=len(fires),
        hotspot_observation_count=len(hotspots),
        hotspot_cluster_count=len(clusters),
        largest_cluster_size=largest_cluster_size,
        highest_frp=highest_frp,
        observations_by_date=daily_counts,
        cwfis_status=snapshot.cwfis_status,
        firms_status=snapshot.firms_status,
        cwfis_fetched_at=snapshot.cwfis_fetched_at,
        firms_fetched_at=snapshot.firms_fetched_at,
    )