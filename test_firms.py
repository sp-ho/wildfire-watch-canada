
import os
import requests
from dotenv import load_dotenv

load_dotenv()

map_key = os.getenv("NASA_FIRMS_MAP_KEY")

url = (
    "https://firms.modaps.eosdis.nasa.gov/"
    f"usfs/api/data_availability/csv/{map_key}/ALL"
)

response = requests.get(url, timeout=30)

print("HTTP status:", response.status_code)
print("Content type:", response.headers.get("Content-Type"))
print("Response:")
print(response.text[:2000])

response.raise_for_status()
