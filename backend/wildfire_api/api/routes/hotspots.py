import requests

from fastapi import APIRouter, HTTPException

from backend.wildfire_api.services.firms_service import (
    get_fire_hotspots,
)

router = APIRouter()


@router.get("/")
def list_fire_hotspots():
    try:
        return get_fire_hotspots()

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
