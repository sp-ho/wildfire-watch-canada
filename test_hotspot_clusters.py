
from backend.wildfire_api.services.firms_service import (
    get_fire_hotspots,
)

from backend.wildfire_api.services.hotspot_cluster_service import (
    aggregate_hotspot_clusters,
)


hotspots = get_fire_hotspots()

clusters = aggregate_hotspot_clusters(hotspots)

print("Original hotspot records:", len(hotspots))
print("Aggregated clusters:", len(clusters))

if clusters:
    print("First cluster:")
    print(clusters[0].model_dump())
