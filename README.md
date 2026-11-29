# 🔥 Wildfire Watch Canada

**Canadian Wildfire Intelligence & Satellite Monitoring Platform**

Wildfire Watch Canada is a wildfire monitoring and data exploration application that combines reported wildfire information with satellite-based fire observations across Canada.

The application uses **FastAPI** to provide wildfire data and analytics through REST APIs and **Streamlit** to present an interactive dashboard with maps, hotspot filters, analytics, and an AI-powered assistant.

## Dashboard Preview

![Metric](docs/img/wildfire_watch_canada_10.png)

![Map](docs/img/wildfire_watch_canada_8.png)

![AI assistant](docs/img/wildfire_watch_canada_9.png)

## Key Features

### 1. Wildfire Monitoring

- Retrieves reported Canadian wildfire information from the Canadian Wildland Fire Information System (CWFIS).
- Retrieves satellite-based fire observations from NASA FIRMS.
- Focuses on Canadian geographic coverage.
- Displays wildfire and satellite hotspot information on an interactive map.

### 2. Satellite Hotspot Clustering

- Aggregates nearby NASA FIRMS observations using DBSCAN clustering.
- Summarizes hotspot clusters by location and acquisition date.
- Displays the number of observations within each cluster.
- Provides maximum and average Fire Radiative Power (FRP) statistics.

### 3. Interactive Dashboard

- Displays key monitoring metrics:
  - Active fires
  - Satellite observations
  - Hotspot clusters
  - Largest hotspot cluster
- Supports filtering hotspot clusters by acquisition date.
- Supports filtering by minimum observations per cluster.
- Displays the highest FRP among the filtered clusters.
- Provides daily satellite hotspot trends.
- Includes expandable tables for detailed wildfire and hotspot records.

### 4. Interactive Wildfire Map

- Displays CWFIS reported wildfires and NASA FIRMS hotspot clusters.
- Uses different marker styles to distinguish data sources.
- Provides map tooltips and information about individual locations.
- Supports map layer controls and a legend.
- Uses marker sizing and styling to communicate hotspot cluster information.

### 5. Data Source Health and Refresh

- Displays the availability status of CWFIS and NASA FIRMS.
- Provides a dashboard control to refresh wildfire data.
- Uses caching to reduce unnecessary API requests.
- Refreshes cached dashboard data after a successful refresh request.

### 6. AI-Powered Wildfire Assistant

- Provides a conversational interface for wildfire-related questions.
- Uses a Google Agent Development Kit (ADK) agent through the frontend agent client.
- Supports questions about active fires, satellite observations, hotspot clusters, and wildfire analytics.

## Architecture

The application follows a simple frontend/backend architecture.

```
flowchart TD
    A["CWFIS Data Source"] --> C["FastAPI Backend"]
    B["NASA FIRMS Data Source"] --> C
    C --> D["Data Processing"]
    D --> E["Hotspot Clustering"]
    E --> F["REST API Endpoints"]
    F --> G["Streamlit Dashboard"]
    G --> H["Interactive Map"]
    G --> I["Analytics and Filters"]
    G --> J["Detailed Data Tables"]
    G --> K["AI Assistant"]
    K --> L["Google ADK Agent"]
```

### Technology Stack

| Component             | Technology            |
| --------------------- | --------------------- |
| Backend API           | Python, FastAPI       |
| Frontend              | Streamlit             |
| Data processing       | Pandas                |
| Hotspot clustering    | Scikit-learn (DBSCAN) |
| Geospatial processing | Shapely               |
| Interactive mapping   | Folium                |
| Data visualization    | Plotly                |
| AI assistant          | Google ADK            |
| HTTP communication    | Requests              |
| Testing               | Pytest                |
| Data sources          | CWFIS, NASA FIRMS     |

## Data Sources

### Canadian Wildland Fire Information System (CWFIS)

Provides reported wildfire information for Canada, including fire locations and available fire attributes.

### NASA Fire Information for Resource Management System (FIRMS)

Provides satellite-based fire observations.

The application currently uses the `VIIRS_NOAA21_NRT` dataset and retrieves recent observations for Canadian geographic coverage.

**Fire Radiative Power (FRP)** is used as a measure of the radiant energy released by a detected fire. It is not the same as the physical area of a wildfire or a direct measure of its overall danger.

## Project Structure

The main application files are organized into backend and frontend components.

```
wildfire-watch-canada/
│
├── backend/
│   └── wildfire_api/
│       ├── main.py
│       ├── services/
│       │   └── firms_service.py
│       └── ...
│
├── frontend/
│   └── streamlit_app/
│       ├── app.py
│       ├── agent_client.py
│       ├── styles.py
│       └── components/
│           ├── metric_card.py
│           └── wildfire_map.py
│
├── data/
│   └── boundaries/
│       └── canada_provinces_formatted.geojson
│
├── tests/
│
├── .env
├── .gitignore
├── requirements.txt
└── README.md
```

