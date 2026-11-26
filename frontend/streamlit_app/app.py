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

def refresh_backend_data():
    response = requests.post(
        f"{API_BASE_URL}/api/v1/refresh/",
        timeout=120,
    )
    response.raise_for_status()
    return response.json()

if st.button("Refresh Data", type="primary"):
    try:
        with st.spinner("Refreshing wildfire data..."):
            refresh_result = refresh_backend_data()

            # Clear cached API responses in Streamlit
            st.cache_data.clear()

        st.success(
            f"Data refreshed successfully. "
            f"Retrieved {refresh_result['hotspot_observation_count']} "
            f"satellite observations."
        )

        st.rerun()

    except requests.RequestException as error:
        st.error(f"Unable to refresh wildfire data: {error}")

# --------------------------------------------------
# API data retrieval
# --------------------------------------------------

@st.cache_data(ttl=60)
def fetch_active_fires():
    response = requests.get(
        f"{API_BASE_URL}/api/v1/fires/",
        timeout=30,
    )
    response.raise_for_status()
    return response.json()


@st.cache_data(ttl=60)
def fetch_fire_hotspots():
    response = requests.get(
        f"{API_BASE_URL}/api/v1/hotspots/",
        timeout=60,
    )
    response.raise_for_status()
    return response.json()


@st.cache_data(ttl=60)
def fetch_hotspot_clusters():
    response = requests.get(
        f"{API_BASE_URL}/api/v1/hotspots/clusters/",
        timeout=60,
    )
    response.raise_for_status()
    return response.json()


@st.cache_data(ttl=60)
def fetch_analytics_summary():
    response = requests.get(
        f"{API_BASE_URL}/api/v1/analytics/summary",
        timeout=60,
    )
    response.raise_for_status()
    return response.json()


# --------------------------------------------------
# Fetch data independently
# --------------------------------------------------

fire_df = pd.DataFrame()
hotspot_df = pd.DataFrame()
cluster_df = pd.DataFrame()
analytics = {}

try:
    fire_df = pd.DataFrame(fetch_active_fires())
except requests.RequestException as error:
    st.error(f"Unable to retrieve CWFIS wildfire data: {error}")

try:
    hotspot_df = pd.DataFrame(fetch_fire_hotspots())
except requests.RequestException as error:
    st.error(f"Unable to retrieve NASA FIRMS data: {error}")

try:
    cluster_df = pd.DataFrame(fetch_hotspot_clusters())
except requests.RequestException as error:
    st.error(f"Unable to retrieve NASA FIRMS cluster data: {error}")

try:
    analytics = fetch_analytics_summary()
except requests.RequestException as error:
    st.error(f"Unable to retrieve wildfire analytics: {error}")


# --------------------------------------------------
# Hotspot cluster filters
# --------------------------------------------------

st.subheader("Hotspot filters")

filtered_cluster_df = cluster_df.copy()

if not cluster_df.empty:
    # Acquisition date filter
    available_dates = sorted(
        cluster_df["acquisition_date"].dropna().unique(),
        reverse=True,
    )

    date_options = ["All dates"] + available_dates

    selected_date = st.selectbox(
        "Acquisition date",
        options=date_options,
    )

    if selected_date != "All dates":
        filtered_cluster_df = filtered_cluster_df[
            filtered_cluster_df["acquisition_date"] == selected_date
        ]

    # Minimum cluster size filter
    max_cluster_size = int(
        cluster_df["hotspot_count"].max()
    )

    minimum_cluster_size = st.slider(
        "Minimum observations per cluster",
        min_value=1,
        max_value=max(1, max_cluster_size),
        value=1,
    )

    filtered_cluster_df = filtered_cluster_df[
        filtered_cluster_df["hotspot_count"]
        >= minimum_cluster_size
    ]

    st.caption(
        f"Showing {len(filtered_cluster_df)} of "
        f"{len(cluster_df)} clusters"
    )
else:
    st.info("No hotspot clusters are available to filter.")


# --------------------------------------------------
# Dashboard metrics
# --------------------------------------------------

largest_cluster = (
    int(filtered_cluster_df["hotspot_count"].max())
    if not filtered_cluster_df.empty
    else 0
)

highest_frp = (
    float(filtered_cluster_df["max_frp"].max())
    if (
        not filtered_cluster_df.empty
        and filtered_cluster_df["max_frp"].notna().any()
    )
    else 0.0
)

col1, col2, col3, col4, col5 = st.columns(5)

col1.metric("Reported active fires", len(fire_df))
col2.metric("Satellite observations", len(hotspot_df))
col3.metric("Clusters shown", len(filtered_cluster_df))
col4.metric("Largest cluster shown", largest_cluster)
col5.metric("Highest FRP shown", f"{highest_frp:.2f}")


# --------------------------------------------------
# Analytics summary
# --------------------------------------------------

st.subheader("Wildfire Analytics")

if analytics:
    generated_at = analytics.get("generated_at")

    if generated_at:
        st.caption(
            f"Analytics generated at: {generated_at}"
        )

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "Backend active fire count",
        analytics.get("active_fire_count", 0),
    )

    col2.metric(
        "Backend hotspot observations",
        analytics.get("hotspot_observation_count", 0),
    )

    col3.metric(
        "Backend hotspot clusters",
        analytics.get("hotspot_cluster_count", 0),
    )

st.subheader("Data Source Status")

status_col1, status_col2 = st.columns(2)

with status_col1:
    st.markdown("**CWFIS — Active Fires**")

    if analytics:
        st.success("Connected")

        cwfis_time = analytics.get("cwfis_fetched_at")
        if cwfis_time:
            st.caption(f"Last retrieved: {cwfis_time}")

    else:
        st.warning("Status unavailable")

with status_col2:
    st.markdown("**NASA FIRMS — Satellite Hotspots**")

    if analytics:
        st.success("Connected")

        firms_time = analytics.get("firms_fetched_at")
        if firms_time:
            st.caption(f"Last retrieved: {firms_time}")

    else:
        st.warning("Status unavailable")

# --------------------------------------------------
# Daily hotspot trend
# --------------------------------------------------

st.subheader("Daily Satellite Hotspot Observations")

if analytics and analytics.get("observations_by_date"):
    daily_df = pd.DataFrame(
        analytics["observations_by_date"]
    )

    daily_df["acquisition_date"] = pd.to_datetime(
        daily_df["acquisition_date"]
    )

    daily_df = daily_df.sort_values("acquisition_date")

    daily_df = daily_df.set_index("acquisition_date")

    st.line_chart(
        daily_df["observation_count"],
        x_label="Acquisition date",
        y_label="Satellite observations",
    )
else:
    st.info("No daily hotspot trend data is available.")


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

if show_firms and not filtered_cluster_df.empty:
    layers.append(
        pdk.Layer(
            "ScatterplotLayer",
            data=filtered_cluster_df,
            get_position="[longitude, latitude]",
            get_radius="2000 + hotspot_count * 500",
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
        <b>{cluster_id}</b><br/>
        Acquisition date: {acquisition_date}<br/>
        Cluster observations: {hotspot_count}<br/>
        Maximum FRP: {max_frp}<br/>
        Average FRP: {avg_frp}<br/>
        Latitude: {latitude}<br/>
        Longitude: {longitude}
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

if show_firms:
    st.subheader("NASA FIRMS hotspot cluster summaries")

    if not filtered_cluster_df.empty:
        st.dataframe(
            filtered_cluster_df,
            use_container_width=True,
        )
    else:
        st.info(
            "No clusters match the selected filters."
        )

