from backend.wildfire_api.services.wildfire_service import (
    get_active_fires,
)


def get_active_fires_tool():
    """Retrieve currently reported active wildfires."""
    fires = get_active_fires()

    return [
        fire.model_dump()
        for fire in fires
    ]