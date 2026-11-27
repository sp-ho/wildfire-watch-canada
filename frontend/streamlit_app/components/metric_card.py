
import streamlit as st


def render_metric_card(
    label: str,
    value: str,
    description: str,
    icon: str = "📊",
):
    card_html = f"""
    <div class="metric-card">
        <div class="metric-label">
            {icon} &nbsp; {label}
        </div>
        <div class="metric-value">
            {value}
        </div>
        <div class="metric-description">
            {description}
        </div>
    </div>
    """

    st.html(card_html)
