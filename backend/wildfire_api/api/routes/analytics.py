from fastapi import APIRouter

from backend.wildfire_api.services.analytics_service import (
    get_wildfire_analytics_summary,
)

router = APIRouter()


@router.get("/summary")
def get_analytics_summary():
    return get_wildfire_analytics_summary()
