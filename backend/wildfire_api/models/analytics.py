
from datetime import datetime, timezone
from typing import Optional

from pydantic import BaseModel


class DailyHotspotCount(BaseModel):
    acquisition_date: str
    observation_count: int


class WildfireAnalyticsSummary(BaseModel):
    generated_at: datetime

    active_fire_count: int
    hotspot_observation_count: int
    hotspot_cluster_count: int

    largest_cluster_size: int
    highest_frp: Optional[float] = None

    observations_by_date: list[DailyHotspotCount]

    cwfis_status: str
    firms_status: str

    cwfis_fetched_at: datetime
    firms_fetched_at: datetime
