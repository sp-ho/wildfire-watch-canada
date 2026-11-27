import os

import pandas as pd
import pydeck as pdk
import requests
import streamlit as st

from frontend.streamlit_app.styles import apply_custom_styles
from frontend.streamlit_app.components.metric_card import (
    render_metric_card,
)

def get_status_indicator(status):
    status = str(status).strip().lower()

    if status in ("success", "connected", "ok"):
        return "🟢"

    if status in ("unknown", "unavailable", ""):
        return "⚪"

    return "🔴"

st.set_page_config(
    page_title="Wildfire Watch Canada",
    page_icon="🔥",
    layout="wide",
    initial_sidebar_state="expanded",
)

apply_custom_styles()

API_BASE_URL = os.getenv(
    "WILDFIRE_API_URL",
    "http://localhost:8000",
)

st.markdown(
    """
    <div class="main-title">
        🔥 Wildfire Watch Canada
    </div>
    <div class="subtitle">
        Canadian Wildfire Intelligence & Satellite Monitoring
    </div>
    """,
    unsafe_allow_html=True,
)


with st.sidebar:

    st.markdown("## 🔥 Wildfire Watch")

    st.caption("CANADA MONITORING PLATFORM")

    st.divider()

    st.markdown("### Dashboard")

    st.markdown(
        "Monitor active fires, satellite observations "
        "and hotspot activity."
    )

    st.divider()


def refresh_backend_data():
    response = requests.post(
        f"{API_BASE_URL}/api/v1/refresh/",
        timeout=120,
    )
    response.raise_for_status()
    return response.json()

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
# Sidebar data source status
# --------------------------------------------------

