from pathlib import Path
import pandas as pd


def run_quality_checks(input_csv: Path = Path("data/bronze/weather_bronze_latest.csv")) -> None:
    if not input_csv.exists():
        raise FileNotFoundError(f"Missing {input_csv}. Run python ingest.py first.")

    df = pd.read_csv(input_csv)
    silver_dir = Path("data/silver")
    silver_dir.mkdir(parents=True, exist_ok=True)

    df["temperature_c"] = pd.to_numeric(df["temperature_c"], errors="coerce")
    df["precipitation_mm"] = pd.to_numeric(df["precipitation_mm"], errors="coerce")
    df["wind_speed_kmh"] = pd.to_numeric(df["wind_speed_kmh"], errors="coerce")

    has_keys = df["airport_code"].notna() & df["forecast_time_utc"].notna()
    valid_temp = df["temperature_c"].between(-60, 60, inclusive="both")
    valid_precip = df["precipitation_mm"].notna() & (df["precipitation_mm"] >= 0)
    valid_wind = df["wind_speed_kmh"].notna() & (df["wind_speed_kmh"] >= 0)
    not_duplicate = ~df.duplicated(subset=["airport_code", "forecast_time_utc"], keep="first")

    is_valid = has_keys & valid_temp & valid_precip & valid_wind & not_duplicate

    valid_df = df[is_valid].copy()
    bad_df = df[~is_valid].copy()

    silver_path = silver_dir / "weather_silver.csv"
    valid_df.to_csv(silver_path, index=False)

    if not bad_df.empty:
        quarantine_path = silver_dir / "quarantined_rows.csv"
        bad_df.to_csv(quarantine_path, index=False)
        print(f"Quarantined {len(bad_df)} bad rows to {quarantine_path}")
    else:
        print("Data quality passed: 0 quarantined rows.")

    print(f"Saved Silver CSV ({len(valid_df)} clean rows): {silver_path}")


if __name__ == "__main__":
    run_quality_checks()