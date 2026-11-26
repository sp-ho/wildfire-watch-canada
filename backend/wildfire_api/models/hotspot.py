
from pydantic import BaseModel
from typing import Optional


class FireHotspot(BaseModel):
    latitude: float
    longitude: float
    acquisition_date: str
    acquisition_time: str

    satellite: Optional[str] = None
    instrument: Optional[str] = None
    confidence: Optional[str] = None
    brightness: Optional[float] = None
    frp: Optional[float] = None
    daynight: Optional[str] = None

    source: str = "NASA FIRMS"

    cluster_id: Optional[str] = None
    cluster_size: Optional[int] = None
    cluster_latitude: Optional[float] = None
    cluster_longitude: Optional[float] = None
