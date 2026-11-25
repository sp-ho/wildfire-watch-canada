
import os
import requests

from dotenv import load_dotenv

from backend.wildfire_api.models.fire import Wildfire

load_dotenv()

CWFIS_WFS_URL = os.getenv(
    "CWFIS_WFS_URL",
    "https://geoserver.cwfif.nrcan.gc.ca/geoserver/ows",
)

CWFIS_LAYER = os.getenv(
    "CWFIS_LAYER",
    "public:cwfif_national_activefires",
)


def first_value(properties: dict, candidates: list[str]):
    """Return the first non-empty property matching a candidate name."""
    for candidate in candidates:
        value = properties.get(candidate)
        if value is not None and value != "":
            return value
    return None


def get_active_fires() -> list[Wildfire]:
    params = {
        "service": "WFS",
        "version": "2.0.0",
        "request": "GetFeature",
        "typeNames": CWFIS_LAYER,
        "outputFormat": "application/json",
        "srsName": "CRS:84",
        "count": 1000,
    }

    response = requests.get(
        CWFIS_WFS_URL,
        params=params,
        timeout=30,
    )
    response.raise_for_status()

    geojson = response.json()
    fires = []

    for feature in geojson.get("features", []):
        properties = feature.get("properties") or {}
        geometry = feature.get("geometry") or {}

        coordinates = geometry.get("coordinates")

        if geometry.get("type") != "Point" or not coordinates:
            continue

        longitude, latitude = coordinates[:2]

        fire_id = (
            first_value(
                properties,
                ["fire_id", "fire_number", "id", "OBJECTID"],
            )
            or feature.get("id")
        )

        if fire_id is None:
            continue

        fire = Wildfire(
            fire_id=str(fire_id),
            name=first_value(
                properties,
                ["fire_name", "name", "incident_name"],
            ),
            latitude=float(latitude),
            longitude=float(longitude),
            province=first_value(
                properties,
                ["province", "province_name", "jurisdiction"],
            ),
            status=first_value(
                properties,
                ["fire_status", "status", "stage_of_control"],
            ),
            area_hectares=first_value(
                properties,
                ["fire_size", "size_ha", "area_ha", "fire_area_ha"],
            ),
            source="CWFIS",
        )

        fires.append(fire)

    return fires


# from backend.wildfire_api.models.fire import Wildfire


# def get_active_fires() -> list[Wildfire]:
#     """
#     Retrieve and normalize active wildfire data.

#     CWFIS integration will be added in a later step.
#     """

#     return [
#         Wildfire(
#             fire_id="demo-001",
#             name="Demo Wildfire",
#             latitude=56.0,
#             longitude=-123.0,
#             province="British Columbia",
#             status="Demo",
#             area_hectares=None,
#             source="Demo data",
#         )
#     ]
