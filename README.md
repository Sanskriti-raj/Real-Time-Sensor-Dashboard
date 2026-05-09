# IoT Edge Pipeline

> A Dockerised Python Flask application that simulates ESP32 sensor data, stores it in SQLite, and serves a live-updating Chart.js dashboard — with a GitHub Actions CI pipeline for automated validation.

![CI Status](https://github.com/YOUR_USERNAME/iot-edge-pipeline/actions/workflows/ci.yml/badge.svg)
![Python](https://img.shields.io/badge/python-3.12-blue)
![Docker](https://img.shields.io/badge/docker-compose-2496ED?logo=docker&logoColor=white)
![License](https://img.shields.io/badge/license-MIT-green)

---

## Table of Contents

- [Overview](#overview)
- [Architecture](#architecture)
- [Tech Stack](#tech-stack)
- [Project Structure](#project-structure)
- [Quick Start](#quick-start)
- [API Reference](#api-reference)
- [CI/CD Pipeline](#cicd-pipeline)
- [Configuration](#configuration)
- [Why This Project?](#why-this-project)

---

## Overview

`iot-edge-pipeline` demonstrates a complete **Edge → Ingest → Store → Visualise** loop:

1. A **Python simulator** mimics a real ESP32 microcontroller by generating realistic randomised readings for temperature, humidity, and soil moisture using a random-walk algorithm.
2. It POSTs readings every 3 seconds to a **Flask REST API** running inside Docker.
3. The API validates the payload and writes it to a **SQLite database** (persisted as a Docker volume).
4. A single-page **Chart.js dashboard** polls the API every 4 seconds and renders a live-updating multi-line chart alongside KPI cards for the latest readings.

---

## Architecture

```
┌──────────────────────────────────────────────────────────────────┐
│                        Docker Compose Network                    │
│                                                                  │
│  ┌─────────────────────┐   POST /ingest   ┌──────────────────┐  │
│  │   simulator service │ ───────────────► │   api service    │  │
│  │   (simulator.py)    │   every 3 s      │   (Flask/Gunicorn)│  │
│  └─────────────────────┘                  │                  │  │
│                                           │  ┌────────────┐  │  │
│                                           │  │  SQLite DB │  │  │
│  Host browser                             │  │  (volume)  │  │  │
│  ┌──────────┐   GET /api/data every 4s    │  └────────────┘  │  │
│  │ Chart.js │ ◄──────────────────────────  │                  │  │
│  │dashboard │   GET /                      │  GET /           │  │
│  └──────────┘ ◄──────────────────────────  └──────────────────┘  │
│                                                                  │
└──────────────────────────────────────────────────────────────────┘
```

---

## Tech Stack

| Layer | Technology | Role |
|---|---|---|
| Sensor simulation | Python 3.12 | Random-walk ESP32 data generator |
| Web framework | Flask 3 + Gunicorn | REST API & template rendering |
| Database | SQLite 3 | Lightweight persistent time-series store |
| Containerisation | Docker + Docker Compose | Isolated, reproducible multi-service runtime |
| Frontend | HTML5 + Chart.js 4 | Live dashboard with auto-polling |
| CI/CD | GitHub Actions | Lint + Docker build validation on every push |

---

## Project Structure

```
iot-edge-pipeline/
├── .github/
│   └── workflows/
│       └── ci.yml          # GitHub Actions CI pipeline
├── templates/
│   └── index.html          # Chart.js live dashboard
├── app.py                  # Flask application (API + dashboard route)
├── init_db.py              # SQLite schema initialisation
├── simulator.py            # ESP32 sensor data simulator
├── requirements.txt        # Python dependencies
├── Dockerfile              # Container image definition
├── docker-compose.yml      # Multi-service orchestration
└── README.md
```

---

## Quick Start

### Prerequisites

- [Docker](https://docs.docker.com/get-docker/) ≥ 24
- [Docker Compose](https://docs.docker.com/compose/install/) ≥ 2.20 (bundled with Docker Desktop)

### 1. Clone the repository

```bash
git clone https://github.com/YOUR_USERNAME/iot-edge-pipeline.git
cd iot-edge-pipeline
```

### 2. Build and start all services

```bash
docker-compose up --build
```

Docker Compose will:
- Build the shared image from the `Dockerfile`
- Start the `api` container (Flask/Gunicorn on port 5000)
- Wait for the API health-check to pass
- Start the `simulator` container (posts a reading every 3 seconds)

### 3. Open the dashboard

Navigate to **[http://localhost:5000](http://localhost:5000)** in your browser.

The live chart will start populating within a few seconds as the simulator sends its first readings.

### 4. Stop all services

```bash
docker-compose down          # keep the SQLite volume
docker-compose down -v       # also delete the database
```

### Run locally without Docker (development)

```bash
python -m venv .venv
source .venv/bin/activate    # Windows: .venv\Scripts\activate
pip install -r requirements.txt

python init_db.py            # initialise the database
python app.py &              # start Flask on :5000
python simulator.py          # start the simulator
```

---

## API Reference

### `GET /`
Returns the HTML dashboard.

### `POST /ingest`
Stores a new sensor reading.

**Request body:**
```json
{
  "temperature":   24.73,
  "humidity":      58.12,
  "soil_moisture": 42.05
}
```

**Responses:**

| Code | Body |
|---|---|
| `201 Created` | `{"status": "ok", "message": "Reading stored."}` |
| `400 Bad Request` | `{"description": "<reason>"}` |

### `GET /api/data`
Returns the latest 50 readings (configurable via `MAX_RECORDS`) as a JSON array, oldest-first.

```json
[
  {
    "id": 1,
    "temperature": 24.73,
    "humidity": 58.12,
    "soil_moisture": 42.05,
    "timestamp": "2024-07-15 10:23:44"
  }
]
```

### `GET /health`
Returns `200 OK` with `{"status": "healthy"}`. Used by Docker health-checks.

---

## CI/CD Pipeline

The GitHub Actions workflow at `.github/workflows/ci.yml` runs on every push and pull request to `main`.

```
push to main
    │
    ├── lint job
    │     ├── Checkout code
    │     ├── Set up Python 3.12
    │     ├── Cache pip packages
    │     └── Run flake8 (PEP-8 validation)
    │
    └── docker-build job  (runs only after lint passes)
          ├── Checkout code
          ├── Set up Docker Buildx
          └── Build Docker image (with layer caching via GitHub Cache)
```

This validates that:
- The code is PEP-8 compliant before any merge
- The Docker image builds cleanly from scratch in a pristine CI environment

---

## Configuration

All runtime parameters are set via environment variables (12-factor app style).

| Variable | Default | Service | Description |
|---|---|---|---|
| `DB_PATH` | `data/sensor_data.db` | api | Path to SQLite database file |
| `MAX_RECORDS` | `50` | api | Number of records returned by `/api/data` |
| `API_URL` | `http://localhost:5000/ingest` | simulator | Full URL of the ingest endpoint |
| `INTERVAL` | `3` | simulator | Seconds between simulated readings |

Override any variable in `docker-compose.yml` under the `environment:` key.

---

## Why This Project?

This project validates skills across the full **Edge IoT → DevOps** stack:

| Skill | Demonstrated by |
|---|---|
| **Backend API design** | RESTful Flask endpoints with proper validation and HTTP status codes |
| **Database engineering** | SQLite schema design, parameterised queries, connection management |
| **IoT data simulation** | Realistic random-walk algorithm; configurable via env vars |
| **Containerisation** | Multi-stage-aware Dockerfile, health-checks, named volumes |
| **Service orchestration** | Docker Compose with dependency ordering and health-check conditions |
| **CI/CD automation** | GitHub Actions pipeline with layer caching, lint gate before build |
| **Frontend engineering** | Vanilla JS polling loop, Chart.js integration, responsive CSS grid |

---

## License

MIT © 2024 YOUR_NAME
