
from fastapi import FastAPI

from backend.wildfire_api.api.routes import fires, health

from backend.wildfire_api.api.routes import (
    fires,
    health,
    hotspots,
)

app = FastAPI(
    title="Wildfire Watch Canada API",
    description="Backend API for wildfire monitoring",
    version="0.1.0",
)

app.include_router(
    health.router,
    prefix="/api/v1/health",
    tags=["Health"],
)

app.include_router(
    fires.router,
    prefix="/api/v1/fires",
    tags=["Wildfires"],
)

app.include_router(
    hotspots.router,
    prefix="/api/v1/hotspots",
    tags=["Satellite Hotspots"],
)