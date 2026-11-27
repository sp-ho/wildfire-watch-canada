
import streamlit as st
import folium
import json
import requests

from html import escape
from pathlib import Path
from streamlit_folium import st_folium
from folium.plugins import Fullscreen


# --------------------------------------------------
# Streamlit configuration
# --------------------------------------------------

st.set_page_config(
    page_title="Wildfire Watch Canada - Map Preview",
    layout="wide",
)

st.title("Wildfire Watch Canada")
st.subheader("Folium / Leaflet Map Preview")


# --------------------------------------------------
# FastAPI configuration
# --------------------------------------------------

API_BASE_URL = "http://localhost:8000/api/v1"

FIRES_API_URL = f"{API_BASE_URL}/fires/"
CLUSTERS_API_URL = f"{API_BASE_URL}/hotspots/clusters/"


# --------------------------------------------------
# API helper
# --------------------------------------------------

def fetch_api_data(url):
    """Fetch wildfire data from the FastAPI backend."""

    try:
        response = requests.get(url, timeout=30)
        response.raise_for_status()

        data = response.json()

        # Ensure the response is a list of records.
        if isinstance(data, list):
            return data

        st.warning(f"Unexpected API response format: {url}")
        return []

    except requests.RequestException as error:
        st.error(f"Unable to retrieve data: {error}")
        return []


# --------------------------------------------------
# Fetch wildfire data
# --------------------------------------------------

cwfis_fires = fetch_api_data(FIRES_API_URL)
firms_clusters = fetch_api_data(CLUSTERS_API_URL)

st.caption(
    f"CWFIS reported fires: {len(cwfis_fires):,} | "
    f"NASA FIRMS hotspot clusters: {len(firms_clusters):,}"
)


# --------------------------------------------------
# Create the map
# --------------------------------------------------

m = folium.Map(
    location=[56, -105],
    zoom_start=3,
    tiles="OpenStreetMap",
    control_scale=True,
    prefer_canvas=True,
)


# --------------------------------------------------
# Map navigation controls
# --------------------------------------------------

Fullscreen(
    position="topright",
    title="Full screen",
    title_cancel="Exit full screen",
    force_separate_button=True,
).add_to(m)


# --------------------------------------------------
# Load Canadian provincial boundaries
# --------------------------------------------------

# Load Canadian provincial and territorial boundaries
boundary_file = (
    Path(__file__).parent
    / "data"
    / "boundaries"
    / "canada_provinces.geojson"
)

with open(boundary_file, "r", encoding="utf-8") as file:
    canada_geojson = json.load(file)

# Add provincial boundaries to the map
province_layer = folium.GeoJson(
    canada_geojson,
    name="Canadian Provinces & Territories",
    style_function=lambda feature: {
        "fillColor": "#EAF2F8",
        "color": "#64748B",
        "weight": 1.2,
        "fillOpacity": 0.15,
    },
    highlight_function=lambda feature: {
        "fillColor": "#F59E0B",
        "color": "#D97706",
        "weight": 2,
        "fillOpacity": 0.3,
    },
    tooltip=folium.GeoJsonTooltip(
        fields=["shapeName"],
        aliases=["Province / Territory:"],
        sticky=True,
    ),
)

province_layer.add_to(m)

# Automatically fit the map to Canada's boundaries
m.fit_bounds(province_layer.get_bounds())


# --------------------------------------------------
# CWFIS reported wildfire layer
# --------------------------------------------------

cwfis_layer = folium.FeatureGroup(
    name="CWFIS Reported Wildfires",
    show=True,
)

for fire in cwfis_fires:

    latitude = fire.get("latitude")
    longitude = fire.get("longitude")

    if latitude is None or longitude is None:
        continue

    try:
        latitude = float(latitude)
        longitude = float(longitude)
    except (TypeError, ValueError):
        continue

    fire_area = fire.get("area_hectares")

    try:
        fire_area_text = f"{float(fire_area):,.1f} hectares"
    except (TypeError, ValueError):
        fire_area_text = "N/A"

    popup_html = f"""
    <div style="
        width: 240px;
        font-family: Arial, sans-serif;
        font-size: 13px;
        line-height: 1.6;
    ">
        <h4 style="
            color: #DC2626;
            margin-bottom: 8px;
            border-bottom: 1px solid #E5E7EB;
            padding-bottom: 6px;
        ">
            CWFIS Reported Wildfire
        </h4>

        <b>Fire ID:</b> {escape(str(fire.get("fire_id") or "N/A"))}<br>
        <b>Name:</b> {escape(str(fire.get("name") or "N/A"))}<br>
        <b>Province:</b> {escape(str(fire.get("province") or "N/A"))}<br>
        <b>Status:</b> {escape(str(fire.get("status") or "N/A"))}<br>
        <b>Reported area:</b> {fire_area_text}<br>
        <b>Source:</b> {escape(str(fire.get("source") or "CWFIS"))}
    </div>
    """

    folium.CircleMarker(
        location=[latitude, longitude],
        radius=7,
        color="#B91C1C",
        weight=1.5,
        fill=True,
        fill_color="#EF4444",
        fill_opacity=0.85,
        tooltip=f"Fire ID: {fire.get('fire_id', 'N/A')}",
        popup=folium.Popup(
            popup_html,
            max_width=320,
        ),
    ).add_to(cwfis_layer)

