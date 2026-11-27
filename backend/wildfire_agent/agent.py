
from google.adk.agents import Agent

from .prompts import WILDFIRE_AGENT_INSTRUCTION
from .tools import (
    get_active_fires,
    get_hotspot_clusters,
    get_wildfire_analytics,
)


MODEL = "gemini-3.8-flash"


root_agent = Agent(
    model=MODEL,
    name="wildfire_watch_agent",
    description=(
        "An AI assistant that explains Canadian wildfire "
        "activity using CWFIS and NASA FIRMS data."
    ),
    instruction=WILDFIRE_AGENT_INSTRUCTION,
    tools=[
        get_active_fires,
        get_hotspot_clusters,
        get_wildfire_analytics,
    ],
)
