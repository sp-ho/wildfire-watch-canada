import csv
import io
import json
import os
import logging
from collections import defaultdict
from functools import lru_cache
from pathlib import Path

import numpy as np
import requests
from dotenv import load_dotenv
from shapely.geometry import Point, shape
from sklearn.cluster import DBSCAN

from backend.wildfire_api.models.hotspot import FireHotspot

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)

load_dotenv()

NASA_FIRMS_BASE_URL = (
    "https://firms.modaps.eosdis.nasa.gov/usfs/api/area/csv"
)

NASA_FIRMS_MAP_KEY = os.getenv("NASA_FIRMS_MAP_KEY")
NASA_FIRMS_SOURCE = os.getenv(
    "NASA_FIRMS_SOURCE",
    "VIIRS_NOAA21_NRT", # Satellite source
)
NASA_FIRMS_DAY_RANGE = int(
    os.getenv("NASA_FIRMS_DAY_RANGE", "5") # Data of last 5 days
)

# Approximate bounding box covering Canada:
# west, south, east, north
CANADA_BBOX = "-141,41,-52,84"

# --------------------------------------------------
# Canada geographic boundary
# --------------------------------------------------

# Cache it so only need to run the folowing once:
# - reading the geojson file
# - parsing the json
# - search for Canada
# - create shapely geometry
@lru_cache(maxsize=1) 
def get_canada_geometry():
    """
    Load Canada's geographic boundary from GeoJSON.
    Cache it so the file is only loaded once.
    """

    project_root = Path(__file__).resolve().parents[3]

    boundary_file = (
        project_root
        / "data"
        / "boundaries"
        / "countries.geojson"
    )

    if not boundary_file.exists():
        raise FileNotFoundError(
            f"Canada boundary file not found: {boundary_file}"
        )

    with boundary_file.open("r", encoding="utf-8") as file:
        geojson = json.load(file)

    for feature in geojson["features"]:
        properties = feature.get("properties", {})

        if properties.get("ISO3166-1-Alpha-3") == "CAN":
            return shape(feature["geometry"])

    raise RuntimeError(
        "Canada boundary was not found in the GeoJSON file."
    )

def filter_hotspots_to_canada(hotspots):
    """
    Keep only NASA FIRMS hotspots located
    within Canada's geographic boundary.
    """

    canada_geometry = get_canada_geometry()

    filtered_hotspots = []

    # Convert each hotspot into a geographical point
    for hotspot in hotspots:
        point = Point(
            hotspot.longitude,
            hotspot.latitude,
        )
        # Check if the geographical point is within Canada
        if canada_geometry.covers(point):
            filtered_hotspots.append(hotspot)

    return filtered_hotspots

def optional_float(value):
    """Convert a CSV value to float, or return None."""
    if value is None or value.strip() == "":
        return None

    try:
        return float(value)
    except ValueError:
        return None


