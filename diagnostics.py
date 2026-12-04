import requests
import json
from datetime import datetime, timezone

url = "https://geoserver.cwfif.nrcan.gc.ca/geoserver/ows"

current_time = datetime.now(timezone.utc).strftime(
    "%Y-%m-%dT%H:%M:%SZ"
)

cql_filter = (
    f"record_start <= {current_time} "
    f"AND record_end > {current_time} "
    "AND stage_of_control_status IN ('OC', 'BH', 'UC')"
)

params = {
    "service": "WFS",
    "version": "2.0.0",
    "request": "GetFeature",
    "typeNames": "public:cwfif_national_activefires",
    "outputFormat": "application/json",
    "srsName": "CRS:84",
    "CQL_FILTER": cql_filter,
    "count": 5,
}

response = requests.get(
    url,
    params=params,
    timeout=30,
)

response.raise_for_status()

data = response.json()

print("Current UTC time:", current_time)
print("CQL filter:", cql_filter)
print("Total features:", data.get("totalFeatures"))
print("Number matched:", data.get("numberMatched"))
print("Number returned:", data.get("numberReturned"))

for feature in data.get("features", []):
    print("\nFeature ID:", feature.get("id"))
    print(json.dumps(feature["properties"], indent=4))