*Note: This is a high-level project structure. Additional service, configuration, model, and test files may exist in the repository.*

## Getting Started

### Prerequisites

- Python 3.10 or later
- Git
- NASA FIRMS API access credentials, if required by the configured data service
- A Google ADK agent configuration for the AI assistant

### 1. Clone the Repository

```
git clone <YOUR_GITHUB_REPOSITORY_URL>
cd wildfire-watch-canada
```

### 2. Create a Virtual Environment

Windows:

```
python -m venv .venv
.venv\Scripts\activate
```

macOS / Linux:

```
python3 -m venv .venv
source .venv/bin/activate
```

### 3. Install Dependencies

```
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### 4. Configure Environment Variables

Create a `.env` file in the project root.

Add the environment variables required by your backend data services and AI agent configuration.

The Streamlit frontend supports the following API URL setting:

```
WILDFIRE_API_URL=http://localhost:8000
```

The frontend defaults to `http://localhost:8000` when this variable is not set.

Do not commit API keys, credentials, or other secrets to GitHub.

### 5. Start the FastAPI Backend

Open a terminal from the project root:

```
python -m uvicorn backend.wildfire_api.main:app --reload --port 8000
```

The API should be available at:

```
http://localhost:8000
```

FastAPI interactive documentation:

```
http://localhost:8000/docs
```

### 6. Start the Streamlit Dashboard

Open another terminal from the project root, activate the virtual environment, and run:

```
python -m streamlit run frontend/streamlit_app/app.py
```

The dashboard will be available at:

```
http://localhost:8501
```

Keep the backend and frontend running in separate terminals.

## API Reference

The FastAPI backend exposes the following application endpoints.

| Method | Endpoint                     | Description                                        |
| ------ | ---------------------------- | -------------------------------------------------- |
| GET    | `/api/v1/fires/`             | Retrieve CWFIS active-fire records                 |
| GET    | `/api/v1/hotspots/`          | Retrieve NASA FIRMS satellite observations         |
| GET    | `/api/v1/hotspots/clusters/` | Retrieve aggregated hotspot clusters               |
| GET    | `/api/v1/analytics/summary`  | Retrieve wildfire analytics and data-source status |
| POST   | `/api/v1/refresh/`           | Trigger wildfire data refresh                      |

You can explore the API interactively through FastAPI Swagger UI at `/docs`.

## Hotspot Clustering

NASA FIRMS provides individual satellite fire observations. Multiple observations can occur close to one another geographically.

To make these observations easier to explore, the application uses **DBSCAN (Density-Based Spatial Clustering of Applications with Noise)**.

The clustering workflow:

1. Retrieves satellite observations from NASA FIRMS.
2. Prepares geographic coordinates for processing.
3. Groups nearby observations using DBSCAN.
4. Aggregates observations into cluster summaries.
5. Calculates cluster statistics, including observation count and FRP.
6. Exposes the results through the FastAPI backend.

This provides a more manageable view of satellite observations than displaying every individual detection.

## Data Flow

```
flowchart TD
    A["External Data Sources"] --> B["Data Retrieval"]
    B --> C["Geographic Filtering"]
    C --> D["Data Cleaning and Validation"]
    D --> E["Hotspot Clustering"]
    E --> F["Analytics and Aggregation"]
    F --> G["FastAPI REST Endpoints"]
    G --> H["Streamlit Dashboard"]
    H --> I["Filters, KPIs, Charts and Map"]
```

## Caching and Data Refresh

The Streamlit frontend uses `st.cache_data` to cache API responses for 60 seconds.

This helps reduce repeated requests when users interact with the dashboard.

The refresh control:

1. Sends a POST request to `/api/v1/refresh/`.
2. Triggers the backend data refresh workflow.
3. Clears the relevant frontend API caches after a successful refresh.
4. Allows the dashboard to retrieve updated data.

## Automated Testing

The backend includes automated tests covering:

- Data caching
- NASA FIRMS hotspot aggregation
- API endpoint behavior
- Data refresh handling
- Error responses and failure scenarios

Run the test suite from the project root:

```
pytest -v
```

**Latest recorded test result:** 15 tests passed.

## Important Notes and Current Limitations

- CWFIS reported active fires and NASA FIRMS satellite observations are different datasets. Their records should not be interpreted as one-to-one matches.
- The date and minimum-cluster-size filters currently apply to NASA FIRMS hotspot clusters. CWFIS active-fire markers remain independent of these filters.
- NASA FIRMS observations are satellite detections and should not automatically be interpreted as independently confirmed wildfire incidents.
- FRP represents Fire Radiative Power, not wildfire area.
- Data availability depends on the external data providers and their update schedules.
- The AI assistant requires its associated ADK agent to be configured and accessible.
- Email subscriptions and automated notifications are planned enhancements and are not currently implemented.
- This project is intended for monitoring, learning, and data exploration. It is not an official emergency alerting or wildfire response system.

## Future Enhancements

Potential next steps include:

