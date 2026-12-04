# 🔥 Wildfire Watch Canada

**Canadian Wildfire Intelligence & Satellite Monitoring Platform**

Wildfire Watch Canada is a wildfire monitoring and data exploration application that combines reported wildfire information with satellite-based fire observations across Canada.

The application uses **FastAPI** to provide wildfire data and analytics through REST APIs and **Streamlit** to present an interactive dashboard with maps, hotspot filters, analytics, and an AI-powered assistant.

## Dashboard Preview

![Metric](docs/img/wildfire_watch_canada_10.png)

![Map](docs/img/wildfire_watch_canada_9.png)

![AI assistant](docs/img/wildfire_watch_canada_8.png)

## Key Features

### 1. Wildfire Monitoring

- Retrieves currently active Canadian wildfires from the Canadian Wildland Fire Information System (CWFIS) using the Web Feature Service (WFS).
- Applies server-side temporal and fire-status filtering to exclude historical and inactive fire records.
- Supports WFS pagination to retrieve matching records beyond the default request limit.
- Uses national fire identifiers to prevent duplicate wildfire records.
- Retrieves recent satellite-based fire observations from NASA FIRMS.
- Applies geographic filtering to restrict satellite observations to Canadian boundaries.
- Displays active wildfires and current-day satellite hotspot clusters on an interactive map.

### 2. Satellite Hotspot Clustering

- Aggregates nearby NASA FIRMS observations using DBSCAN clustering.
- Summarizes hotspot clusters by location and acquisition date.
- Displays the number of observations within each cluster.
- Provides maximum and average Fire Radiative Power (FRP) statistics.

### 3. Interactive Dashboard

- Displays three key monitoring metrics:
  - Satellite observations
  - Hotspot clusters
  - Largest hotspot cluster
- Supports filtering overview statistics by acquisition date within the available five-day observation window.
- Supports filtering by minimum observations per cluster.
- Displays the highest Fire Radiative Power (FRP) among the filtered clusters.
- Provides daily satellite hotspot trends.
- Includes expandable tables for detailed wildfire records, satellite observations, and hotspot cluster summaries.
- Uses independent Streamlit fragments to update filtered statistics without rerendering the wildfire map or AI assistant.

### 4. Interactive Wildfire Map

- Displays currently active CWFIS reported wildfires.
- Displays NASA FIRMS hotspot clusters acquired on the current UTC date.
- Keeps map visualization independent of the historical overview filters.
- Uses different marker styles to distinguish data sources.
- Provides map tooltips and information about individual locations.
- Supports map layer controls and a legend.
- Uses marker sizing and styling to communicate hotspot cluster information.
- Uses fragment-based rendering to reduce unnecessary map reloads and improve dashboard responsiveness.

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

The application follows a modular architecture that separates external data ingestion, geospatial processing, REST APIs, dashboard visualization, and agentic AI.

```mermaid
flowchart TD
    A["CWFIS WFS / GeoJSON"] --> C["Active Fire Filtering"]
    B["NASA FIRMS / CSV"] --> D["Geographic Filtering"]
    D --> E["DBSCAN Clustering"]
    C --> F["Dashboard Snapshot Cache"]
    E --> F
    F --> G["Analytics and Aggregation"]
    F --> H["FastAPI REST API"]
    G --> H
    H --> I["Streamlit Dashboard"]
    I --> J["Metrics Fragment"]
    I --> K["Map Fragment"]
    I --> L["Charts and Data Tables"]
    I --> M["AI Assistant Fragment"]
    M --> N["Google ADK Agent"]
    N --> O["Gemini Model"]
    N --> H
```

Both the Streamlit frontend and the Google ADK agent consume the centralized FastAPI REST API, ensuring consistent data retrieval, processing, and caching.

The application is containerized using Docker and deployed to Google Cloud Run.

### Technology Stack

| Component | Technology |
|---|---|
| Programming language | Python |
| Backend API | FastAPI, Uvicorn |
| Data validation | Pydantic |
| Frontend | Streamlit |
| Data processing | Pandas, NumPy |
| Machine learning | Scikit-learn (DBSCAN) |
| Geospatial processing | Shapely |
| Interactive mapping | Folium |
| Data visualization | Plotly |
| Agentic AI | Google ADK |
| Large language model | Google Gemini |
| HTTP communication | Requests |
| Caching | Backend in-memory cache, Streamlit cache |
| Performance optimization | Streamlit fragments |
| Testing | Pytest |
| Containerization | Docker |
| Cloud deployment | Google Cloud Run |
| Data sources | CWFIS, NASA FIRMS |
| Data formats | GeoJSON, CSV, JSON |
| Version control | Git, GitHub |

## Data Sources

### Canadian Wildland Fire Information System (CWFIS)

