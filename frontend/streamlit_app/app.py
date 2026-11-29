import logging
import os

import pandas as pd
import requests
import streamlit as st
import plotly.express as px
import time

from frontend.streamlit_app.styles import apply_custom_styles
from frontend.streamlit_app.components.metric_card import render_metric_card
from frontend.streamlit_app.agent_client import create_session, send_message
from frontend.streamlit_app.components.wildfire_map import render_wildfire_map


# --------------------------------------------------
# Application configuration
# --------------------------------------------------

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
).rstrip("/")

logger = logging.getLogger(__name__)


# --------------------------------------------------
# Helper functions
# --------------------------------------------------

def get_status_indicator(status):
    """Return a visual indicator for a data source status."""
    status = str(status).strip().lower()

    if status in ("success", "connected", "ok"):
        return "🟢"

    if status in ("unknown", "unavailable", ""):
        return "⚪"

    return "🔴"


def request_api(endpoint: str, timeout: int = 30):
    """Send a GET request to the Wildfire Watch API."""
    url = f"{API_BASE_URL}{endpoint}"

    response = requests.get(
        url,
        timeout=timeout,
    )
    response.raise_for_status()

    return response.json()


def dataframe_from_api(data):
    """Convert an API response into a DataFrame safely."""
    if isinstance(data, list):
        return pd.DataFrame(data)

    if isinstance(data, dict):
        # Support common API response wrappers.
        for key in ("results", "items", "data"):
            if isinstance(data.get(key), list):
                return pd.DataFrame(data[key])

        return pd.DataFrame([data])

    return pd.DataFrame()


def validate_columns(df, required_columns, dataset_name):
    """Check whether a DataFrame contains the required columns."""
    missing = set(required_columns) - set(df.columns)

    if missing:
        logger.error(
            "%s is missing required columns: %s",
            dataset_name,
            sorted(missing),
        )
        return False

    return True


def prepare_map_coordinates(df):
    """Convert map coordinates to numeric values and remove invalid rows."""
    if df.empty:
        return df

    required_columns = {"longitude", "latitude"}

    if not required_columns.issubset(df.columns):
        return pd.DataFrame()

    result = df.copy()

    result["longitude"] = pd.to_numeric(
        result["longitude"],
        errors="coerce",
    )

    result["latitude"] = pd.to_numeric(
        result["latitude"],
        errors="coerce",
    )

    result = result.dropna(
        subset=["longitude", "latitude"],
    )

    return result


def format_number(value, default=0):
    """Safely format a numeric value as an integer."""
    try:
        if pd.isna(value):
            return default

        return int(float(value))

    except (TypeError, ValueError):
        return default


def format_map_value(value, default="Not available"):
    """Convert a value to display text without showing NaN."""
    if pd.isna(value):
        return default

    return str(value)


# --------------------------------------------------
# API data retrieval
# --------------------------------------------------

def refresh_backend_data():
    """Refresh wildfire data through the backend API."""
    response = requests.post(
        f"{API_BASE_URL}/api/v1/refresh/",
        timeout=120,
    )
    response.raise_for_status()

    return response.json()


@st.cache_data(ttl=60, show_spinner=False)
def fetch_active_fires():
    return request_api(
        "/api/v1/fires/",
        timeout=30,
    )


@st.cache_data(ttl=60, show_spinner=False)
def fetch_fire_hotspots():
    return request_api(
        "/api/v1/hotspots/",
        timeout=60,
    )


@st.cache_data(ttl=60, show_spinner=False)
def fetch_hotspot_clusters():
    return request_api(
        "/api/v1/hotspots/clusters/",
        timeout=60,
    )


@st.cache_data(ttl=60, show_spinner=False)
def fetch_analytics_summary():
    return request_api(
        "/api/v1/analytics/summary",
        timeout=60,
    )


# --------------------------------------------------
# Dashboard title
# --------------------------------------------------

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

loading_placeholder = st.empty()

# --------------------------------------------------
# Fetch data independently
# --------------------------------------------------

loading_placeholder.markdown(
    """
    <div class="loading-message">
        <span class="loading-hourglass">
            <span class="hourglass-top"></span>
            <span class="hourglass-bottom"></span>
        </span>
        <span>
            Loading wildfire intelligence and satellite observations...
        </span>
    </div>
    """,
    unsafe_allow_html=True,
)

fire_df = pd.DataFrame()
hotspot_df = pd.DataFrame()
cluster_df = pd.DataFrame()
analytics = {}

try:
    fire_df = dataframe_from_api(fetch_active_fires())

except requests.RequestException:
    logger.exception("Unable to retrieve CWFIS wildfire data.")
    st.error(
        "Unable to retrieve CWFIS wildfire data. "
        "Please check the backend API."
    )

except (ValueError, TypeError):
    logger.exception("Invalid CWFIS wildfire API response.")
    st.error("The CWFIS API returned an unexpected response.")


try:
    hotspot_df = dataframe_from_api(fetch_fire_hotspots())

