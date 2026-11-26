
from pydantic import BaseModel
from typing import Optional


class HotspotCluster(BaseModel):
    cluster_id: str
    acquisition_date: str

    latitude: float
    longitude: float

    hotspot_count: int

    max_frp: Optional[float] = None
    avg_frp: Optional[float] = None

    source: str = "NASA FIRMS"
