from backend.wildfire_api.models.hotspot import FireHotspot
from backend.wildfire_api.services.hotspot_cluster_service import (
    aggregate_hotspot_clusters,
)


def create_hotspot(
    latitude,
    longitude,
    cluster_id,
    frp,
):
    return FireHotspot(
        latitude=latitude,
        longitude=longitude,
        acquisition_date="2026-11-26",
        acquisition_time="1530",
        satellite="N",
        instrument="VIIRS",
        confidence="high",
        frp=frp,
        cluster_id=cluster_id,
        cluster_size=2,
        cluster_latitude=latitude,
        cluster_longitude=longitude,
    )


def test_aggregate_hotspot_clusters():

    hotspots = [
        create_hotspot(45.0, -73.0, "cluster-1", 10.0),
        create_hotspot(45.1, -73.1, "cluster-1", 20.0),
        create_hotspot(46.0, -74.0, "cluster-2", 5.0),
    ]

    clusters = aggregate_hotspot_clusters(hotspots)

    assert len(clusters) == 2

    first_cluster = next(
        cluster for cluster in clusters
        if cluster.cluster_id == "cluster-1"
    )

    assert first_cluster.hotspot_count == 2
    assert first_cluster.max_frp == 20.0
    assert first_cluster.avg_frp == 15.0


def test_aggregate_empty_hotspots():

    clusters = aggregate_hotspot_clusters([])

    assert clusters == []


def test_aggregate_cluster_without_frp():

    hotspots = [
        create_hotspot(45.0, -73.0, "cluster-3", None),
        create_hotspot(45.1, -73.1, "cluster-3", None),
    ]

    clusters = aggregate_hotspot_clusters(hotspots)

    assert len(clusters) == 1
    assert clusters[0].hotspot_count == 2
    assert clusters[0].max_frp is None
    assert clusters[0].avg_frp is None