except requests.RequestException:
    logger.exception("Unable to retrieve NASA FIRMS hotspot data.")
    st.error(
        "Unable to retrieve NASA FIRMS data. "
        "Please check the backend API."
    )

except (ValueError, TypeError):
    logger.exception("Invalid NASA FIRMS hotspot API response.")
    st.error("The NASA FIRMS API returned an unexpected response.")


try:
    cluster_df = dataframe_from_api(fetch_hotspot_clusters())

except requests.RequestException:
    logger.exception("Unable to retrieve NASA FIRMS cluster data.")
    st.error(
        "Unable to retrieve NASA FIRMS cluster data. "
        "Please check the backend API."
    )

except (ValueError, TypeError):
    logger.exception("Invalid NASA FIRMS cluster API response.")
    st.error("The hotspot cluster API returned an unexpected response.")


try:
    analytics_response = fetch_analytics_summary()

    if isinstance(analytics_response, dict):
        analytics = analytics_response
    else:
        logger.error("Analytics API returned an unexpected response type.")
        st.error("The analytics API returned an unexpected response.")

except requests.RequestException:
    logger.exception("Unable to retrieve wildfire analytics.")
    st.error(
        "Unable to retrieve wildfire analytics. "
        "Please check the backend API."
    )

except (ValueError, TypeError):
    logger.exception("Invalid wildfire analytics API response.")
    st.error("The analytics API returned an unexpected response.")

loading_placeholder.empty()

# --------------------------------------------------
# Validate data columns
# --------------------------------------------------

cluster_required_columns = [
    "acquisition_date",
    "hotspot_count",
    "max_frp",
    "cluster_id",
    "longitude",
    "latitude",
]

if not cluster_df.empty:
    if not validate_columns(
        cluster_df,
        cluster_required_columns,
        "NASA FIRMS hotspot clusters",
    ):
        st.warning(
            "Some hotspot cluster fields are missing. "
            "The cluster filters and map may be unavailable."
        )
        cluster_df = pd.DataFrame()



# --------------------------------------------------
# Sidebar: Monitoring control panel
# --------------------------------------------------