CWFIS provides reported Canadian wildfire information,
including fire locations, reporting agencies, fire sizes,
and stages of control.

- Interface: Web Feature Service (WFS 2.0.0)
- Data format: GeoJSON
- Geometry type: Point
- Coordinate reference system: CRS:84
- Coordinate order: Longitude, latitude
- Layer: public:cwfif_national_activefires

The source layer contains both current and historical
wildfire records.

To retrieve currently active wildfires, the application
applies server-side filtering based on:

- Record start timestamp
- Record end timestamp
- Stage of control status

The supported active-fire status codes are:

| Code | Description |
|---|---|
| OC | Out of Control |
| BH | Being Held |
| UC | Under Control |

WFS pagination and national fire identifiers are used
to retrieve matching records and prevent duplicate
wildfire entries.

### NASA Fire Information for Resource Management System (FIRMS)

NASA FIRMS provides satellite-based thermal anomaly and active-fire observations.

- Interface: NASA FIRMS Area API
- Data format: CSV
- Satellite product: VIIRS_NOAA21_NRT
- Nominal spatial resolution: 375 meters
- Default observation window: Five days

Available observation attributes include:

- Latitude and longitude
- Acquisition date and time
- Satellite and instrument
- Detection confidence
- Brightness temperature
- Fire Radiative Power (FRP)
- Daytime or nighttime observation

The application initially retrieves observations within a Canadian bounding box and then applies polygon-based geographic filtering using Shapely.

The dashboard map displays observations acquired on the current UTC date, while the overview statistics and historical trend chart use the available five-day dataset.

Satellite observations are not necessarily independently confirmed wildfire incidents.

FRP measures radiant energy release and should not be interpreted as wildfire area or overall wildfire danger.

## Project Structure

```text
wildfire-watch-canada/
│
├── backend/
│   ├── wildfire_api/
│   │   ├── main.py
│   │   ├── models/
│   │   │   └── fire.py
│   │   └── services/
│   │       ├── wildfire_service.py
│   │       ├── firms_service.py
│   │       ├── hotspot_cluster_service.py
│   │       ├── dashboard_data_service.py
│   │       └── analytics_service.py
│   │
│   └── wildfire_agent/
│       ├── __init__.py
│       └── agent.py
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
│
├── docs/
│   └── img/
│
├── tests/
├── .gitignore
├── .dockerignore
├── Dockerfile
├── start.sh
├── requirements.txt
└── README.md
```

This is a high-level representation of the main application components. Additional configuration, routing, model, and test files may exist.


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

```env
# CWFIS configuration
CWFIS_WFS_URL=https://geoserver.cwfif.nrcan.gc.ca/geoserver/ows
CWFIS_LAYER=public:cwfif_national_activefires

# NASA FIRMS configuration
NASA_FIRMS_MAP_KEY=your_map_key
NASA_FIRMS_SOURCE=VIIRS_NOAA21_NRT
NASA_FIRMS_DAY_RANGE=5

# Backend API
WILDFIRE_API_URL=http://localhost:8000
```

Configure Google Cloud authentication and the environment
variables required by the Google ADK agent.

Do not commit API keys, credentials, or `.env` files
containing secrets to GitHub.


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

### 7. Start the Google ADK Agent

Open a third terminal, activate the virtual environment, and navigate to the backend directory.

```bash
cd backend
adk web --host 127.0.0.1 --port 8001
```

The ADK development interface is available at:

```text
http://localhost:8001
```

The Streamlit AI assistant communicates with the ADK agent through its HTTP API.

Keep the FastAPI backend, Streamlit frontend, and ADK agent running during local development.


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

NASA FIRMS provides individual satellite-based thermal anomaly observations. Multiple observations can occur close to one another geographically.

The application uses DBSCAN (Density-Based Spatial Clustering of Applications with Noise) to aggregate nearby satellite observations.

### Clustering Configuration

| Parameter | Value |
|---|---|
| Algorithm | DBSCAN |
| Distance metric | Haversine |
| Neighborhood radius | 2 km |
| Minimum samples | 2 |
| Earth radius | 6,371 km |
| Temporal grouping | Acquisition date |
| Coordinate representation | Radians |

### Clustering Workflow

1. Retrieve satellite observations from NASA FIRMS.
2. Validate observation attributes and coordinates.
3. Apply Canadian geographic boundary filtering.
4. Group observations by acquisition date.
5. Convert latitude and longitude into radians.
6. Apply DBSCAN using Haversine distance.
7. Preserve isolated observations as individual clusters.
8. Calculate cluster centroids and observation counts.
9. Calculate maximum and average FRP.
10. Expose cluster summaries through FastAPI.

Clustering is performed independently for each acquisition date to avoid merging observations from different days.

