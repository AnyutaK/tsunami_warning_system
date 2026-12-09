
from pydantic import BaseModel
from datetime import datetime
from typing import Optional


class Earthquake(BaseModel):
    id: str
    magnitude: float
    magnitude_type: Optional[str] = None
    location: Optional[str] = None
    latitude: float
    longitude: float
    depth_km: float
    time: datetime
    tsunami_flag: Optional[int] = None
    significance: Optional[int] = None
    status: Optional[str] = None
    source: str = "USGS"
    url: Optional[str] = None
