
import os

import pandas as pd
import pydeck as pdk
import requests
import streamlit as st

API_BASE_URL = os.getenv(
    "WILDFIRE_API_URL",
    "http://localhost:8000",
)

st.set_page_config(
    page_title="Wildfire Watch Canada",
    page_icon="🔥",
    layout="wide",
)

st.title("🔥 Wildfire Watch Canada")
st.caption("Canadian wildfire monitoring and intelligence")


# --------------------------------------------------
# API data retrieval
# --------------------------------------------------

@st.cache_data(ttl=300)
def fetch_active_fires():
    response = requests.get(
        f"{API_BASE_URL}/api/v1/fires",
        timeout=30,
    )
    response.raise_for_status()
    return response.json()


@st.cache_data(ttl=300)
def fetch_fire_hotspots():
    response = requests.get(
        f"{API_BASE_URL}/api/v1/hotspots/",
        timeout=60,
    )
    response.raise_for_status()
    return response.json()


# --------------------------------------------------
# Fetch data independently
# --------------------------------------------------

fire_df = pd.DataFrame()
hotspot_df = pd.DataFrame()

try:
    fire_df = pd.DataFrame(fetch_active_fires())
except requests.RequestException as error:
    st.error(f"Unable to retrieve CWFIS wildfire data: {error}")

try:
    hotspot_df = pd.DataFrame(fetch_fire_hotspots())
except requests.RequestException as error:
    st.error(f"Unable to retrieve NASA FIRMS data: {error}")


# --------------------------------------------------
# Dashboard metrics
# --------------------------------------------------

col1, col2 = st.columns(2)

with col1:
    st.metric("Reported active fires", len(fire_df))

with col2:
    st.metric("Satellite hotspots", len(hotspot_df))


# --------------------------------------------------
# Map layer controls
# --------------------------------------------------

st.subheader("Map layers")

col1, col2 = st.columns(2)

with col1:
    show_cwfis = st.checkbox(
        "Show CWFIS reported wildfires",
        value=True,
    )

with col2:
    show_firms = st.checkbox(
        "Show NASA FIRMS satellite hotspots",
        value=True,
    )


# --------------------------------------------------
# Build map layers
# --------------------------------------------------

layers = []

if show_cwfis and not fire_df.empty:
    layers.append(
        pdk.Layer(
            "ScatterplotLayer",
            data=fire_df,
            get_position="[longitude, latitude]",
            get_radius=5000,
            get_fill_color=[220, 50, 50, 180],
            pickable=True,
            auto_highlight=True,
        )
    )

if show_firms and not hotspot_df.empty:
    layers.append(
        pdk.Layer(
            "ScatterplotLayer",
            data=hotspot_df,
            get_position="[longitude, latitude]",
            get_radius=1800,
            get_fill_color=[255, 145, 0, 180],
            pickable=True,
            auto_highlight=True,
        )
    )


# --------------------------------------------------
# Display map
# --------------------------------------------------

st.subheader("Wildfire locations across Canada")

view_state = pdk.ViewState(
    latitude=56,
    longitude=-105,
    zoom=3.2,
    pitch=0,
)

tooltip = {
    "html": """
        <b>{name}</b><br/>
        Province: {province}<br/>
        Status: {status}<br/>
        Area (ha): {area_hectares}<br/>
        Acquisition date: {acquisition_date}<br/>
        Satellite: {satellite}<br/>
        Confidence: {confidence}<br/>
        Fire Radiative Power: {frp}
    """,
    "style": {
        "backgroundColor": "white",
        "color": "black",
    },
}

if layers:
    deck = pdk.Deck(
        layers=layers,
        initial_view_state=view_state,
        tooltip=tooltip,
    )

    st.pydeck_chart(
        deck,
        use_container_width=True,
    )
else:
    st.info(
        "No map data to display. Check the selected layers "
        "and data source availability."
    )


# --------------------------------------------------
# Data tables
# --------------------------------------------------

if show_cwfis:
    st.subheader("CWFIS active fire records")

    if not fire_df.empty:
        st.dataframe(fire_df, use_container_width=True)
    else:
        st.info("No CWFIS fire records are available.")

if show_firms:
    st.subheader("NASA FIRMS satellite hotspot records")

    if not hotspot_df.empty:
        st.dataframe(hotspot_df, use_container_width=True)
    else:
        st.info("No NASA FIRMS hotspot records are available.")