DBSCAN is an unsupervised machine learning algorithm. It is used for spatial aggregation rather than wildfire
occurrence prediction.

A hotspot cluster does not necessarily represent a single confirmed wildfire incident.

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

The application implements two levels of caching.

### Backend Caching

- Uses an in-memory dashboard snapshot.
- Default cache lifetime: 300 seconds.
- Reuses processed wildfire records, satellite observations, and hotspot clusters across API requests.
- Uses thread synchronization to reduce duplicate concurrent data retrieval and processing.

### Frontend Caching

- Uses Streamlit st.cache_data.
- Cache lifetime: 60 seconds.
- Reduces repeated HTTP requests to the backend.

### Manual Data Refresh

1. Sends a POST request to /api/v1/refresh/.
2. Triggers the backend data refresh workflow.
3. Updates the backend dashboard snapshot.
4. Clears the relevant frontend API caches.
5. Allows subsequent requests to retrieve updated data.

## Performance Optimization

The application uses Streamlit fragments to isolate interactive dashboard components.

### Independent Rendering Components

| Fragment | Responsibility |
|---|---|
| render_metrics_fragment() | Date filters, minimum cluster size, KPI cards, and FRP |
| render_map_fragment() | Interactive Folium wildfire map |
| render_floating_ai_assistant() | AI assistant and conversation management |

Changing a satellite observation filter reruns only the metrics fragment instead of the entire Streamlit application.

This approach:

- Reduces unnecessary map rendering.
- Prevents map blinking during metric filter interactions.
- Reduces unnecessary backend API requests.
- Avoids rerendering unrelated dashboard components.
- Improves dashboard responsiveness.

Map rendering execution time is recorded through application logging.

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

## Cloud Deployment

Wildfire Watch Canada is containerized using Docker and deployed to Google Cloud Run.

The current deployment runs three application components
within a single container:

| Component | Port | Accessibility |
|---|---|---|
| Streamlit | Cloud Run PORT | External |
| FastAPI | 8000 | Internal |
| Google ADK | 8001 | Internal |

The container startup script initializes the FastAPI backend and Google ADK agent before launching Streamlit.

Only the Streamlit application is exposed through the Cloud Run service endpoint.

### Deployment Architecture

```mermaid
flowchart TD
    A["User Browser"] --> B["Cloud Run Service"]
    subgraph Container["Docker Container"]
        B --> C["Streamlit Dashboard"]
        C --> D["FastAPI :8000"]
        C --> E["Google ADK :8001"]
        E --> D
    end
    D --> F["CWFIS"]
    D --> G["NASA FIRMS"]
    E --> H["Gemini"]
```

The single-container deployment simplifies infrastructure management for the initial implementation.

Future production-oriented improvements may include:

- Independent backend and agent services.
- Centralized distributed caching.
- Secret Manager integration.
- Automated CI/CD pipelines.
- Independent service scaling.
- Cloud Monitoring and alerting.


## Important Notes and Current Limitations

- CWFIS reported wildfires and NASA FIRMS satellite observations are different datasets and should not be interpreted as one-to-one matches.
- CWFIS records are filtered to retrieve currently valid records with active stages of control.
- The map displays satellite hotspot clusters acquired on the current UTC date.
- The date and minimum cluster size filters apply only to overview statistics.
- Historical charts and detailed records remain independent of the overview filters.
- NASA FIRMS observations are not necessarily independently confirmed wildfire incidents.
- FRP represents Fire Radiative Power, not wildfire area.
- DBSCAN clusters represent spatial groupings of observations, not confirmed wildfire boundaries.
- The current satellite dataset uses one satellite product.
- Data availability depends on external providers and their update schedules.
- Backend caching is local to each application instance.
- The AI assistant requires a configured and accessible Google ADK agent.
- Predictive wildfire risk modeling has not yet been implemented.
- Email subscriptions and automated notifications are planned enhancements.
- This project is intended for monitoring, research, learning, and data exploration. It is not an official emergency alerting or wildfire response system.

## Future Enhancements

- Develop an experimental machine learning-based wildfire occurrence forecasting module.
- Integrate historical wildfire and satellite datasets.
- Integrate historical weather and environmental data.
- Explore forest age, vegetation type, soil moisture, and other environmental features.
- Benchmark supervised machine learning models.
- Evaluate model performance, calibration, and generalization across geographical regions.
- Integrate explainable AI for model interpretation.
- Explore Vertex AI for model training, evaluation, deployment, and monitoring.
- Implement email subscriptions and notifications.
- Support additional NASA FIRMS satellite products.
- Expand automated tests and end-to-end testing.
- Improve CI/CD and cloud deployment automation.
- Introduce distributed caching and persistent storage.
- Expand application monitoring and observability.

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