cwfis_layer.add_to(m)


# --------------------------------------------------
# FRP intensity color scale
# --------------------------------------------------

def get_frp_color(frp):
    """Return a marker color based on maximum FRP."""

    if frp < 1:
        return "#FED7AA"  # Light orange - Low

    elif frp < 5:
        return "#FB923C"  # Orange - Moderate

    elif frp < 10:
        return "#EA580C"  # Dark orange - High

    else:
        return "#B91C1C"  # Red - Very high


# --------------------------------------------------
# NASA FIRMS hotspot cluster layer
# --------------------------------------------------

firms_layer = folium.FeatureGroup(
    name="NASA FIRMS Satellite Hotspots",
    show=True,
)

for cluster in firms_clusters:

    latitude = cluster.get("latitude")
    longitude = cluster.get("longitude")

    if latitude is None or longitude is None:
        continue

    try:
        latitude = float(latitude)
        longitude = float(longitude)
    except (TypeError, ValueError):
        continue

    hotspot_count = cluster.get("hotspot_count", 0)
    max_frp = cluster.get("max_frp")
    avg_frp = cluster.get("avg_frp")

    # Convert FRP to a valid non-negative number
    try:
        max_frp_value = max(0.0, float(max_frp))
        max_frp_text = f"{max_frp_value:.2f} MW"
    except (TypeError, ValueError):
        max_frp_value = 0.0
        max_frp_text = "N/A"

    # Scale marker size using maximum FRP
    frp_radius = 5 + min(max_frp_value * 1.5, 12)
    # Determine marker color based on FRP intensity
    frp_color = get_frp_color(max_frp_value)

    try:
        avg_frp_text = f"{float(avg_frp):.2f} MW"
    except (TypeError, ValueError):
        avg_frp_text = "N/A"

    popup_html = f"""
    <div style="
        width: 240px;
        font-family: Arial, sans-serif;
        font-size: 13px;
        line-height: 1.6;
    ">
        <h4 style="
            color: #EA580C;
            margin-bottom: 8px;
            border-bottom: 1px solid #E5E7EB;
            padding-bottom: 6px;
        ">
            NASA FIRMS Hotspot Cluster
        </h4>

        <b>Cluster ID:</b> {escape(str(cluster.get("cluster_id") or "N/A"))}<br>
        <b>Acquisition date:</b> {escape(str(cluster.get("acquisition_date") or "N/A"))}<br>
        <b>Observations:</b> {hotspot_count}<br>
        <b>Maximum FRP:</b> {max_frp_text}<br>
        <b>Average FRP:</b> {avg_frp_text}<br>
        <b>Source:</b> {escape(str(cluster.get("source") or "NASA FIRMS"))}
    </div>
    """

    folium.CircleMarker(
        location=[latitude, longitude],
        radius=frp_radius,
        color=frp_color,
        weight=1,
        fill=True,
        fill_color=frp_color,
        fill_opacity=0.8,
        tooltip=(
            f"Hotspots: {hotspot_count} | "
            f"Max FRP: {max_frp_text} | "
            f"Marker radius: {frp_radius:.1f}px"
        ),
        popup=folium.Popup(
            popup_html,
            max_width=320,
        ),
    ).add_to(firms_layer)

firms_layer.add_to(m)


# --------------------------------------------------
# Map legend
# --------------------------------------------------


legend_html = """
<div style="
    position: fixed;
    bottom: 35px;
    right: 25px;
    z-index: 9999;
    background-color: white;
    padding: 12px 16px;
    border: 1px solid #CBD5E1;
    border-radius: 8px;
    box-shadow: 0 2px 8px rgba(0,0,0,0.15);
    font-family: Arial, sans-serif;
    font-size: 13px;
">
    <b style="font-size: 14px;">Map Legend</b>

    <div style="margin-top: 10px;">
        <span style="color: #EF4444;">●</span>
        CWFIS Reported Fires
    </div>

    <div style="margin-top: 12px; font-weight: bold;">
        NASA FIRMS - Maximum FRP
    </div>

    <div style="margin-top: 8px;">
        <span style="color: #FED7AA;">●</span>
        Low (&lt; 1 MW)
    </div>

    <div style="margin-top: 6px;">
        <span style="color: #FB923C;">●</span>
        Moderate (1–4.99 MW)
    </div>

    <div style="margin-top: 6px;">
        <span style="color: #EA580C;">●</span>
        High (5–9.99 MW)
    </div>

    <div style="margin-top: 6px;">
        <span style="color: #B91C1C;">●</span>
        Very High (≥ 10 MW)
    </div>

    <div style="
        margin-top: 12px;
        font-size: 12px;
        color: #475569;
        border-top: 1px solid #E5E7EB;
        padding-top: 8px;
    ">
        Circle size represents maximum FRP
    </div>

    <div style="margin-top: 5px;">
        <span style="color: #64748B;">━</span>
        Provincial Boundaries
    </div>
</div>
"""

m.get_root().html.add_child(
    folium.Element(legend_html)
)



# --------------------------------------------------
# Layer control
# --------------------------------------------------

folium.LayerControl(
    position="topright",
    collapsed=False,
).add_to(m)


# --------------------------------------------------
# Display map in Streamlit
# --------------------------------------------------

st_folium(
    m,
    width=None,
    height=650,
    returned_objects=[],
    key="wildfire_map_preview",
)
