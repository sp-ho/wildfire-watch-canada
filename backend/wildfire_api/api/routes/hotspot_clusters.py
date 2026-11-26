from fastapi import APIRouter

from backend.wildfire_api.services.dashboard_data_service import (
    get_dashboard_snapshot,
)

router = APIRouter()


@router.get("/")
def get_hotspot_clusters():
    snapshot = get_dashboard_snapshot()
    return snapshot.clusters