with st.sidebar:

    # Brand and platform identity
    st.markdown(
        """
        <div style="padding: 8px 0 16px 0;">
            <div style="font-size: 23px; font-weight: 750;">
                🔥 Wildfire Watch
            </div>
            <div style="
                font-size: 11px;
                font-weight: 600;
                letter-spacing: 1.2px;
                color: #94A3B8;
                margin-top: 5px;
            ">
                CANADA MONITORING PLATFORM
            </div>
            <div style="
                font-size: 13px;
                color: #94A3B8;
                margin-top: 10px;
            ">
                Canadian wildfire intelligence
                and satellite monitoring.
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # st.divider()

    # Data source health
    st.markdown("### Data source health")

    if analytics:
        cwfis_status = str(
            analytics.get("cwfis_status") or "Unknown"
        )
        firms_status = str(
            analytics.get("firms_status") or "Unknown"
        )
    else:
        cwfis_status = "Unknown"
        firms_status = "Unknown"

    with st.container(border=True):
        col1, col2 = st.columns([1.2, 1])

        with col1:
            st.markdown("**CWFIS**")

        with col2:
            st.markdown(
                f"{get_status_indicator(cwfis_status)} "
                f"{cwfis_status}"
            )

        col1, col2 = st.columns([1.2, 1])

        with col1:
            st.markdown("**NASA FIRMS**")

        with col2:
            st.markdown(
                f"{get_status_indicator(firms_status)} "
                f"{firms_status}"
            )

    st.caption(
        "CWFIS: Canadian Wildland Fire Information System. "
        "NASA FIRMS: Fire Information for Resource Management System."
    )

    # Data refresh
    st.markdown("### Data management")

    if st.button(
        "↻  Refresh wildfire data",
        type="primary",
        use_container_width=True,
        key="refresh_wildfire_data",
    ):
        try:
            with st.spinner("Refreshing wildfire data..."):
                refresh_result = refresh_backend_data()

                fetch_active_fires.clear()
                fetch_fire_hotspots.clear()
                fetch_hotspot_clusters.clear()
                fetch_analytics_summary.clear()

            observation_count = format_number(
                refresh_result.get("hotspot_observation_count", 0)
                if isinstance(refresh_result, dict)
                else 0
            )

            st.success(
                "Data refreshed successfully. "
                f"Retrieved {observation_count:,} satellite observations."
            )

            # st.rerun()

        except requests.RequestException:
            logger.exception("Unable to refresh wildfire data.")
            st.error(
                "Unable to refresh wildfire data. "
                "Please check the backend API."
            )

        except (ValueError, TypeError, AttributeError):
            logger.exception("Unexpected response from refresh endpoint.")
            st.error(
                "The refresh request returned an unexpected response."
            )

    st.caption(
        "Retrieve the latest available wildfire observations."
    )

    # st.divider()

    # About section
    with st.expander("About this dashboard"):
        st.markdown(
            """
            **Wildfire Watch Canada** combines:

            - **CWFIS:** Reported Canadian wildfire information.
            - **NASA FIRMS:** Satellite-based fire observations.
            - **Hotspot clustering:** Groups nearby satellite observations.

            This dashboard is intended for wildfire
            monitoring and data exploration.
            """
        )

    st.caption("Wildfire Watch Canada")


# --------------------------------------------------
# Hotspot filters and dashboard metrics
# --------------------------------------------------

# filter_col, metrics_col = st.columns([1, 3])
filter_col, metrics_col = st.columns([1.2, 2.8])

# --------------------------------------------------
# Left column: Hotspot cluster filters
# --------------------------------------------------

with filter_col:

    st.subheader("Filters")

    filtered_cluster_df = cluster_df.copy()

    if not cluster_df.empty:
        # Acquisition date filter
        available_dates = sorted(
            cluster_df["acquisition_date"]
            .dropna()
            .astype(str)
            .unique()
            .tolist(),
            reverse=True,
        )

        date_options = ["All dates"] + available_dates

        selected_date = st.selectbox(
            "Date",
            options=date_options,
            key="hotspot_acquisition_date",
        )

        if selected_date != "All dates":
            filtered_cluster_df = filtered_cluster_df[
                filtered_cluster_df["acquisition_date"].astype(str)
                == selected_date
            ]

        # Minimum cluster size filter
        valid_cluster_sizes = pd.to_numeric(
            cluster_df["hotspot_count"],
            errors="coerce",
        ).dropna()

        if not valid_cluster_sizes.empty:
            max_cluster_size = max(
                1,
                int(valid_cluster_sizes.max()),
            )

            minimum_cluster_size = st.slider(
                "Minimum observations per hotspot cluster",
                min_value=1,
                max_value=max_cluster_size,
                value=1,
                key="hotspot_minimum_cluster_size",
            )

            filtered_sizes = pd.to_numeric(
                filtered_cluster_df["hotspot_count"],
                errors="coerce",
            )

            filtered_cluster_df = filtered_cluster_df[
                filtered_sizes >= minimum_cluster_size
            ]

        st.caption(
            f"Showing {len(filtered_cluster_df):,} of "
            f"{len(cluster_df):,} clusters"
        )

    else:
        st.info("No hotspot clusters are available to filter.")


# --------------------------------------------------
# Right column: Dashboard metrics & KPI cards
# --------------------------------------------------

with metrics_col:

    st.subheader("Overview")

    filtered_cluster_count = len(filtered_cluster_df)

    if not filtered_cluster_df.empty:
        observation_counts = pd.to_numeric(
            filtered_cluster_df["hotspot_count"],
            errors="coerce",
        ).fillna(0)

        filtered_observation_count = int(
            observation_counts.sum()
        )

        largest_cluster = int(
            observation_counts.max()
        )

    else:
        filtered_observation_count = 0
        largest_cluster = 0

    # Active fires remain independent of hotspot filters.
    active_fire_count = format_number(
        analytics.get("active_fire_count", len(fire_df))
        if analytics
        else len(fire_df)
    )

    # Display KPI cards.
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

# --------------------------------------------------
# Filtered Fire Radiative Power
# --------------------------------------------------

if not filtered_cluster_df.empty:
    frp_values = pd.to_numeric(
        filtered_cluster_df["max_frp"],
        errors="coerce",
    ).dropna()

    filtered_highest_frp = (
        float(frp_values.max())
        if not frp_values.empty
        else None
    )

else:
    filtered_highest_frp = None


if filtered_highest_frp is not None:
    st.caption(
        f"Highest FRP in filtered clusters: "
        f"{filtered_highest_frp:.2f} MW"
    )
else:
    st.caption(
        "No FRP data available for the selected filters."
    )


# @st.fragment
# def render_map_section():

#     # --------------------------------------------------
#     # Map layer controls
#     # --------------------------------------------------

#     st.subheader("Map")

#     col1, col2 = st.columns(2)

#     with col1:
#         show_cwfis = st.checkbox(
#             "Show CWFIS reported wildfires",
#             value=True,
#             key="show_cwfis_layer",
#         )

#     with col2:
#         show_firms = st.checkbox(
#             "Show NASA FIRMS satellite hotspots",
#             value=True,
#             key="show_firms_layer",
#         )


#     # --------------------------------------------------
#     # Prepare normalized map data
#     # --------------------------------------------------

#     cwfis_map_df = pd.DataFrame()
#     firms_map_df = pd.DataFrame()


#     # CWFIS wildfire records
#     if not fire_df.empty:
#         if validate_columns(
#             fire_df,
#             [
#                 "fire_id",
#                 "area_hectares",
#                 "source",
#                 "longitude",
#                 "latitude",
#             ],
#             "CWFIS wildfire records",
#         ):
#             cwfis_map_df = prepare_map_coordinates(
#                 fire_df.copy()
#             )

#             if not cwfis_map_df.empty:
#                 cwfis_map_df["map_source"] = "CWFIS"

#                 cwfis_map_df["map_title"] = (
#                     "Fire ID: "
#                     + cwfis_map_df["fire_id"]
#                     .fillna("Not available")
#                     .astype(str)
#                 )

#                 cwfis_map_df["map_details"] = (
#                     "Reported fire area: "
#                     + pd.to_numeric(
#                         cwfis_map_df["area_hectares"],
#                         errors="coerce",
#                     ).map(
#                         lambda value: (
#                             f"{value:,.2f} hectares"
#                             if pd.notna(value)
#                             else "Not available"
#                         )
#                     )
#                 )

#                 cwfis_map_df["map_metric"] = (
#                     "Data source: "
#                     + cwfis_map_df["source"]
#                     .fillna("CWFIS")
#                     .astype(str)
#                 )


#     # NASA FIRMS hotspot clusters
#     if not filtered_cluster_df.empty:
#         firms_map_df = prepare_map_coordinates(
#             filtered_cluster_df.copy()
#         )

#         if not firms_map_df.empty:
#             firms_map_df["map_source"] = "NASA FIRMS"

#             firms_map_df["map_title"] = (
#                 "Hotspot Cluster "
#                 + firms_map_df["cluster_id"]
#                 .fillna("Unknown")
#                 .astype(str)
#             )

#             firms_map_df["map_details"] = (
#                 "Acquisition date: "
#                 + firms_map_df["acquisition_date"]
#                 .fillna("Not available")
#                 .astype(str)
#                 + " | Observations: "
#                 + pd.to_numeric(
#                     firms_map_df["hotspot_count"],
#                     errors="coerce",
#                 ).fillna(0).astype(int).astype(str)
#             )

#             firms_map_df["map_metric"] = (
#                 "Maximum FRP: "
#                 + pd.to_numeric(
#                     firms_map_df["max_frp"],
#                     errors="coerce",
#                 ).map(
#                     lambda value: (
#                         f"{value:.2f} MW"
#                         if pd.notna(value)
#                         else "Not available"
#                     )
#                 )
#             )


#     # --------------------------------------------------
#     # Build map layers
#     # --------------------------------------------------

#     layers = []

#     if show_cwfis and not cwfis_map_df.empty:
#         layers.append(
#             pdk.Layer(
#                 "ScatterplotLayer",
#                 data=cwfis_map_df,
#                 get_position="[longitude, latitude]",
#                 get_radius=6000,
#                 get_fill_color=[239, 68, 68, 220],
#                 get_line_color=[255, 255, 255, 200],
#                 line_width_min_pixels=1,
#                 stroked=True,
#                 pickable=True,
#                 auto_highlight=True,
#             )
#         )


#     if show_firms and not firms_map_df.empty:
#         layers.append(
#             pdk.Layer(
#                 "ScatterplotLayer",
#                 data=firms_map_df,
#                 get_position="[longitude, latitude]",
#                 get_radius="2000 + hotspot_count * 500",
#                 get_fill_color=[249, 115, 22, 200],
#                 get_line_color=[255, 220, 150, 220],
#                 line_width_min_pixels=1,
#                 stroked=True,
#                 pickable=True,
#                 auto_highlight=True,
#             )
#         )


#     # --------------------------------------------------
#     # Map legend
#     # --------------------------------------------------

#     legend_items = []

#     if show_cwfis and not cwfis_map_df.empty:
#         legend_items.append(
#             """
#             <div style="display:flex; align-items:center; gap:8px;">
#                 <span style="
#                     display:inline-block;
#                     width:12px;
#                     height:12px;
#                     min-width:12px;
#                     border-radius:50%;
#                     background-color:#EF4444;
#                 "></span>
#                 <span>CWFIS — Reported Wildfires</span>
#             </div>
#             """
#         )


#     if show_firms and not firms_map_df.empty:
#         legend_items.append(
#             """
#             <div style="display:flex; align-items:center; gap:8px;">
#                 <span style="
#                     display:inline-block;
#                     width:12px;
#                     height:12px;
#                     min-width:12px;
#                     border-radius:50%;
#                     background-color:#F97316;
#                 "></span>
#                 <span>NASA FIRMS — Satellite Hotspot Clusters</span>
#             </div>
#             """
#         )


#     if legend_items:
#         st.markdown(
#             f"""
#             <div style="
#                 display:flex;
#                 flex-wrap:wrap;
#                 align-items:center;
#                 gap:20px;
#                 padding:12px 16px;
#                 margin-bottom:12px;
#                 background-color:#1E293B;
#                 border:1px solid #475569;
#                 border-radius:8px;
#                 color:#E2E8F0;
#                 font-size:13px;
#             ">
#                 {''.join(legend_items)}
#             </div>
#             """,
#             unsafe_allow_html=True,
#         )


#     # --------------------------------------------------
#     # Display map
#     # --------------------------------------------------

#     view_state = pdk.ViewState(
#         latitude=56,
#         longitude=-105,
#         zoom=3.2,
#         pitch=0,
#     )


#     tooltip = {
#         "html": """
#             <div style="padding: 8px;">
#                 <div style="font-size: 13px; font-weight: bold;">
#                     {map_source}
#                 </div>

#                 <div style="font-size: 15px; font-weight: bold; margin-top: 5px;">
#                     {map_title}
#                 </div>

#                 <div style="margin-top: 8px;">
#                     {map_details}
#                 </div>

#                 <div style="margin-top: 5px;">
#                     {map_metric}
#                 </div>

#                 <div style="margin-top: 8px; font-size: 11px;">
#                     Latitude: {latitude}<br/>
#                     Longitude: {longitude}
#                 </div>
#             </div>
#         """,
#         "style": {
#             "backgroundColor": "#1E293B",
#             "color": "#F8FAFC",
#             "padding": "10px",
#             "borderRadius": "8px",
#         },
#     }


#     if layers:
#         deck = pdk.Deck(
#             layers=layers,
#             initial_view_state=view_state,
#             tooltip=tooltip,
#             map_style=pdk.map_styles.DARK,
#         )

#         st.pydeck_chart(
#             deck,
#             use_container_width=True,
#         )

#     else:
#         st.info(
#             "No map data to display. Check the selected layers "
#             "and data source availability."
#         )


    


# # --------------------------------------------------
# # Render map section
# # --------------------------------------------------

# render_map_section()


# --------------------------------------------------
# Render Folium wildfire monitoring map
# --------------------------------------------------

st.subheader("Wildfire Monitoring Map")

# Convert CWFIS DataFrame into a list of dictionaries.
cwfis_map_data = (
    fire_df.to_dict(orient="records")
    if not fire_df.empty
    else []
)

# Use the filtered NASA FIRMS clusters.
firms_map_data = (
    filtered_cluster_df.to_dict(orient="records")
    if not filtered_cluster_df.empty
    else []
)

# Render the reusable Folium map component.
@st.fragment
def render_map_fragment(
    cwfis_map_data,
    firms_map_data,
):
    map_start = time.perf_counter()

    render_wildfire_map(
        cwfis_fires=cwfis_map_data,
        firms_clusters=firms_map_data,
    )

    logger.info(
        "Wildfire map rendering took %.2f seconds",
        time.perf_counter() - map_start,
    )


render_map_fragment(
    cwfis_map_data,
    firms_map_data,
)


# --------------------------------------------------
# Daily hotspot trend
# --------------------------------------------------

st.subheader("Daily Satellite Hotspot Observations")

observations_by_date = analytics.get("observations_by_date", [])

if isinstance(observations_by_date, list) and observations_by_date:
    daily_df = pd.DataFrame(observations_by_date)

    required_trend_columns = [
        "acquisition_date",
        "observation_count",
    ]

    if validate_columns(
        daily_df,
        required_trend_columns,
        "Daily hotspot observations",
    ):
        daily_df["acquisition_date"] = pd.to_datetime(
            daily_df["acquisition_date"],
            errors="coerce",
        )

        daily_df["observation_count"] = pd.to_numeric(
            daily_df["observation_count"],
            errors="coerce",
        )

        daily_df = daily_df.dropna(
            subset=["acquisition_date", "observation_count"],
        )

        daily_df = daily_df.sort_values("acquisition_date")

        if not daily_df.empty:
            daily_df["observation_count"] = (
                daily_df["observation_count"].astype(int)
            )

            
            fig = px.area(
                daily_df,
                x="acquisition_date",
                y="observation_count",
                labels={
                    "acquisition_date": "Acquisition Date",
                    "observation_count": "Satellite Observations",
                },
            )

            # Area fill and trend line
            fig.update_traces(
                fill="tozeroy",
                fillcolor="rgba(249, 115, 22, 0.12)",
                line=dict(
                    color="#F97316",
                    width=3,
                    shape="spline",
                ),
                mode="lines+markers",
                marker=dict(
                    color="#F97316",
                    size=9,
                    line=dict(
                        color="#FFFFFF",
                        width=2,
                    ),
                ),
                hovertemplate=(
                    "<b>%{x|%b %d, %Y}</b><br>"
                    "Observations: %{y:,}"
                    "<extra></extra>"
                ),
            )

            # Highlight the latest observation
            latest_point = daily_df.iloc[-1]

            fig.add_scatter(
                x=[latest_point["acquisition_date"]],
                y=[latest_point["observation_count"]],
                mode="markers+text",
                marker=dict(
                    color="#F97316",
                    size=13,
                    line=dict(
                        color="#FFFFFF",
                        width=2,
                    ),
                ),
                text=[f'{latest_point["observation_count"]:,}'],
                textposition="top center",
                textfont=dict(
                    color="#FDBA74",
                    size=12,
                ),
                showlegend=False,
                hoverinfo="skip",
            )

            # Chart layout
            fig.update_layout(
                height=380,
                margin=dict(l=20, r=25, t=35, b=20),
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="rgba(0,0,0,0)",
                font=dict(
                    family="Arial",
                    color="#CBD5E1",
                    size=12,
                ),
                showlegend=False,
                hovermode="x unified",
                xaxis=dict(
                    title=None,
                    showgrid=False,
                    showline=True,
                    linecolor="#475569",
                    tickformat="%b %d",
                    tickfont=dict(size=11),
                ),
                yaxis=dict(
                    title=None,
                    rangemode="tozero",
                    showgrid=True,
                    gridcolor="rgba(148,163,184,0.15)",
                    zeroline=False,
                    tickformat=",",
                ),
                hoverlabel=dict(
                    bgcolor="#1E293B",
                    bordercolor="#F97316",
                    font_color="#FFFFFF",
                ),
            )

            st.plotly_chart(
                fig,
                use_container_width=True,
                config={
                    "displayModeBar": False,
                    "responsive": True,
                },
                key="daily_satellite_hotspot_chart",
            )

        else:
            st.info("No valid daily hotspot observations are available.")

    else:
        st.info("Daily hotspot trend data is incomplete.")

else:
    st.info("No daily hotspot trend data is available.")


# --------------------------------------------------
# Detailed wildfire records
# --------------------------------------------------

st.subheader("Detailed Wildfire Records")

with st.expander("CWFIS active fire records", expanded=False):
    if not fire_df.empty:
        st.dataframe(
            fire_df,
            use_container_width=True,
        )
    else:
        st.info("No CWFIS fire records are available.")


with st.expander("NASA FIRMS satellite hotspot records", expanded=False):
    if not hotspot_df.empty:
        st.dataframe(
            hotspot_df,
            use_container_width=True,
        )
    else:
        st.info("No NASA FIRMS hotspot records are available.")


with st.expander("NASA FIRMS hotspot cluster summaries", expanded=False):
    if not filtered_cluster_df.empty:
        st.dataframe(
            filtered_cluster_df,
            use_container_width=True,
        )
    else:
        st.info("No clusters match the selected filters.")


# --------------------------------------------------
# Floating AI Assistant
# --------------------------------------------------
@st.fragment
def render_floating_ai_assistant():
    """Render the floating Wildfire Watch AI chat assistant."""

    # Initialize chat state
    if "show_ai_assistant" not in st.session_state:
        st.session_state.show_ai_assistant = False

    if "agent_session_id" not in st.session_state:
        st.session_state.agent_session_id = None

    if "agent_messages" not in st.session_state:
        st.session_state.agent_messages = []


    # Floating widget and chat panel styles
    st.markdown(
        """
        <style>

        /* ------------------------------------------
           Floating assistant button
        ------------------------------------------ */

        .st-key-ai_float_button {
            position: fixed !important;
            right: 26px !important;
            bottom: 26px !important;
            z-index: 999999 !important;
            width: 80px !important;
            height: 80px !important;
            background: transparent !important;
        }

        .st-key-ai_float_button button,
        .st-key-ai_float_button button:hover,
        .st-key-ai_float_button button:focus,
        .st-key-ai_float_button button:active {
            width: 80px !important;
            height: 80px !important;
            min-height: 80px !important;
            padding: 0 !important;

            background: transparent !important;
            background-color: transparent !important;
            border: none !important;
            outline: none !important;
            border-radius: 0 !important;
            box-shadow: none !important;

            color: transparent !important;
            font-size: 0 !important;
            transform: none !important;

            position: relative !important;
        overflow: visible !important;
        }

        /* White outline behind the orange flame */
        .st-key-ai_float_button button::before {
            content: "";
            position: absolute;
            width: 80px;
            height: 80px;
            top: 0;
            left: 0;

            background-color: #FFFFFF;

            -webkit-mask: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='white' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'%3E%3Crect x='3' y='8' width='18' height='13' rx='3'/%3E%3Cpath d='M12 3v5M8 3h8M3 13H1M23 13h-2'/%3E%3Ccircle cx='9' cy='14' r='1'/%3E%3Ccircle cx='15' cy='14' r='1'/%3E%3Cpath d='M9 18h6'/%3E%3C/svg%3E") center / 100% 100% no-repeat;

            mask: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='white' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'%3E%3Crect x='3' y='8' width='18' height='13' rx='3'/%3E%3Cpath d='M12 3v5M8 3h8M3 13H1M23 13h-2'/%3E%3Ccircle cx='9' cy='14' r='1'/%3E%3Ccircle cx='15' cy='14' r='1'/%3E%3Cpath d='M9 18h6'/%3E%3C/svg%3E") center / 100% 100% no-repeat;

            transform: scale(1.10);
            transition: transform 0.2s ease;
        }

        /* Orange flame layered over the white outline */
        .st-key-ai_float_button button::after {
            content: "";
            position: absolute;
            width: 80px;
            height: 80px;
            top: 0;
            left: 0;

            background-color: #F97316;

            -webkit-mask: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='white' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'%3E%3Crect x='3' y='8' width='18' height='13' rx='3'/%3E%3Cpath d='M12 3v5M8 3h8M3 13H1M23 13h-2'/%3E%3Ccircle cx='9' cy='14' r='1'/%3E%3Ccircle cx='15' cy='14' r='1'/%3E%3Cpath d='M9 18h6'/%3E%3C/svg%3E") center / 100% 100% no-repeat;

            mask: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='white' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'%3E%3Crect x='3' y='8' width='18' height='13' rx='3'/%3E%3Cpath d='M12 3v5M8 3h8M3 13H1M23 13h-2'/%3E%3Ccircle cx='9' cy='14' r='1'/%3E%3Ccircle cx='15' cy='14' r='1'/%3E%3Cpath d='M9 18h6'/%3E%3C/svg%3E") center / 100% 100% no-repeat;

            transition: transform 0.2s ease, filter 0.2s ease;
        }

        .st-key-ai_float_button button:hover::before {
            transform: scale(1.15);
        }

        .st-key-ai_float_button button:hover::after {
            transform: scale(1.05);
            filter: drop-shadow(0 0 7px rgba(249, 115, 22, 0.75));
        }


        /* ------------------------------------------
           Floating chat panel
        ------------------------------------------ */

        .st-key-ai_chat_panel {
            position: fixed !important;
            right: 26px !important;
            bottom: 100px !important;

            width: min(400px, calc(100vw - 32px)) !important;
            height: min(800px, calc(100vh - 125px)) !important;

            z-index: 999998 !important;

            background: #0F172A !important;
            color: #F8FAFC !important;

            border: 1px solid #334155 !important;
            border-radius: 18px !important;

            box-shadow: 0 12px 40px rgba(0, 0, 0, 0.45) !important;

            overflow: hidden !important;
            padding: 16px !important;

            opacity: 1 !important;
            isolation: isolate !important;

            font-family: "Inter", "Segoe UI", sans-serif !important;
        }

        .st-key-ai_chat_panel,
        .st-key-ai_chat_panel [data-testid="stVerticalBlock"],
        .st-key-ai_chat_panel [data-testid="stVerticalBlockBorderWrapper"] {
            background-color: #0F172A !important;
        }


        /* ------------------------------------------
           Chat heading and subtitle
        ------------------------------------------ */

        .ai-chat-heading {
            font-family: "Inter", "Segoe UI", sans-serif !important;
            font-size: 20px !important;
            font-weight: 700 !important;
            letter-spacing: -0.5px;
            line-height: 1.3;
            color: #F8FAFC !important;
        }

        .ai-chat-subtitle {
            font-size: 12px !important;
            font-weight: 400 !important;
            letter-spacing: 0.2px;
            line-height: 1.5;
            color: #94A3B8 !important;
        }


        /* ------------------------------------------
           Chat message typography
        ------------------------------------------ */

        .st-key-ai_chat_panel [data-testid="stChatMessage"] {
            font-family: "Inter", "Segoe UI", sans-serif !important;
            font-size: 14.5px !important;
            line-height: 1.6 !important;
            letter-spacing: 0.1px;

            background: transparent !important;
            border: none !important;
            box-shadow: none !important;

            padding: 8px 2px !important;
            margin-bottom: 12px !important;

            color: #F8FAFC !important;
        }

        .st-key-ai_chat_panel [data-testid="stChatMessage"] p {
            font-size: 14.5px !important;
            line-height: 1.65 !important;
            margin-bottom: 10px !important;
            color: #F8FAFC !important;
        }

        .st-key-ai_chat_panel [data-testid="stChatMessage"] h1,
        .st-key-ai_chat_panel [data-testid="stChatMessage"] h2,
        .st-key-ai_chat_panel [data-testid="stChatMessage"] h3 {
            color: #F8FAFC !important;
            font-weight: 650 !important;
            letter-spacing: -0.3px;
            line-height: 1.4 !important;
        }

        .st-key-ai_chat_panel [data-testid="stChatMessage"] li {
            font-size: 14px !important;
            line-height: 1.6 !important;
            margin-bottom: 5px;
        }

        .st-key-ai_chat_panel [data-testid="stChatMessage"] strong {
            color: #FFFFFF !important;
            font-weight: 650 !important;
        }


        /* ------------------------------------------
           User and assistant message appearance
        ------------------------------------------ */

        .st-key-ai_chat_panel
        [data-testid="stChatMessage"]:has(
            [data-testid="chatAvatarIcon-assistant"]
        ) {
            background: transparent !important;
        }

        .st-key-ai_chat_panel
        [data-testid="stChatMessage"]:has(
            [data-testid="chatAvatarIcon-user"]
        ) {
            background: #1E3A5F !important;
            border: 1px solid #315A85 !important;
            border-radius: 12px !important;
            padding: 12px !important;
        }

        .st-key-ai_chat_panel
        [data-testid="stChatMessage"]:has(
            [data-testid="chatAvatarIcon-assistant"]
        ) [data-testid="stMarkdownContainer"] {
            background: transparent !important;
            color: #F8FAFC !important;
        }

        .st-key-ai_chat_panel
        [data-testid="chatMessageContent"] {
            background: transparent !important;
            color: #F8FAFC !important;
        }

        .st-key-ai_chat_panel [data-testid="stMarkdownContainer"] p {
            color: #F8FAFC !important;
        }


        /* ------------------------------------------
           Chat input
        ------------------------------------------ */

        .st-key-ai_chat_panel input {
            font-family: "Inter", "Segoe UI", sans-serif !important;
            font-size: 14px !important;

            background-color: #1E293B !important;
            color: #FFFFFF !important;

            border: 1px solid #475569 !important;
        }

        .st-key-ai_chat_panel input::placeholder {
            color: #94A3B8 !important;
        }


        /* ------------------------------------------
           Chat buttons
        ------------------------------------------ */

        .st-key-ai_chat_panel button {
            border-radius: 9px !important;
        }


        /* ------------------------------------------
           Mobile layout
        ------------------------------------------ */

        @media (max-width: 600px) {
            .st-key-ai_float_button {
                right: 16px !important;
                bottom: 16px !important;
            }

            .st-key-ai_chat_panel {
                right: 8px !important;
                bottom: 82px !important;

                width: calc(100vw - 16px) !important;
                height: calc(100vh - 105px) !important;
            }
        }

        </style>
        """,
        unsafe_allow_html=True,
    )


    # ----------------------------------------------
    # Floating chat button
    # ----------------------------------------------

    with st.container(key="ai_float_button"):
        if st.button(
            " ",
            key="toggle_ai_assistant",
            help="Open Wildfire AI Assistant",
        ):
            st.session_state.show_ai_assistant = (
                not st.session_state.show_ai_assistant
            )
            # st.rerun()


    # ----------------------------------------------
    # Chat panel
    # ----------------------------------------------

    if st.session_state.show_ai_assistant:
        with st.container(
            key="ai_chat_panel",
            border=True,
        ):

            # Chat header
            header_col, close_col = st.columns([5, 1])

            with header_col:
                st.markdown(
                    '<div class="ai-chat-heading">🔥 Wildfire Watch AI</div>'
                    '<div class="ai-chat-subtitle">'
                    'Your Canadian wildfire intelligence assistant'
                    '</div>',
                    unsafe_allow_html=True,
                )

            with close_col:
                if st.button(
                    "✕",
                    key="close_ai_assistant",
                    help="Close assistant",
                ):
                    st.session_state.show_ai_assistant = False
                    # st.rerun()


            # New conversation
            if st.button(
                "＋ New conversation",
                key="new_ai_conversation",
                use_container_width=True,
            ):
                st.session_state.agent_session_id = None
                st.session_state.agent_messages = []
                # st.rerun()


            st.divider()


            # Conversation history
            with st.container(height=350):
                if not st.session_state.agent_messages:
                    st.markdown(
                        """
                        **Hello! 👋**

                        I'm your Wildfire Watch AI assistant.

                        You can ask me about:

                        - Active wildfires across Canada
                        - NASA FIRMS satellite observations
                        - Hotspot clusters
                        - Recent wildfire activity
                        - Wildfire data and analytics
                        """
                    )

                for message in st.session_state.agent_messages:
                    with st.chat_message(message["role"]):
                        st.markdown(message["content"])


            # Message input
            with st.form(
                key="ai_chat_form",
                clear_on_submit=True,
            ):
                prompt = st.text_input(
                    "Message",
                    placeholder="Ask about wildfire activity...",
                    label_visibility="collapsed",
                )

                submitted = st.form_submit_button(
                    "Send",
                    use_container_width=True,
                    type="primary",
                )


            # Process submitted message
            if submitted and prompt.strip():
                user_message = prompt.strip()

                st.session_state.agent_messages.append({
                    "role": "user",
                    "content": user_message,
                })

                try:
                    with st.spinner("Analyzing..."):
                        # Create an ADK session when needed.
                        if st.session_state.agent_session_id is None:
                            st.session_state.agent_session_id = create_session()

                        answer = send_message(
                            st.session_state.agent_session_id,
                            user_message,
                        )

                    if not answer:
                        answer = (
                            "The agent returned no text response. "
                            "Please try asking again."
                        )

                    st.session_state.agent_messages.append({
                        "role": "assistant",
                        "content": answer,
                    })

                except requests.RequestException:
                    logger.exception(
                        "Unable to communicate with the Wildfire Watch AI agent."
                    )

                    st.session_state.agent_messages.append({
                        "role": "assistant",
                        "content": (
                            "Sorry, I couldn't connect to the AI assistant. "
                            "Please check that the ADK agent is running "
                            "and try again."
                        ),
                    })

                except Exception:
                    logger.exception(
                        "Unexpected error while processing an AI chat message."
                    )

                    st.session_state.agent_messages.append({
                        "role": "assistant",
                        "content": (
                            "Sorry, something went wrong while processing "
                            "your request. Please try again."
                        ),
                    })

                # st.rerun()


# --------------------------------------------------
# Render floating assistant
# --------------------------------------------------

render_floating_ai_assistant()