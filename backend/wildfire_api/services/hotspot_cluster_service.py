
from collections import defaultdict

from backend.wildfire_api.models.hotspot import FireHotspot
from backend.wildfire_api.models.hotspot_cluster import HotspotCluster


def aggregate_hotspot_clusters(
    hotspots: list[FireHotspot],
) -> list[HotspotCluster]:

    if not hotspots:
        return []

    clusters = defaultdict(list)

    # Group observations by their cluster ID
    for hotspot in hotspots:
        clusters[hotspot.cluster_id].append(hotspot)

    cluster_summaries = []

    # Create one summary for each cluster
    for cluster_id, members in clusters.items():

        first_hotspot = members[0]

        # Only include FRP values that are available
        frp_values = [
            hotspot.frp
            for hotspot in members
            if hotspot.frp is not None
        ]

        max_frp = max(frp_values) if frp_values else None

        avg_frp = (
            sum(frp_values) / len(frp_values)
            if frp_values
            else None
        )

        cluster = HotspotCluster(
            cluster_id=cluster_id,
            acquisition_date=first_hotspot.acquisition_date,
            latitude=first_hotspot.cluster_latitude,
            longitude=first_hotspot.cluster_longitude,
            hotspot_count=len(members),
            max_frp=max_frp,
            avg_frp=avg_frp,
        )

        cluster_summaries.append(cluster)

    return cluster_summaries
