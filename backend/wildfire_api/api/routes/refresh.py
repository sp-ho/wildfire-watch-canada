from fastapi import APIRouter, HTTPException
import requests

from backend.wildfire_api.services.dashboard_data_service import (
    get_dashboard_snapshot,
)

router = APIRouter()


@router.post("/")
def refresh_dashboard_data():
    try:
        snapshot = get_dashboard_snapshot(force_refresh=True)

        return {
            "message": "Dashboard data refreshed successfully",
            "fetched_at": snapshot.fetched_at,
            "active_fire_count": len(snapshot.fires),
            "hotspot_observation_count": len(snapshot.hotspots),
            "hotspot_cluster_count": len(snapshot.clusters),
            "cwfis_status": snapshot.cwfis_status,
            "firms_status": snapshot.firms_status,
            "cwfis_fetched_at": snapshot.cwfis_fetched_at,
            "firms_fetched_at": snapshot.firms_fetched_at,
        }

    except requests.RequestException as error:
        raise HTTPException(
            status_code=502,
            detail=f"External data source request failed: {error}",
        )

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=str(error),
        )