with st.sidebar:

    st.markdown("### Data Sources")

    if analytics:

        cwfis_status = str(
            analytics.get("cwfis_status") or "Unknown"
        )

        firms_status = str(
            analytics.get("firms_status") or "Unknown"
        )

        st.caption(
            f"{get_status_indicator(cwfis_status)} "
            f"CWFIS — {cwfis_status}"
        )

        st.caption(
            f"{get_status_indicator(firms_status)} "
            f"NASA FIRMS — {firms_status}"
        )

    else:
        st.caption("⚪ CWFIS — Status unavailable")
        st.caption("⚪ NASA FIRMS — Status unavailable")

    if st.button(
            "🔄 Refresh Data",
            type="primary",
            use_container_width=True,
    ):
        try:
            with st.spinner("Refreshing wildfire data..."):
                refresh_result = refresh_backend_data()
                st.cache_data.clear()

            st.success(
                f"Data refreshed successfully. "
                f"Retrieved {refresh_result['hotspot_observation_count']} "
                f"satellite observations."
            )

            st.rerun()

        except requests.RequestException as error:
            st.error(f"Unable to refresh wildfire data: {error}")

    st.caption("Wildfire Watch Canada")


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
        key="hotspot_acquisition_date",
    )

    if selected_date != "All dates":
        filtered_cluster_df = filtered_cluster_df[
            filtered_cluster_df["acquisition_date"] == selected_date
        ]

    # Minimum cluster size filter
    valid_cluster_sizes = cluster_df["hotspot_count"].dropna()

    if not valid_cluster_sizes.empty:

        max_cluster_size = int(valid_cluster_sizes.max())

        minimum_cluster_size = st.slider(
            "Minimum observations per cluster",
            min_value=1,
            max_value=max(1, max_cluster_size),
            value=1,
            key="hotspot_minimum_cluster_size",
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
# Dashboard metrics & KPI Cards
# --------------------------------------------------

# Calculate metrics from filtered cluster data

filtered_cluster_count = len(filtered_cluster_df)

filtered_observation_count = (
    int(filtered_cluster_df["hotspot_count"].sum())
    if not filtered_cluster_df.empty
    else 0
)

largest_cluster = (
    int(filtered_cluster_df["hotspot_count"].max())
    if not filtered_cluster_df.empty
    else 0
)

# Active fires remain independent of hotspot filters
active_fire_count = (
    analytics.get("active_fire_count", len(fire_df))
    if analytics
    else len(fire_df)
)

# Display KPI cards

col1, col2, col3, col4 = st.columns(4)

with col1:
    render_metric_card(
        label="Active Fires",
        value=f"{active_fire_count:,}",
        description="Reported by CWFIS",
        icon="🔥",
    )

with col2:
    render_metric_card(
        label="Satellite Observations",
        value=f"{filtered_observation_count:,}",
        description="Within filtered clusters",
        icon="🛰️",
    )

with col3:
    render_metric_card(
        label="Hotspot Clusters",
        value=f"{filtered_cluster_count:,}",
        description="After applying filters",
        icon="📍",
    )

with col4:
    render_metric_card(
        label="Largest Cluster",
        value=f"{largest_cluster:,}",
        description="Observations in one cluster",
        icon="📡",
    )

# Display backend-wide FRP information separately

# Filtered Fire Radiative Power

filtered_highest_frp = (
    float(filtered_cluster_df["max_frp"].max())
    if (
        not filtered_cluster_df.empty
        and filtered_cluster_df["max_frp"].notna().any()
    )
    else None
)

if filtered_highest_frp is not None:

    st.caption(
        f"Highest FRP in filtered clusters: "
        f"{filtered_highest_frp:.2f} MW"
    )
else:
    st.caption("No FRP data available for the selected filters.")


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
# Prepare normalized map data
# --------------------------------------------------

cwfis_map_df = pd.DataFrame()
firms_map_df = pd.DataFrame()

# CWFIS wildfire records

if not fire_df.empty:
    cwfis_map_df = fire_df.copy()

    cwfis_map_df["map_source"] = "CWFIS"

    cwfis_map_df["map_title"] = (
        "Fire ID: "
        + cwfis_map_df["fire_id"].fillna("Not available").astype(str)
    )

    cwfis_map_df["map_details"] = (
        "Reported fire area: "
        + pd.to_numeric(
            cwfis_map_df["area_hectares"],
            errors="coerce",
        ).map(
            lambda x: f"{x:,.2f} hectares"
            if pd.notna(x)
            else "Not available"
        )
    )

    cwfis_map_df["map_metric"] = (
        "Data source: "
        + cwfis_map_df["source"].fillna("CWFIS").astype(str)
    )


# NASA FIRMS hotspot clusters
if not filtered_cluster_df.empty:
    firms_map_df = filtered_cluster_df.copy()

    firms_map_df["map_source"] = "NASA FIRMS"
    firms_map_df["map_title"] = (
        "Hotspot Cluster "
        + firms_map_df["cluster_id"].fillna("Unknown").astype(str)
    )

    firms_map_df["map_details"] = (
        "Acquisition date: "
        + firms_map_df["acquisition_date"].fillna("Not available").astype(str)
        + " | Observations: "
        + firms_map_df["hotspot_count"].fillna(0).astype(str)
    )

    firms_map_df["map_metric"] = (
        "Maximum FRP: "
        + pd.to_numeric(
            firms_map_df["max_frp"],
            errors="coerce",
        ).map(
            lambda x: f"{x:.2f} MW" if pd.notna(x) else "Not available"
        )
    )


# --------------------------------------------------
# Build map layers
# --------------------------------------------------

layers = []

if show_cwfis and not cwfis_map_df.empty:
    layers.append(
        pdk.Layer(
            "ScatterplotLayer",
            data=cwfis_map_df,
            get_position="[longitude, latitude]",
            get_radius=6000,
            get_fill_color=[239, 68, 68, 220],
            get_line_color=[255, 255, 255, 200],
            line_width_min_pixels=1,
            stroked=True,
            pickable=True,
            auto_highlight=True,
        )
    )

if show_firms and not firms_map_df.empty:
    layers.append(
        pdk.Layer(
            "ScatterplotLayer",
            data=firms_map_df,
            get_position="[longitude, latitude]",
            get_radius="2000 + hotspot_count * 500",
            get_fill_color=[249, 115, 22, 200],
            get_line_color=[255, 220, 150, 220],
            line_width_min_pixels=1,
            stroked=True,
            pickable=True,
            auto_highlight=True,
        )
    )

# --------------------------------------------------
# Map legend
# --------------------------------------------------

legend_items = []

if show_cwfis and not cwfis_map_df.empty:
    legend_items.append(
        """
        <div style="display:flex; align-items:center; gap:8px;">
            <span style="
                display:inline-block;
                width:12px;
                height:12px;
                min-width:12px;
                border-radius:50%;
                background-color:#EF4444;
            "></span>
            <span>CWFIS — Reported Wildfires</span>
        </div>
        """
    )

if show_firms and not firms_map_df.empty:
    legend_items.append(
        """
        <div style="display:flex; align-items:center; gap:8px;">
            <span style="
                display:inline-block;
                width:12px;
                height:12px;
                min-width:12px;
                border-radius:50%;
                background-color:#F97316;
            "></span>
            <span>NASA FIRMS — Satellite Hotspot Clusters</span>
        </div>
        """
    )

if legend_items:
    st.markdown(
        f"""
        <div style="
            display:flex;
            flex-wrap:wrap;
            align-items:center;
            gap:20px;
            padding:12px 16px;
            margin-bottom:12px;
            background-color:#1E293B;
            border:1px solid #475569;
            border-radius:8px;
            color:#E2E8F0;
            font-size:13px;
        ">
            {''.join(legend_items)}
        </div>
        """,
        unsafe_allow_html=True,
    )


# --------------------------------------------------
# Display map
# --------------------------------------------------

# st.subheader("Wildfire locations across Canada")

view_state = pdk.ViewState(
    latitude=56,
    longitude=-105,
    zoom=3.2,
    pitch=0,
)


tooltip = {
    "html": """
        <div style="padding: 8px;">
            <div style="font-size: 13px; font-weight: bold;">
                {map_source}
            </div>

            <div style="font-size: 15px; font-weight: bold; margin-top: 5px;">
                {map_title}
            </div>

            <div style="margin-top: 8px;">
                {map_details}
            </div>

            <div style="margin-top: 5px;">
                {map_metric}
            </div>

            <div style="margin-top: 8px; font-size: 11px;">
                Latitude: {latitude}<br/>
                Longitude: {longitude}
            </div>
        </div>
    """,
    "style": {
        "backgroundColor": "#1E293B",
        "color": "#F8FAFC",
        "padding": "10px",
        "borderRadius": "8px",
    },
}

if layers:
    deck = pdk.Deck(
        layers=layers,
        initial_view_state=view_state,
        tooltip=tooltip,
        map_style=pdk.map_styles.DARK,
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

