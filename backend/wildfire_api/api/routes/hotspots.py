import requests

from fastapi import APIRouter, HTTPException

from backend.wildfire_api.services.dashboard_data_service import (
    get_dashboard_snapshot,
)

router = APIRouter()


@router.get("/")
def list_fire_hotspots():
    try:
        snapshot = get_dashboard_snapshot()
        return snapshot.hotspots

    except requests.RequestException as error:
        raise HTTPException(
            status_code=502,
            detail=f"NASA FIRMS request failed: {error}",
        )

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=str(error),
        )
