
import os
import requests
import pandas as pd
import pydeck as pdk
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

@st.cache_data(ttl=300)
def fetch_active_fires():
    response = requests.get(
        f"{API_BASE_URL}/api/v1/fires",
        timeout=30,
    )
    response.raise_for_status()
    return response.json()


try:
    fires = fetch_active_fires()
    df = pd.DataFrame(fires)

    st.metric("Reported active fires", len(df))

    if not df.empty:
        st.subheader("Wildfire locations across Canada")

        layer = pdk.Layer(
            "ScatterplotLayer",
            data=df,
            get_position="[longitude, latitude]",
            get_radius=5000,
            get_fill_color=[220, 50, 50, 180],
            pickable=True,
            auto_highlight=True,
        )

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
                Area (ha): {area_hectares}
            """,
            "style": {
                "backgroundColor": "white",
                "color": "black",
            },
        }

        deck = pdk.Deck(
            layers=[layer],
            initial_view_state=view_state,
            tooltip=tooltip,
        )

        st.pydeck_chart(deck, use_container_width=True)

        st.subheader("Active fire records")
        st.dataframe(df, use_container_width=True)

    else:
        st.info("No active fire records were returned by the data source.")

except requests.RequestException as error:
    st.error(f"Unable to retrieve wildfire data: {error}")

except Exception as error:
    st.error(f"An unexpected error occurred: {error}")
