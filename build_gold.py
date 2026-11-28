from pathlib import Path
import duckdb
import pandas as pd


def build_star_schema(silver_csv: Path = Path("data/silver/weather_silver.csv")) -> None:
    if not silver_csv.exists():
        raise FileNotFoundError(f"Missing {silver_csv}. Run python quality_check.py first.")

    gold_dir = Path("data/gold")
    gold_dir.mkdir(parents=True, exist_ok=True)
    db_path = gold_dir / "aviation_weather.duckdb"

    df = pd.read_csv(silver_csv)
    df["forecast_dt"] = pd.to_datetime(df["forecast_time_utc"], utc=True)

    # 1. Dimension: dim_airport
    hub_metadata = pd.DataFrame(
        [
            {"airport_code": "DEL", "city": "Delhi", "region": "North", "latitude": 28.5562, "longitude": 77.1000},
            {"airport_code": "BOM", "city": "Mumbai", "region": "West", "latitude": 19.0896, "longitude": 72.8656},
            {"airport_code": "BLR", "city": "Bengaluru", "region": "South", "latitude": 13.1986, "longitude": 77.7066},
            {"airport_code": "MAA", "city": "Chennai", "region": "South", "latitude": 12.9941, "longitude": 80.1709},
        ]
    )
    dim_airport = hub_metadata[hub_metadata["airport_code"].isin(df["airport_code"].unique())].copy()

    # 2. Dimension: dim_time
    unique_times = df[["forecast_time_utc", "forecast_dt"]].drop_duplicates().sort_values("forecast_dt")
    dim_time = pd.DataFrame(
        {
            "forecast_time_utc": unique_times["forecast_time_utc"],
            "date": unique_times["forecast_dt"].dt.strftime("%Y-%m-%d"),
            "year": unique_times["forecast_dt"].dt.year,
            "month": unique_times["forecast_dt"].dt.month,
            "day": unique_times["forecast_dt"].dt.day,
            "hour_utc": unique_times["forecast_dt"].dt.hour,
            "day_name": unique_times["forecast_dt"].dt.day_name(),
        }
    )

    # 3. Fact: fact_hub_weather (with operational weather risk classification)
    def classify_risk(row: pd.Series) -> str:
        if row["wind_speed_kmh"] >= 25 or row["precipitation_mm"] >= 5.0:
            return "High Operational Risk"
        if row["wind_speed_kmh"] >= 15 or row["precipitation_mm"] > 0.0:
            return "Moderate Watch"
        return "Normal"

    fact_hub_weather = df[
        [
            "airport_code",
            "forecast_time_utc",
            "temperature_c",
            "precipitation_mm",
            "wind_speed_kmh",
            "ingested_at_utc",
        ]
    ].copy()
    fact_hub_weather["weather_risk_flag"] = fact_hub_weather.apply(classify_risk, axis=1)

    # Save Gold CSV tables (easy to inspect or connect to Power BI)
    dim_airport.to_csv(gold_dir / "dim_airport.csv", index=False)
    dim_time.to_csv(gold_dir / "dim_time.csv", index=False)
    fact_hub_weather.to_csv(gold_dir / "fact_hub_weather.csv", index=False)

    # Load into DuckDB Warehouse
    con = duckdb.connect(str(db_path))
    con.execute("CREATE OR REPLACE TABLE dim_airport AS SELECT * FROM dim_airport")
    con.execute("CREATE OR REPLACE TABLE dim_time AS SELECT * FROM dim_time")
    con.execute("CREATE OR REPLACE TABLE fact_hub_weather AS SELECT * FROM fact_hub_weather")

    # Run a sample analytical SQL query joining Fact + Dimensions
    summary = con.execute(
        """
        SELECT
            a.airport_code,
            a.city,
            a.region,
            COUNT(*) AS total_hours,
            ROUND(AVG(f.temperature_c), 1) AS avg_temp_c,
            ROUND(MAX(f.wind_speed_kmh), 1) AS peak_wind_kmh,
            SUM(CASE WHEN f.weather_risk_flag != 'Normal' THEN 1 ELSE 0 END) AS watch_or_risk_hours
        FROM fact_hub_weather f
        JOIN dim_airport a ON f.airport_code = a.airport_code
        GROUP BY a.airport_code, a.city, a.region
        ORDER BY watch_or_risk_hours DESC, peak_wind_kmh DESC
        """
    ).fetchdf()
    con.close()

    print(f"Saved Gold Star Schema tables to {gold_dir} and DuckDB database {db_path}\n")
    print("Hub Weather Risk Summary (from Star Schema SQL Join):")
    print(summary.to_string(index=False))


if __name__ == "__main__":
    build_star_schema()