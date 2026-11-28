import json
from datetime import datetime, timezone
from pathlib import Path
import pandas as pd
import requests

API_URL = "https://api.open-meteo.com/v1/forecast"

HUBS = [
    {"airport_code": "DEL", "city": "Delhi", "lat": 28.5562, "lon": 77.1000},
    {"airport_code": "BOM", "city": "Mumbai", "lat": 19.0896, "lon": 72.8656},
    {"airport_code": "BLR", "city": "Bengaluru", "lat": 13.1986, "lon": 77.7066},
    {"airport_code": "MAA", "city": "Chennai", "lat": 12.9941, "lon": 80.1709},
]


def fetch_hub_weather(hub: dict) -> dict:
    params = {
        "latitude": hub["lat"],
        "longitude": hub["lon"],
        "hourly": "temperature_2m,precipitation,wind_speed_10m",
        "timezone": "UTC",
    }
    response = requests.get(API_URL, params=params, timeout=30)
    response.raise_for_status()
    return {
        "airport_code": hub["airport_code"],
        "city": hub["city"],
        "ingested_at_utc": datetime.now(timezone.utc).isoformat(),
        "raw_response": response.json(),
    }


def flatten_to_dataframe(records: list[dict]) -> pd.DataFrame:
    rows = []
    for rec in records:
        hourly = rec["raw_response"].get("hourly", {})
        times = hourly.get("time", [])
        temps = hourly.get("temperature_2m", [])
        precip = hourly.get("precipitation", [])
        winds = hourly.get("wind_speed_10m", [])

        for i in range(len(times)):
            rows.append(
                {
                    "airport_code": rec["airport_code"],
                    "city": rec["city"],
                    "forecast_time_utc": times[i],
                    "temperature_c": temps[i] if i < len(temps) else None,
                    "precipitation_mm": precip[i] if i < len(precip) else None,
                    "wind_speed_kmh": winds[i] if i < len(winds) else None,
                    "ingested_at_utc": rec["ingested_at_utc"],
                }
            )
    return pd.DataFrame(rows)


def run_ingestion() -> None:
    bronze_dir = Path("data/bronze")
    bronze_dir.mkdir(parents=True, exist_ok=True)

    records = [fetch_hub_weather(hub) for hub in HUBS]

    timestamp_slug = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    json_path = bronze_dir / f"weather_bronze_{timestamp_slug}.json"
    with json_path.open("w", encoding="utf-8") as f:
        json.dump(records, f, indent=2)

    df = flatten_to_dataframe(records)
    csv_path = bronze_dir / "weather_bronze_latest.csv"
    df.to_csv(csv_path, index=False)

    print(f"Saved JSON: {json_path}")
    print(f"Saved CSV ({len(df)} rows): {csv_path}")


if __name__ == "__main__":
    run_ingestion()