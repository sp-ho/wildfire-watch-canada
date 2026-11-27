
import streamlit as st


def apply_custom_styles():
    st.markdown(
        """
        <style>
        /* Main application background */
        .stApp {
            background-color: #0B1120;
        }

        /* Main content spacing */
        .block-container {
            padding-top: 2rem;
            padding-bottom: 3rem;
            max-width: 1600px;
        }

        /* Sidebar */
        [data-testid="stSidebar"] {
            background-color: #111827;
            border-right: 1px solid #263247;
        }

        /* Main title */
        .main-title {
            font-size: 2.1rem;
            font-weight: 750;
            color: #F8FAFC;
            letter-spacing: -0.8px;
            margin-bottom: 0.2rem;
        }

        .subtitle {
            color: #94A3B8;
            font-size: 0.95rem;
            margin-bottom: 1.5rem;
        }

        /* KPI cards */
        .metric-card {
            background: linear-gradient(
                145deg,
                #1E293B,
                #172033
            );
            border: 1px solid #334155;
            border-radius: 12px;
            padding: 20px;
            min-height: 125px;
        }

        .metric-label {
            color: #94A3B8;
            font-size: 0.85rem;
            font-weight: 500;
        }

        .metric-value {
            color: #F8FAFC;
            font-size: 2rem;
            font-weight: 750;
            margin-top: 10px;
        }

        .metric-description {
            color: #64748B;
            font-size: 0.75rem;
            margin-top: 4px;
        }

        /* Section headings */
        .section-title {
            font-size: 1.15rem;
            font-weight: 650;
            color: #F1F5F9;
            margin-top: 1rem;
            margin-bottom: 0.8rem;
        }

        /* Dividers */
        hr {
            border-color: #263247;
        }

        /* Buttons */
        .stButton > button {
            border-radius: 8px;
            font-weight: 600;
            border: 1px solid #475569;
        }

        .stButton > button[kind="primary"] {
            background-color: #EA580C;
            border-color: #EA580C;
            color: white;
        }

        /* Dataframe and chart containers */
        [data-testid="stVerticalBlockBorderWrapper"] {
            border-color: #263247;
            border-radius: 12px;
        }

        /* Map legend */
        .map-legend {
            display: flex;
            flex-wrap: wrap;
            gap: 20px;
            align-items: center;
            padding: 12px 16px;
            margin-bottom: 12px;
            background-color: rgba(30, 41, 59, 0.75);
            border: 1px solid rgba(148, 163, 184, 0.25);
            border-radius: 8px;
        }

        .legend-item {
            display: flex;
            align-items: center;
            gap: 8px;
            font-size: 13px;
            color: #e2e8f0;
            transition: opacity 0.2s ease;
        }

        .legend-item:hover {
            opacity: 0.8;
        }

        .legend-dot {
            width: 12px;
            height: 12px;
            border-radius: 50%;
            display: inline-block;
        }

        .cwfis-dot {
            background-color: rgb(239, 68, 68);
        }

        .firms-dot {
            background-color: rgb(249, 115, 22);
        }

        /* Sidebar refresh button */
        .st-key-refresh_wildfire_data button {
            background-color: #F97316 !important;
            color: #FFFFFF !important;
            border: 1px solid #EA580C !important;
            border-radius: 8px !important;
            font-weight: 600 !important;
        }

        .st-key-refresh_wildfire_data button:hover {
            background-color: #EA580C !important;
            border-color: #C2410C !important;
            color: #FFFFFF !important;
        }

        .st-key-refresh_wildfire_data button:focus {
            box-shadow: 0 0 0 2px rgba(249, 115, 22, 0.3) !important;
        }

        /* Initial dashboard loading message */
        [data-testid="stAlert"] {
            border-radius: 8px;
        }

        /* Animated dashboard loading message */
        .loading-message {
            display: flex;
            align-items: center;
            gap: 12px;

            padding: 12px 16px;
            margin: 12px 0 20px 0;

            background-color: #1E293B;
            border: 1px solid #334155;
            border-radius: 8px;

            color: #CBD5E1;
            font-size: 14px;
            font-weight: 500;
        }

        /* Animated CSS hourglass */
        .loading-hourglass {
            position: relative;
            display: inline-block;
            width: 22px;
            height: 26px;
            flex-shrink: 0;

            animation: rotate-hourglass 2s ease-in-out infinite;
            transform-origin: center;
        }

        .hourglass-top,
        .hourglass-bottom {
            position: absolute;
            left: 3px;
            width: 16px;
            height: 10px;
            border: 2px solid #F97316;
        }

        .hourglass-top {
            top: 1px;
            border-radius: 3px 3px 1px 1px;
            border-bottom: none;
        }

        .hourglass-bottom {
            bottom: 1px;
            border-radius: 1px 1px 3px 3px;
            border-top: none;
        }

        .loading-hourglass::before {
            content: "";
            position: absolute;
            left: 5px;
            top: 11px;
            width: 12px;
            height: 4px;
            background: #F97316;
            clip-path: polygon(0 0, 100% 0, 50% 100%);
        }

        .loading-hourglass::after {
            content: "";
            position: absolute;
            left: 5px;
            bottom: 5px;
            width: 12px;
            height: 5px;
            background: #F97316;
            clip-path: polygon(50% 0, 100% 100%, 0 100%);
        }

        @keyframes rotate-hourglass {
            0%, 35% {
                transform: rotate(0deg);
            }

            45%, 85% {
                transform: rotate(180deg);
            }

            100% {
                transform: rotate(360deg);
            }
        }

        </style>
        """,
        unsafe_allow_html=True,
    )
