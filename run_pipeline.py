from datetime import datetime, timezone
import time

from ingest import run_ingestion
from quality_check import run_quality_checks
from build_gold import build_star_schema


def main() -> None:
    start_ts = time.perf_counter()
    started_at = datetime.now(timezone.utc).isoformat()
    print(f"=== Aviation Weather Pipeline Started at {started_at} ===")

    try:
        print("\n[1/3] Running Bronze Ingestion...")
        run_ingestion()

        print("\n[2/3] Running Silver Data Quality Checks...")
        run_quality_checks()

        print("\n[3/3] Building Gold Star Schema (DuckDB + CSV Marts)...")
        build_star_schema()

        elapsed = round(time.perf_counter() - start_ts, 2)
        print(f"\n=== Pipeline Succeeded in {elapsed}s ===")
    except Exception as exc:
        print(f"\n[ERROR] Pipeline failed: {exc}")
        raise


if __name__ == "__main__":
    main()