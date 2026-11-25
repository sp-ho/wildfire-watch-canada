
from pydantic import BaseModel
from typing import Optional


class Wildfire(BaseModel):
    fire_id: str
    name: Optional[str] = None
    latitude: float
    longitude: float
    province: Optional[str] = None
    status: Optional[str] = None
    area_hectares: Optional[float] = None
    source: str
