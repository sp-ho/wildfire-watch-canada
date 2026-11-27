import os

import pandas as pd
import pydeck as pdk
import requests
import streamlit as st

from frontend.streamlit_app.styles import apply_custom_styles
from frontend.streamlit_app.components.metric_card import (
    render_metric_card,
)
from frontend.streamlit_app.agent_client import (
    create_session,
    send_message,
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


# --------------------------------------------------
# Floating AI Assistant
# --------------------------------------------------

def render_floating_ai_assistant():

    # Initialize chat state
    if "show_ai_assistant" not in st.session_state:
        st.session_state.show_ai_assistant = False

    if "agent_session_id" not in st.session_state:
        st.session_state.agent_session_id = None

    if "agent_messages" not in st.session_state:
        st.session_state.agent_messages = []

    # Floating widget styles
    st.markdown(
        """
        <style>
        /* Floating AI assistant container */
        .st-key-ai_float_button {
            position: fixed !important;
            right: 26px !important;
            bottom: 26px !important;
            z-index: 999999 !important;
            width: 72px !important;
            height: 72px !important;
            background: transparent !important;
        }

        /* Remove all button backgrounds and borders */
        .st-key-ai_float_button button,
        .st-key-ai_float_button button:hover,
        .st-key-ai_float_button button:focus,
        .st-key-ai_float_button button:active {
            width: 72px !important;
            height: 72px !important;
            min-height: 72px !important;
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
        }

        /* Standalone flame icon */
        .st-key-ai_float_button button::before {
            content: "";
            display: block;
            width: 54px;
            height: 54px;
            margin: auto;

            background-color: #F97316;

            -webkit-mask: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='white'%3E%3Cpath d='M12.96 2.31c.2 3.1-1.47 4.65-2.91 6.1-1.2 1.2-2.3 2.3-2.3 4.2a4.25 4.25 0 0 0 8.5 0c0-.85-.25-1.65-.7-2.32 2.15 1.43 3.45 3.85 3.45 6.46a7 7 0 0 1-14 0c0-3.25 1.35-5.65 3.5-7.95 1.55-1.66 3.45-3.7 4.46-6.49Z'/%3E%3Cpath d='M12 13.5c.95 1.1 1.5 1.9 1.5 3a1.5 1.5 0 0 1-3 0c0-.9.55-2 1.5-3Z'/%3E%3C/svg%3E") center / contain no-repeat;

            mask: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='white'%3E%3Cpath d='M12.96 2.31c.2 3.1-1.47 4.65-2.91 6.1-1.2 1.2-2.3 2.3-2.3 4.2a4.25 4.25 0 0 0 8.5 0c0-.85-.25-1.65-.7-2.32 2.15 1.43 3.45 3.85 3.45 6.46a7 7 0 0 1-14 0c0-3.25 1.35-5.65 3.5-7.95 1.55-1.66 3.45-3.7 4.46-6.49Z'/%3E%3Cpath d='M12 13.5c.95 1.1 1.5 1.9 1.5 3a1.5 1.5 0 0 1-3 0c0-.9.55-2 1.5-3Z'/%3E%3C/svg%3E") center / contain no-repeat;

            transition: transform 0.2s ease, filter 0.2s ease;
        }

        /* Subtle hover effect without a background */
        .st-key-ai_float_button button:hover::before {
            transform: scale(1.15);
            filter: drop-shadow(0 0 7px rgba(249, 115, 22, 0.75));
        }

        /* Mobile positioning */
        @media (max-width: 600px) {
            .st-key-ai_float_button {
                right: 16px !important;
                bottom: 16px !important;
            }
        }

        /* Solid floating chat panel */
        .st-key-ai_chat_panel {
            position: fixed !important;
            right: 26px !important;
            bottom: 100px !important;
            width: min(400px, calc(100vw - 32px)) !important;
            height: min(600px, calc(100vh - 125px)) !important;
            z-index: 999998 !important;
            background: #0F172A !important;
            color: #F8FAFC !important;
            border: 1px solid #334155 !important;
            border-radius: 18px !important;
            box-shadow: 0 12px 40px rgba(0, 0, 0, 0.45) !important;
            overflow-y: auto !important;
            padding: 16px !important;
            opacity: 1 !important;
            isolation: isolate !important;
        }

        /* Ensure all panel content is readable */
        .st-key-ai_chat_panel,
        .st-key-ai_chat_panel [data-testid="stVerticalBlock"],
        .st-key-ai_chat_panel [data-testid="stVerticalBlockBorderWrapper"] {
            background-color: #0F172A !important;
        }

        /* Chat heading */
        .ai-chat-heading {
            font-size: 19px;
            font-weight: 700;
            color: #F8FAFC !important;
        }

        .ai-chat-subtitle {
            font-size: 12px;
            color: #CBD5E1 !important;
        }

        /* Modern chat typography */
        .st-key-ai_chat_panel {
            font-family: "Inter", "Segoe UI", sans-serif !important;
        }

        /* Chat heading */
        .ai-chat-heading {
            font-family: "Inter", "Segoe UI", sans-serif !important;
            font-size: 20px !important;
            font-weight: 700 !important;
            letter-spacing: -0.5px;
            line-height: 1.3;
            color: #F8FAFC !important;
        }

        /* Subtitle */
        .ai-chat-subtitle {
            font-size: 12px !important;
            font-weight: 400 !important;
            letter-spacing: 0.2px;
            line-height: 1.5;
            color: #94A3B8 !important;
        }

        /* Assistant and user message text */
        .st-key-ai_chat_panel [data-testid="stChatMessage"] {
            font-family: "Inter", "Segoe UI", sans-serif !important;
            font-size: 14.5px !important;
            line-height: 1.6 !important;
            letter-spacing: 0.1px;
        }

        /* Response paragraphs */
        .st-key-ai_chat_panel [data-testid="stChatMessage"] p {
            font-size: 14.5px !important;
            line-height: 1.65 !important;
            margin-bottom: 10px !important;
        }

        /* Response headings */
        .st-key-ai_chat_panel [data-testid="stChatMessage"] h1,
        .st-key-ai_chat_panel [data-testid="stChatMessage"] h2,
        .st-key-ai_chat_panel [data-testid="stChatMessage"] h3 {
            color: #F8FAFC !important;
            font-weight: 650 !important;
            letter-spacing: -0.3px;
            line-height: 1.4 !important;
        }

        /* Lists in assistant responses */
        .st-key-ai_chat_panel [data-testid="stChatMessage"] li {
            font-size: 14px !important;
            line-height: 1.6 !important;
            margin-bottom: 5px;
        }

        /* Bold text */
        .st-key-ai_chat_panel [data-testid="stChatMessage"] strong {
            color: #FFFFFF !important;
            font-weight: 650 !important;
        }

        /* Chat input */
        .st-key-ai_chat_panel input {
            font-family: "Inter", "Segoe UI", sans-serif !important;
            font-size: 14px !important;
        }

        /* Chat messages */
        .st-key-ai_chat_panel [data-testid="stChatMessage"] {
            background: transparent !important;
            border: none !important;
            box-shadow: none !important;
            padding: 8px 2px !important;
            margin-bottom: 12px !important;
            color: #F8FAFC !important;
        }

        /* Keep the assistant response transparent */
        .st-key-ai_chat_panel
        [data-testid="stChatMessage"]:has(
            [data-testid="chatAvatarIcon-assistant"]
        ) {
            background: transparent !important;
        }

        /* Style user messages as subtle blue bubbles */
        .st-key-ai_chat_panel
        [data-testid="stChatMessage"]:has(
            [data-testid="chatAvatarIcon-user"]
        ) {
            background: #1E3A5F !important;
            border: 1px solid #315A85 !important;
            border-radius: 12px !important;
            padding: 12px !important;
        }

        /* Assistant response text */
        .st-key-ai_chat_panel
        [data-testid="stChatMessage"]:has(
            [data-testid="chatAvatarIcon-assistant"]
        ) [data-testid="stMarkdownContainer"] {
            background: transparent !important;
            color: #F8FAFC !important;
        }

        /* Prevent nested content from introducing unwanted backgrounds */
        .st-key-ai_chat_panel
        [data-testid="chatMessageContent"] {
            background: transparent !important;
            color: #F8FAFC !important;
        }

        .st-key-ai_chat_panel
        [data-testid="stMarkdownContainer"] p {
            color: #F8FAFC !important;
        }

        .st-key-ai_chat_panel [data-testid="stMarkdownContainer"] p {
            color: #F8FAFC !important;
        }

        /* Input field */
        .st-key-ai_chat_panel input {
            background-color: #1E293B !important;
            color: #FFFFFF !important;
            border: 1px solid #475569 !important;
        }

        .st-key-ai_chat_panel input::placeholder {
            color: #94A3B8 !important;
        }

        /* Buttons inside chat panel */
        .st-key-ai_chat_panel button {
            border-radius: 9px !important;
        }

        /* Mobile layout */
        @media (max-width: 600px) {
            .st-key-ai_chat_panel {
                right: 8px !important;
                bottom: 82px !important;
                width: calc(100vw - 16px) !important;
                height: calc(100vh - 105px) !important;
            }

            .st-key-ai_float_button {
                right: 16px !important;
                bottom: 16px !important;
            }
        }
        </style>

        """,
        unsafe_allow_html=True,
    )

    # Floating chat button
    with st.container(key="ai_float_button"):
        if st.button(
            " ",
            key="toggle_ai_assistant",
            help="Open Wildfire AI Assistant",
        ):
            st.session_state.show_ai_assistant = (
                not st.session_state.show_ai_assistant
            )
            st.rerun()

    # Display chat panel only when opened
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
                    st.rerun()

            # New conversation
            if st.button(
                "＋ New conversation",
                key="new_ai_conversation",
                use_container_width=True,
            ):
                st.session_state.agent_session_id = None
                st.session_state.agent_messages = []
                st.rerun()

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

            if submitted and prompt.strip():

                user_message = prompt.strip()

                st.session_state.agent_messages.append({
                    "role": "user",
                    "content": user_message,
                })

                try:
                    # Create an ADK session when needed
                    if st.session_state.agent_session_id is None:
                        st.session_state.agent_session_id = create_session()

                    with st.spinner("Analyzing wildfire data..."):

                        answer = send_message(
                            st.session_state.agent_session_id,
                            user_message,
                        )

                    if not answer:
                        answer = "The agent returned no text response."

                    st.session_state.agent_messages.append({
                        "role": "assistant",
                        "content": answer,
                    })

                except Exception as exc:
                    st.session_state.agent_messages.append({
                        "role": "assistant",
                        "content": (
                            f"Sorry, I couldn't retrieve a response. "
                            f"Error: {exc}"
                        ),
                    })

                st.rerun()


# Render floating assistant
render_floating_ai_assistant()
