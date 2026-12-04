import os
import logging
import requests

from datetime import datetime, timezone
from dotenv import load_dotenv

from backend.wildfire_api.models.fire import Wildfire

load_dotenv()

logger = logging.getLogger(__name__)

CWFIS_WFS_URL = os.getenv(
    "CWFIS_WFS_URL",
    "https://geoserver.cwfif.nrcan.gc.ca/geoserver/ows"
)

CWFIS_LAYER = os.getenv(
    "CWFIS_LAYER",
    "public:cwfif_national_activefires"
)

PAGE_SIZE = 1000
MAX_PAGES = 100


def get_active_fires() -> list[Wildfire]:

    # Generate the current UTC timestamp.
    current_time = datetime.now(timezone.utc).strftime(
        "%Y-%m-%dT%H:%M:%SZ"
    )

    # Retrieve currently valid active wildfire records.
    cql_filter = (
        f"record_start <= {current_time} "
        f"AND record_end > {current_time} "
        "AND stage_of_control_status IN ('OC', 'BH', 'UC')"
    )

    params = {
        "service": "WFS",
        "version": "2.0.0",
        "request": "GetFeature",
        "typeNames": CWFIS_LAYER,
        "outputFormat": "application/json",
        "srsName": "CRS:84",
        "CQL_FILTER": cql_filter,
        "sortBy": "id A",
        "count": PAGE_SIZE,
    }

    fires = []
    seen_ids = set()
    start_index = 0
    skipped_rows = 0

    logger.info(
        "Retrieving active CWFIS wildfires at %s",
        current_time,
    )

    for page in range(MAX_PAGES):

        params["startIndex"] = start_index

        response = requests.get(
            CWFIS_WFS_URL,
            params=params,
            timeout=30,
        )

        response.raise_for_status()

        geojson = response.json()

        features = geojson.get("features")

        if not isinstance(features, list):
            raise RuntimeError(
                "Invalid GeoJSON response from CWFIS."
            )

        total_matched = geojson.get("numberMatched")

        try:
            total_matched = int(total_matched)
        except (ValueError, TypeError):
            total_matched = None

        logger.info(
            "CWFIS page %s: returned=%s, matched=%s",
            page + 1,
            len(features),
            total_matched,
        )

        if not features:
            if (
                total_matched is not None
                and start_index < total_matched
            ):
                raise RuntimeError(
                    "CWFIS returned an incomplete dataset."
                )
            break

        for feature in features:

            properties = feature.get("properties") or {}
            geometry = feature.get("geometry") or {}

            # Use the national incident identifier.
            fire_id = properties.get("national_fire_id")

            if not fire_id:
                skipped_rows += 1
                continue

            if fire_id in seen_ids:
                continue

            coordinates = geometry.get("coordinates")

            if (
                geometry.get("type") != "Point"
                or not isinstance(coordinates, (list, tuple))
                or len(coordinates) < 2
            ):
                skipped_rows += 1
                continue

            try:
                longitude = float(coordinates[0])
                latitude = float(coordinates[1])

                if not (
                    -90 <= latitude <= 90
                    and -180 <= longitude <= 180
                ):
                    skipped_rows += 1
                    continue

                fire = Wildfire(
                    fire_id=str(fire_id),
                    name=None,
                    latitude=latitude,
                    longitude=longitude,
                    province=properties.get("agency_code"),
                    status=properties.get(
                        "stage_of_control_status"
                    ),
                    area_hectares=properties.get("fire_size"),
                    source="CWFIS",
                )

                fires.append(fire)
                seen_ids.add(fire_id)

            except (ValueError, TypeError):
                skipped_rows += 1
                continue

        start_index += len(features)

        if (
            total_matched is not None
            and start_index >= total_matched
        ):
            break

    else:
        raise RuntimeError(
            "CWFIS pagination exceeded the maximum page limit."
        )

    logger.info(
        "CWFIS retrieval completed. "
        "Unique active fires=%s, skipped records=%s",
        len(fires),
        skipped_rows,
    )

    return fires