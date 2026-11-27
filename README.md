# Wildfire Watch Canada 🇨🇦

**A Canadian wildfire monitoring and satellite hotspot intelligence platform powered by FastAPI, NASA FIRMS, CWFIS, and Python.**

Wildfire Watch Canada is a data-driven wildfire monitoring application designed to bring together reported active wildfire information and satellite-based fire hotspot observations across Canada.

The application retrieves wildfire data from government and satellite monitoring sources, processes geographic observations, identifies spatial clusters of potential fire activity, and presents the results through an interactive dashboard.

The project is designed with a modular backend architecture, keeping data retrieval, processing, API services, and frontend presentation separate. This allows the frontend to evolve independently and creates a foundation for future AI-powered wildfire intelligence capabilities.

![Metric](docs/img/wildfire_watch_canada_3.png)

![Map](docs/img/wildfire_watch_canada_4.png)


---

## Table of Contents

- [Project Overview](#project-overview)
- [Key Features](#key-features)
- [Technology Stack](#technology-stack)
- [System Architecture](#system-architecture)
- [Data Sources](#data-sources)
- [Data Processing Pipeline](#data-processing-pipeline)
- [Hotspot Clustering Methodology](#hotspot-clustering-methodology)
- [Backend API Reference](#backend-api-reference)
- [Dashboard Features](#dashboard-features)
- [Project Structure](#project-structure)
- [Getting Started](#getting-started)
- [Environment Configuration](#environment-configuration)
- [Running the Application](#running-the-application)
- [API Documentation](#api-documentation)
- [Automated Testing](#automated-testing)
- [Current Limitations](#current-limitations)
- [Future Enhancements](#future-enhancements)
- [Disclaimer](#disclaimer)

---

## Project Overview

Wildfire Watch Canada combines two complementary sources of wildfire information:

1. **Reported active wildfires:** Records from the Canadian Wildland Fire Information System (CWFIS).
2. **Satellite fire observations:** Thermal anomaly observations from NASA Fire Information for Resource Management System (FIRMS).

These sources provide different perspectives on wildfire activity.

CWFIS provides reported wildfire records, while NASA FIRMS provides satellite-detected hotspot observations that may indicate fire activity.

By combining these datasets, the application provides a consolidated view of reported wildfires and satellite observations across Canada.

### Project Objectives

- Retrieve wildfire information from multiple external data sources.
- Filter satellite observations geographically to Canada.
- Identify spatial concentrations of satellite hotspot observations.
- Aggregate observations into meaningful cluster summaries.
- Provide analytics and historical acquisition-date trends based on available observations.
- Expose processed information through RESTful APIs.
- Present wildfire information through an interactive dashboard.
- Establish a modular foundation for future AI-powered wildfire analysis.

---

## Key Features

### 1. Multi-source Wildfire Data Integration

- Retrieve active wildfire records from CWFIS.
- Retrieve satellite hotspot observations from NASA FIRMS.
- Process both datasets through independent backend services.

### 2. Geographic Filtering

- Use Canada's geographic boundary from GeoJSON.
- Apply geographic point-in-polygon filtering.
- Exclude satellite observations outside Canada's geographic boundary.

### 3. Satellite Hotspot Clustering

- Apply DBSCAN spatial clustering.
- Group observations by acquisition date.
- Calculate cluster centers and observation counts.
- Calculate maximum and average Fire Radiative Power (FRP).

### 4. Wildfire Analytics

- Active wildfire count.
- Total satellite hotspot observations.
- Total hotspot clusters.
- Largest hotspot cluster size.
- Highest observed FRP.
- Daily hotspot observation trends.

### 5. Backend Data Caching

- Shared in-memory dashboard snapshot.
- Five-minute cache time-to-live (TTL).
- Manual refresh endpoint.
- Thread-safe cache refresh within a backend process.

### 6. Interactive Dashboard

- Display reported wildfires and satellite hotspot clusters on maps.
- Filter hotspot clusters by acquisition date.
- Filter clusters by minimum observation count.
- View wildfire analytics and daily observation trends.
- View data source status and retrieval timestamps.
- Manually refresh backend data.

### 7. Automated Testing

- Dashboard cache tests.
- Hotspot cluster aggregation tests.
- API endpoint tests.
- Refresh endpoint error-handling tests.

---

## Technology Stack

| Category | Technology |
|---|---|
| Programming Language | Python |
| Backend Framework | FastAPI |
| API Server | Uvicorn |
| Frontend Framework | Streamlit |
| Data Validation | Pydantic |
| HTTP Requests | Requests |
| Geographic Processing | Shapely |
| Geographic Data | GeoJSON |
| Machine Learning / Clustering | Scikit-learn |
| Numerical Processing | NumPy |
| Data Visualization | Streamlit charts and maps |
| Testing | Pytest |
| API Testing | FastAPI TestClient / HTTPX |
| Satellite Data | NASA FIRMS |
| Canadian Wildfire Data | CWFIS |
| Version Control | Git / GitHub |

---

## System Architecture

The application follows a modular architecture that separates frontend presentation from backend data retrieval and processing.

### High-level Architecture

```text
                  External Data Sources
                 ┌──────────────────────┐
                 │                      │
                 │        CWFIS         │
                 │  Active Fire Records │
                 │                      │
                 └──────────┬───────────┘
                            │
                            ▼
                 ┌──────────────────────┐
                 │  Wildfire Service    │
                 └──────────┬───────────┘
                            │
                            │
                            ▼
┌──────────────────────┐  ┌────────────────────────┐
│                      │  │                        │
│      NASA FIRMS      │─▶│     FIRMS Service      │
│ Satellite Hotspots   │  │                        │
│                      │  └───────────┬────────────┘
└──────────────────────┘              │
                                      ▼
                            ┌──────────────────────┐
                            │ Geographic Filtering│
                            │    Canada Boundary  │
                            └──────────┬───────────┘
                                       │
                                       ▼
                            ┌──────────────────────┐
                            │  DBSCAN Clustering   │
                            │  Date-based Groups   │
                            └──────────┬───────────┘
                                       │
                                       ▼
                            ┌──────────────────────┐
                            │ Cluster Aggregation  │
                            └──────────┬───────────┘
                                       │
                                       ▼
                            ┌──────────────────────┐
                            │ Dashboard Data       │
                            │ Service / Cache      │
                            └──────────┬───────────┘
                                       │
                         ┌─────────────┴────────────┐
                         │                          │
                         ▼                          ▼
                ┌────────────────┐         ┌────────────────┐
                │ Analytics      │         │ FastAPI        │
                │ Service        │         │ REST Endpoints │
                └───────┬────────┘         └───────┬────────┘
                        │                          │
                        └────────────┬─────────────┘
                                     │
                                     ▼
                            ┌──────────────────────┐
                            │   Streamlit          │
                            │   Dashboard          │
                            └──────────────────────┘
```

### Architecture Design Principles

**Separation of concerns**

Data retrieval, geographic processing, clustering, analytics, API routing, and frontend presentation are implemented in separate modules.

**Frontend independence**

The backend exposes RESTful APIs, allowing alternative frontend technologies such as Angular to consume the same data services.

**Shared data snapshot**

The dashboard data service retrieves data from external sources and maintains a shared snapshot for backend endpoints.

**Extensibility**

The modular design provides a foundation for adding additional data sources, analytics services, persistent storage, and AI-powered capabilities.

---

## Data Sources

### 1. Canadian Wildland Fire Information System (CWFIS)

**Provider:** Natural Resources Canada

CWFIS provides information about reported active wildfires in Canada.

The application retrieves active fire information through the CWFIS geospatial web service.

- Service type: Web Feature Service (WFS)
- Data layer: `public:cwfif_national_activefires`
- Endpoint: `https://geoserver.cwfif.nrcan.gc.ca/geoserver/ows`

The retrieved records are processed into structured wildfire objects containing fields such as:

- Fire ID
- Fire name
- Latitude
- Longitude
- Province
- Status
- Burned area in hectares
- Data source

### 2. NASA Fire Information for Resource Management System (FIRMS)

**Provider:** NASA

NASA FIRMS provides satellite-based fire and thermal anomaly observations.

The application currently uses VIIRS observations from the NOAA-21 satellite.

- Satellite data source: `VIIRS_NOAA21_NRT`
- Retrieval format: CSV
- Retrieval period: Configurable day range
- Geographic extent: Canada bounding box

The application uses the NASA FIRMS area API:

```text
https://firms.modaps.eosdis.nasa.gov/usfs/api/area/csv/{MAP_KEY}/{SOURCE}/{BBOX}/{DAY_RANGE}
```

The following fields are used when available:

| Field | Description |
|---|---|
| latitude | Observation latitude |
| longitude | Observation longitude |
| acq_date | Acquisition date |
| acq_time | Acquisition time |
| satellite | Satellite identifier |
| instrument | Satellite instrument |
| confidence | Detection confidence |
| bright_ti4 | Brightness temperature |
| frp | Fire Radiative Power |
| daynight | Day/night observation indicator |

NASA FIRMS observations represent satellite-detected thermal anomalies. They should not automatically be interpreted as independently confirmed wildfires.

### 3. Canada Geographic Boundary

The application uses a GeoJSON country boundary dataset to identify observations located within Canada.

File location:

```text
data/boundaries/countries.geojson
```

The Canada feature is identified using:

```text
ISO3166-1-Alpha-3 = CAN
```

Shapely is used to perform geographic point-in-polygon checks.

---

## Data Processing Pipeline

The backend processes data through the following stages.

### Stage 1: Data Retrieval

The application retrieves:

- Active wildfire records from CWFIS.
- Satellite hotspot observations from NASA FIRMS.

Each source is handled through its own service module.

### Stage 2: Geographic Filtering

NASA FIRMS retrieval uses a broad geographic bounding box covering Canada:

```python
CANADA_BBOX = "-141,41,-52,84"
```

Because a bounding box also includes areas outside Canada's actual borders, a second filtering step uses the Canadian GeoJSON boundary.

Each observation is converted into a geographic point and checked against the Canada polygon.

### Stage 3: Date-based Hotspot Clustering

Satellite hotspot observations are grouped by acquisition date before clustering.

This avoids combining observations from different dates into the same spatial cluster.

### Stage 4: Cluster Aggregation

The clustering results are aggregated into summaries containing:

- Cluster ID
- Acquisition date
- Cluster center latitude and longitude
- Number of observations
- Maximum FRP
- Average FRP

### Stage 5: Analytics Generation

The analytics service calculates summary metrics and daily observation counts using the shared dashboard snapshot.

### Stage 6: API Exposure

FastAPI exposes wildfire records, hotspot observations, cluster summaries, analytics, and manual refresh functionality.

### Stage 7: Dashboard Visualization

The Streamlit application retrieves the backend API responses and displays the information through maps, metrics, charts, and filters.

---

## Hotspot Clustering Methodology

The application uses **DBSCAN (Density-Based Spatial Clustering of Applications with Noise)** to identify geographically concentrated satellite hotspot observations.

DBSCAN is useful for identifying spatial groups without requiring a predefined number of clusters.

### Configuration

| Parameter | Value |
|---|---|
| Algorithm | DBSCAN |
| Distance Metric | Haversine |
| Neighborhood Radius | 2 km |
| Minimum Samples | 2 |
| Grouping | Acquisition date |

### Distance Calculation

The Haversine metric calculates geographic distance using latitude and longitude coordinates expressed in radians.

The configured 2 km neighborhood radius is converted into angular distance using Earth's approximate radius:

```python
earth_radius_km = 6371.0

epsilon = radius_km / earth_radius_km
```

### Clustering Behavior

- Observations within the same acquisition date are clustered independently.
- Observations within the configured neighborhood can be grouped together.
- DBSCAN identifies density-connected groups.
- Isolated observations that do not belong to a multi-point cluster are retained as singleton clusters.

**Important:** The 2 km parameter represents the DBSCAN neighborhood radius, not the maximum diameter of a resulting cluster. Density-connected observations can form clusters larger than 2 km.

### Cluster Output

Each original hotspot observation retains its own record and receives additional metadata:

- `cluster_id`
- `cluster_size`
- `cluster_latitude`
- `cluster_longitude`

The aggregation service subsequently produces one summary record per cluster.

---

## Backend API Reference

The backend exposes the following endpoints under `/api/v1`.

| Method | Endpoint | Description |
|---|---|---|
| GET | `/health/` | Backend health check |
| GET | `/fires/` | Retrieve active wildfire records |
| GET | `/hotspots/` | Retrieve satellite hotspot observations |
| GET | `/hotspots/clusters/` | Retrieve aggregated hotspot clusters |
| GET | `/analytics/summary` | Retrieve wildfire analytics |
| POST | `/refresh/` | Force refresh of dashboard data |

### 1. Health Check

```http
GET /api/v1/health/
```

Checks whether the backend API is responding.

### 2. Active Wildfires

```http
GET /api/v1/fires/
```

Returns active wildfire records retrieved from CWFIS.

### 3. Satellite Hotspots

```http
GET /api/v1/hotspots/
```

Returns Canada-filtered NASA FIRMS hotspot observations, including cluster metadata.

### 4. Hotspot Clusters

```http
GET /api/v1/hotspots/clusters/
```

Returns aggregated hotspot cluster summaries.

Example response:

```json
[
  {
    "cluster_id": "2026-11-24-cluster-0",
    "acquisition_date": "2026-11-24",
    "latitude": 54.25,
    "longitude": -115.30,
    "hotspot_count": 8,
    "max_frp": 35.6,
    "avg_frp": 18.4,
    "source": "NASA FIRMS"
  }
]
```

*Example values are illustrative.*

### 5. Wildfire Analytics

```http
GET /api/v1/analytics/summary
```

Returns aggregated wildfire and hotspot metrics.

The response includes:

| Field | Description |
|---|---|
| generated_at | Analytics generation timestamp |
| active_fire_count | Number of active wildfire records |
| hotspot_observation_count | Number of satellite hotspot observations |
| hotspot_cluster_count | Number of aggregated clusters |
| largest_cluster_size | Largest number of observations in one cluster |
| highest_frp | Highest available FRP value |
| observations_by_date | Daily hotspot observation counts |
| cwfis_status | CWFIS retrieval status |
| firms_status | NASA FIRMS retrieval status |
| cwfis_fetched_at | CWFIS retrieval timestamp |
| firms_fetched_at | NASA FIRMS retrieval timestamp |

### 6. Manual Data Refresh

```http
POST /api/v1/refresh/
```

Forces the backend to retrieve a new data snapshot rather than using the existing cache.

Example successful response:

```json
{
  "message": "Dashboard data refreshed successfully",
  "fetched_at": "2026-11-26T12:00:00Z",
  "active_fire_count": 100,
  "hotspot_observation_count": 584,
  "hotspot_cluster_count": 220,
  "cwfis_status": "success",
  "firms_status": "success"
}
```

*Example values are illustrative.*

---

## Dashboard Features

The Streamlit dashboard provides a visual interface for exploring wildfire information.

### Main Dashboard Components

**Wildfire Map**

Displays reported active wildfire locations retrieved from CWFIS.

**Satellite Hotspot Cluster Map**

Displays aggregated NASA FIRMS hotspot clusters using their calculated geographic centers.

**Analytics Summary**

Displays key metrics:

- Active wildfire count
- Satellite hotspot observation count
- Hotspot cluster count
- Largest cluster size
- Highest FRP

**Daily Observation Trend**

Visualizes the number of satellite hotspot observations by acquisition date.

**Filters**

Allows users to filter cluster map results based on:

- Acquisition date
- Minimum cluster size

**Data Source Status**

Displays retrieval status and timestamps for CWFIS and NASA FIRMS.

**Manual Refresh**

Allows users to trigger a backend refresh and retrieve updated data.

---

## Project Structure

```text
wildfire-watch-canada/
│
├── frontend/
│   └── streamlit_app/
│       ├── app.py
│       ├── pages/
│       └── components/
│
├── backend/
│   └── wildfire_api/
│       ├── main.py
│       │
│       ├── api/
│       │   └── routes/
│       │       ├── health.py
│       │       ├── fires.py
│       │       ├── hotspots.py
│       │       ├── hotspot_clusters.py
│       │       ├── analytics.py
│       │       └── refresh.py
│       │
│       ├── services/
│       │   ├── wildfire_service.py
│       │   ├── firms_service.py
│       │   ├── hotspot_cluster_service.py
│       │   ├── analytics_service.py
│       │   └── dashboard_data_service.py
│       │
│       ├── models/
│       │   ├── fire.py
│       │   ├── hotspot.py
│       │   ├── hotspot_cluster.py
│       │   └── analytics.py
│       │
│       └── core/
│           └── config.py
│
├── tests/
│   ├── test_dashboard_cache.py
│   ├── test_hotspot_cluster_service.py
│   └── test_api_endpoints.py
│
├── data/
│   └── boundaries/
│       └── countries.geojson
│
├── docs/
│
├── .env
├── .env.example
├── .gitignore
├── requirements.txt
└── README.md
```

---

## Getting Started

### Prerequisites

- Python 3.11 or later
- Git
- NASA FIRMS API map key
- Internet connectivity to access CWFIS and NASA FIRMS

### 1. Clone the Repository

```bash
git clone <YOUR_GITHUB_REPOSITORY_URL>
cd wildfire-watch-canada
```

Replace the placeholder with your actual GitHub repository URL.

### 2. Create a Virtual Environment

Windows PowerShell:

```powershell
python -m venv .venv
```

Activate it:

```powershell
.\.venv\Scripts\Activate.ps1
```

If your environment is already activated, you can continue without repeating these commands.

### 3. Install Dependencies

```powershell
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### 4. Configure Environment Variables

Create a `.env` file in the project root.

You can use `.env.example` as a starting point.

Example:

```env
# CWFIS configuration
CWFIS_WFS_URL=https://geoserver.cwfif.nrcan.gc.ca/geoserver/ows
CWFIS_LAYER=public:cwfif_national_activefires

# NASA FIRMS configuration
NASA_FIRMS_MAP_KEY=YOUR_NASA_FIRMS_MAP_KEY
NASA_FIRMS_SOURCE=VIIRS_NOAA21_NRT
NASA_FIRMS_DAY_RANGE=5
```

Replace `YOUR_NASA_FIRMS_MAP_KEY` with your own NASA FIRMS map key.

Do not commit your actual `.env` file or API key to GitHub.

### 5. Geographic Boundary Dataset

Ensure the Canada boundary GeoJSON file exists at:

```text
data/boundaries/countries.geojson
```

The application uses this file to filter satellite observations to Canada's geographic boundary.

---

## Environment Configuration

| Variable | Description | Example |
|---|---|---|
| `CWFIS_WFS_URL` | CWFIS WFS endpoint | `https://geoserver.cwfif.nrcan.gc.ca/geoserver/ows` |
| `CWFIS_LAYER` | CWFIS active fire layer | `public:cwfif_national_activefires` |
| `NASA_FIRMS_MAP_KEY` | NASA FIRMS API map key | Secret value |
| `NASA_FIRMS_SOURCE` | Satellite data source | `VIIRS_NOAA21_NRT` |
| `NASA_FIRMS_DAY_RANGE` | Number of days to retrieve | `5` |

The application loads configuration from the root `.env` file through its backend configuration module.

---

## Running the Application

The backend and frontend run as separate processes.

### 1. Start FastAPI Backend

From the project root:

```powershell
python -m uvicorn backend.wildfire_api.main:app --reload --port 8000
```

The backend will be available at:

```text
http://localhost:8000
```

FastAPI interactive documentation:

```text
http://localhost:8000/docs
```

Alternative API documentation:

```text
http://localhost:8000/redoc
```

### 2. Start Streamlit Dashboard

Open another terminal, activate the same virtual environment, and run:

```powershell
python -m streamlit run frontend/streamlit_app/app.py
```

The dashboard will normally be available at:

```text
http://localhost:8501
```

### 3. Verify the Backend

Open:

```text
http://localhost:8000/api/v1/health/
```

You can also test the API endpoints through FastAPI Swagger UI.

---

## Automated Testing

The project uses `pytest` to validate backend functionality.

The test suite includes unit tests for cache behavior and hotspot aggregation, as well as API tests using FastAPI's `TestClient`.

### Test Coverage

| Test Module | Coverage |
|---|---|
| `test_dashboard_cache.py` | Cache reuse, TTL expiration, forced refresh, failed refresh behavior |
| `test_hotspot_cluster_service.py` | Cluster aggregation, empty input, missing FRP values |
| `test_api_endpoints.py` | Health, fires, hotspots, clusters, analytics, refresh, and error handling |

### Run All Tests

```powershell
python -m pytest -v
```

### Run Individual Test Modules

```powershell
python -m pytest tests/test_dashboard_cache.py -v

python -m pytest tests/test_hotspot_cluster_service.py -v

python -m pytest tests/test_api_endpoints.py -v
```

### Current Test Results

**15 automated tests passing.**

The tests validate:

- Dashboard snapshot caching.
- Cache expiration and forced refresh.
- Previous snapshot preservation when refresh fails.
- Hotspot cluster aggregation.
- Handling empty hotspot collections.
- Handling missing FRP values.
- API endpoint response behavior.
- Refresh endpoint error handling.
- HTTP 502 responses for external service failures.
- HTTP 500 responses for unexpected application errors.

---

## Current Limitations

The application is an evolving prototype and has several limitations.

### 1. Satellite Observations Are Not Confirmed Wildfires

NASA FIRMS observations represent satellite-detected thermal anomalies. Not every observation necessarily represents an active wildfire.

Additional validation and correlation with authoritative wildfire records would be required for stronger incident identification.

### 2. DBSCAN Cluster Interpretation

DBSCAN identifies spatially connected groups of observations. A cluster does not necessarily correspond to one independently confirmed wildfire incident.

The configured 2 km neighborhood radius does not impose a maximum cluster diameter.

### 3. In-memory Cache

The current cache is maintained in memory within the backend process.

- Data is lost when the backend process restarts.
- Different backend instances maintain independent caches.
- Persistent caching is not yet implemented.

### 4. Historical Data Storage

The current implementation processes data retrieved from the configured external data sources. A persistent historical database and long-term trend analysis are future enhancements.

### 5. Data Source Availability

The dashboard depends on external CWFIS and NASA FIRMS services. Data retrieval can be affected by external service availability, API limitations, and network connectivity.

### 6. Prototype Status

This project is intended for learning, experimentation, and portfolio demonstration. It is not an official wildfire alerting or emergency response system.

---

## Future Enhancements

The project is designed to evolve into a more comprehensive wildfire intelligence platform.

### Backend and Data Engineering

- Introduce persistent storage using PostgreSQL and PostGIS.
- Store historical satellite hotspot observations.
- Implement scheduled data ingestion.
- Improve data source health monitoring.
- Add retry mechanisms and more detailed error reporting.
- Introduce configurable clustering parameters.
- Improve geographic and temporal analytics.

### Frontend

- Develop an Angular frontend using the existing FastAPI backend.
- Add more advanced map visualization.
- Provide historical wildfire activity exploration.
- Introduce additional filtering and search capabilities.

### AI-powered Wildfire Intelligence

Explore integration with Google Agent Development Kit (ADK) and Gemini models.

Potential capabilities include:

- Natural-language wildfire activity queries.
- Summarization of regional hotspot activity.
- Comparison of satellite observations across dates.
- Identification of unusually concentrated hotspot activity for further review.
- Retrieval-augmented access to wildfire-related reports and public information.
- AI-generated regional situation summaries with source references.

### Cloud Deployment

Potential Google Cloud architecture:

- Cloud Run for backend API deployment.
- Cloud Run or another hosting option for the frontend.
- Cloud Storage for historical data and geographic datasets.
- Cloud SQL for PostgreSQL/PostGIS.
- Cloud Scheduler for periodic ingestion.
- Google ADK for agent orchestration.
- Cloud Logging and Cloud Monitoring for observability.

These are planned enhancements, not currently implemented features.

---

## Disclaimer

Wildfire Watch Canada is an independent software development project for educational, research, and portfolio purposes.

The application aggregates information from external data sources and does not replace official wildfire monitoring, emergency services, or government advisories.

Satellite hotspot observations should not be treated as confirmed wildfire incidents without further verification.

For authoritative wildfire information and emergency guidance, consult the relevant provincial and territorial authorities and official Canadian government resources.

---

## Acknowledgements

- [Canadian Wildland Fire Information System (CWFIS)](https://cwfis.cfs.nrcan.gc.ca/)
- [NASA Fire Information for Resource Management System (FIRMS)](https://firms.modaps.eosdis.nasa.gov/)
- [Natural Earth](https://www.naturalearthdata.com/) for geographic boundary data
- [FastAPI](https://fastapi.tiangolo.com/)
- [Streamlit](https://streamlit.io/)
- [Scikit-learn](https://scikit-learn.org/)

---

**Project:** Wildfire Watch Canada  
**Status:** Active Development  
**Backend:** FastAPI  
**Frontend:** Streamlit  
**Automated Tests:** 15 Passing