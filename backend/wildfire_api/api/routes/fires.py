
from fastapi import APIRouter

from backend.wildfire_api.services.wildfire_service import (
    get_active_fires,
)

router = APIRouter()


@router.get("/")
def list_active_fires():
    return get_active_fires()