def get_fire_hotspots() -> list[FireHotspot]:
    logger.info("get_fire_hotspots() was called")
    if not NASA_FIRMS_MAP_KEY:
        raise RuntimeError(
            "NASA_FIRMS_MAP_KEY is missing from the .env file."
        )

    if not 1 <= NASA_FIRMS_DAY_RANGE <= 5:
        raise ValueError(
            "NASA_FIRMS_DAY_RANGE must be between 1 and 5."
        )

    url = (
        f"{NASA_FIRMS_BASE_URL}/"
        f"{NASA_FIRMS_MAP_KEY}/"
        f"{NASA_FIRMS_SOURCE}/"
        f"{CANADA_BBOX}/"
        f"{NASA_FIRMS_DAY_RANGE}"
    )

   
    response = requests.get(url, timeout=60)

    # print("\n===== NASA FIRMS DEBUG =====")
    # print("HTTP status:", response.status_code)
    # print("Dataset:", NASA_FIRMS_SOURCE)
    # print("Bounding box:", CANADA_BBOX)
    # print("Day range:", NASA_FIRMS_DAY_RANGE)
    # print("Content type:", response.headers.get("Content-Type"))
    # print("Response length:", len(response.text))
    # print("Response preview:", repr(response.text[:1000]))

    response.raise_for_status()

    logger.info(
        "NASA FIRMS request completed. Dataset: %s, "
        "day range: %s, HTTP status: %s",
        NASA_FIRMS_SOURCE,
        NASA_FIRMS_DAY_RANGE,
        response.status_code,
    )

    csv_text = response.text.strip()

    if not csv_text:
        raise RuntimeError(
            "NASA FIRMS returned an empty response body."
        )

    # Convert CSV text to a list of dictionaries
    reader = csv.DictReader(io.StringIO(csv_text)) 

    logger.info("NASA FIRMS CSV columns: %s", reader.fieldnames)
    

    if not reader.fieldnames:
        raise RuntimeError("NASA FIRMS returned no CSV headers.")

    required_fields = {"latitude", "longitude"}

    if not required_fields.issubset(set(reader.fieldnames)):
        raise RuntimeError(
            f"Unexpected CSV columns: {reader.fieldnames}"
        )

    hotspots = []
    total_rows = 0
    skipped_rows = 0

    for row in reader:
        total_rows += 1

        # convert strings to floats and validate coordinates
        try:
            latitude = float(row["latitude"])
            longitude = float(row["longitude"])

            if not (-90 <= latitude <= 90):
                skipped_rows += 1
                continue

            if not (-180 <= longitude <= 180):
                skipped_rows += 1
                continue

            hotspots.append(
                FireHotspot(
                    latitude=latitude,
                    longitude=longitude,
                    acquisition_date=row.get("acq_date", ""),
                    acquisition_time=row.get("acq_time", ""),
                    satellite=row.get("satellite"),
                    instrument=row.get("instrument"),
                    confidence=row.get("confidence"),
                    brightness=optional_float(
                        row.get("bright_ti4")
                    ),
                    frp=optional_float(row.get("frp")),
                    daynight=row.get("daynight"),
                )
            )

        except (ValueError, TypeError):
            skipped_rows += 1 
            continue

    logger.info(
        "NASA FIRMS CSV processing completed. "
        "Total rows: %s, skipped rows: %s, valid records: %s",
        total_rows,
        skipped_rows,
        len(hotspots),
    )
    # print("Total CSV records:", total_rows)
    # print("Skipped records:", skipped_rows)
    # print("Valid hotspot records:", len(hotspots))
    # print("============================\n")

    canadian_hotspots = filter_hotspots_to_canada(
        hotspots
    )

    logger.info(
        "Canada boundary filtering completed. "
        "Records before filtering: %s, after filtering: %s",
        len(hotspots),
        len(canadian_hotspots),
    )

    clustered_hotspots = cluster_hotspots(
        canadian_hotspots
    )

    logger.info(
        "NASA FIRMS clustering completed. "
        "Records returned: %s",
        len(clustered_hotspots),
    )

    return clustered_hotspots


def cluster_hotspots(
    hotspots: list[FireHotspot],
    radius_km: float = 2.0,
) -> list[FireHotspot]:
    """
    Group nearby NASA FIRMS observations by acquisition date.

    radius_km:
        Maximum neighborhood distance used by DBSCAN.
        This is a clustering parameter, not a fire perimeter.
    """

    if not hotspots:
        return []

    # Group observations by date so detections from
    # different days are not automatically merged.
    hotspots_by_date = defaultdict(list)

    for index, hotspot in enumerate(hotspots):
        hotspots_by_date[
            hotspot.acquisition_date
        ].append((index, hotspot))

    result = [None] * len(hotspots)

    # Earth's approximate radius in kilometers.
    earth_radius_km = 6371.0

    # DBSCAN with haversine expects radians.
    epsilon = radius_km / earth_radius_km

    for acquisition_date, dated_hotspots in hotspots_by_date.items():

        coordinates = np.array([
            [
                np.radians(hotspot.latitude),
                np.radians(hotspot.longitude),
            ]
            for _, hotspot in dated_hotspots
        ])

        # other clustering algorithms: k-means, hierarchical clustering, gaussian mixture etc
        # DBSCAN is chosen because it can find clusters of arbitrary shape and does not require specifying the number of clusters in advance
        clustering = DBSCAN(
            eps=epsilon,
            min_samples=2,
            metric="haversine", 
        )

        # Execute ML algorithm to assign cluster labels to each observation
        labels = clustering.fit_predict(coordinates)

        # Collect observations belonging to each cluster.
        cluster_members = defaultdict(list)

        for local_index, label in enumerate(labels):
            original_index, hotspot = dated_hotspots[
                local_index
            ]

            # DBSCAN label -1 means noise.
            # Keep each noise point as its own singleton.
            if label == -1:
                cluster_key = f"{acquisition_date}-single-{original_index}"
            else:
                cluster_key = f"{acquisition_date}-cluster-{label}"

            cluster_members[cluster_key].append(
                (original_index, hotspot)
            )

        # Calculate cluster size and centroid.
        for cluster_id, members in cluster_members.items():

            cluster_size = len(members)

            center_latitude = sum(
                hotspot.latitude
                for _, hotspot in members
            ) / cluster_size

            center_longitude = sum(
                hotspot.longitude
                for _, hotspot in members
            ) / cluster_size

            for original_index, hotspot in members:

                updated_data = hotspot.model_dump()

                updated_data.update({
                    "cluster_id": cluster_id,
                    "cluster_size": cluster_size,
                    "cluster_latitude": center_latitude,
                    "cluster_longitude": center_longitude,
                })

                result[original_index] = FireHotspot(
                    **updated_data
                )

    return result