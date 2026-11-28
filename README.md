# Aviation Hub Weather Data Pipeline (Bronze → Silver → Gold)

An end-to-end data engineering and analytics pipeline that ingests hourly weather data for major Indian aviation hubs (`DEL`, `BOM`, `BLR`, `MAA`) from the Open-Meteo API, runs automated data quality and quarantine checks, and models the output into a Star Schema in DuckDB.

## Architecture

- **Bronze (Raw Ingestion — `ingest.py`):** Fetches hourly weather metrics (`temperature_2m`, `precipitation`, `wind_speed_10m`) with UTC ingestion timestamps, storing raw JSON snapshots and a flattened CSV (`data/bronze/`).
- **Silver (Data Quality & Validation — `quality_check.py`):** Enforces required columns, key non-null checks, deduplication on `(airport_code, forecast_time_utc)`, and physical/operational range bounds. Invalid rows are isolated into `data/silver/quarantined_rows.csv` while clean rows are written to `data/silver/weather_silver.csv`.
- **Gold (Star Schema Warehouse — `build_gold.py`):** Builds `dim_airport`, `dim_time`, and `fact_hub_weather` (with derived `weather_risk_flag` classifications) in DuckDB (`data/gold/aviation_weather.duckdb`) and exports analytical CSV marts.
- **Orchestration (`run_pipeline.py`):** Executes Bronze → Silver → Gold sequentially with start/end logging, timing, and failure propagation.

## How to Run Locally

```bash
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --no-cache-dir -r requirements.txt
python run_pipeline.py