- Add an Angular frontend as an alternative to the Streamlit dashboard.
- Improve map filtering and geographic exploration.
- Add additional wildfire risk and environmental datasets.
- Expand automated tests for frontend and end-to-end workflows.
- Improve AI assistant responses with more structured wildfire context.
- Add deployment automation and cloud hosting.
- Add monitoring, logging, and performance measurements.
- Implement an email notification system for newly detected CWFIS and NASA FIRMS records.

### Planned Enhancement: Email Notification System

The proposed email notification feature will allow users to subscribe to wildfire data updates and receive email notifications when new records are detected.

**Proposed functionality:**

- Allow users to subscribe using their email address.
- Allow users to select their preferred data sources:
  - CWFIS reported wildfire records.
  - NASA FIRMS satellite observations.
  - Both data sources.
- Optionally support geographic preferences, such as provinces or regions.
- Automatically check external data sources on a scheduled basis.
- Detect newly available records by comparing incoming data with previously stored records.
- Send email notifications only for new, relevant records.
- Provide an unsubscribe mechanism and subscription preference management.

**Proposed architecture:**

```
flowchart TD
    A["Scheduled Data Checker"] --> B["CWFIS API"]
    A --> C["NASA FIRMS API"]
    B --> D["FastAPI Data Processing"]
    C --> D
    D --> E["New Record Detection"]
    E --> F["Deduplication"]
    F --> G["Subscription Database"]
    G --> H["Email Notification Service"]
    H --> I["Subscribed Users"]
```

**Proposed technical components:**

| Component               | Proposed Technology / Approach                            |
| ----------------------- | --------------------------------------------------------- |
| Subscription interface  | Streamlit                                                 |
| Subscription API        | FastAPI                                                   |
| Subscription storage    | Existing database or a dedicated database table           |
| Scheduled data checking | APScheduler for the initial implementation                |
| New-record detection    | Python data comparison service                            |
| Duplicate prevention    | Unique record identifiers and notification event tracking |
| Email delivery          | Resend, SendGrid, or Amazon SES                           |
| Cloud scheduling        | Google Cloud Scheduler                                    |
| Cloud execution         | Secured Cloud Run endpoint                                |

**Proposed database tables:**

| Table                        | Purpose                                                                                            |
| ---------------------------- | -------------------------------------------------------------------------------------------------- |
| `notification_subscriptions` | Stores email addresses, source preferences, geographic preferences, and subscription status.       |
| `notification_events`        | Records newly detected wildfire or satellite observation events and prevents duplicate processing. |
| `notification_deliveries`    | Tracks which notification events have been sent to individual subscribers.                         |

**Proposed notification workflow:**

1. A scheduled process periodically retrieves updated CWFIS and NASA FIRMS records.
2. The backend validates and processes incoming records.
3. Newly detected records are compared against previously stored records.
4. Duplicate records and previously processed notification events are excluded.
5. The system identifies subscribers whose source and geographic preferences match the new records.
6. The email notification service sends relevant notifications.
7. Delivery status is recorded for tracking and troubleshooting.

**Potential email content:**

- Data source (CWFIS or NASA FIRMS).
- Detection date and time.
- Geographic location and coordinates, where available.
- Available fire attributes or satellite observation details.
- Fire Radiative Power (FRP), where available.
- A link to view the relevant information in Wildfire Watch Canada.

**Suggested implementation phases:**

1. Build the subscription interface in Streamlit.
2. Add FastAPI endpoints to create, retrieve, and unsubscribe from subscriptions.
3. Store subscription preferences in the database.
4. Implement new-record detection and duplicate prevention.
5. Integrate an email provider and test email delivery.
6. Add scheduled data checking and automated notification processing.
7. Add geographic filtering, delivery history, retry handling, and cloud deployment.

The initial implementation should focus on email notifications for CWFIS and NASA FIRMS, with source preferences and duplicate prevention. SMS and mobile push notifications can be considered later.

*Note: NASA FIRMS satellite observations are detections, not necessarily independently confirmed wildfire incidents. Notification wording should distinguish newly detected satellite hotspots from reported wildfires.*

## Screenshots

To make the GitHub repository easier to understand, add screenshots of the actual running application.

Suggested folder:

```
docs/
└── img/
    ├── wildfire_watch_canada_1.png
    ├── wildfire_watch_canada_2.png
    ├── wildfire_watch_canada_3.png
    └── wildfire_watch_canada_4.png
```

Suggested screenshots:

1. **Dashboard overview** — title, KPI cards, and filters.
2. **Wildfire monitoring map** — CWFIS and NASA FIRMS map layers.
3. **Hotspot analytics** — daily trend and FRP information.
4. **AI assistant and data tables** — conversational interface and detailed records.

## License

No license has been specified yet. Add an appropriate license before allowing others to reuse or distribute the project.

---

**Wildfire Watch Canada**\
*Combining Canadian wildfire information and satellite observations to make wildfire data easier to explore.*

