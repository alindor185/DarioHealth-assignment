"""Main ETL entry point: fetch NASDAQCOM from FRED, validate against the NASDAQ
trading calendar, enrich with seasonal features, and store results locally."""

import io
import json
from datetime import date
from pathlib import Path

import pandas as pd

from src.calendar_validation import get_valid_trading_days, validate
from src.features import add_seasonal_features
from src.fred_client import FredFetchError, fetch_nasdaq_csv

RAW_DIR = Path("data/raw")
PROCESSED_DIR = Path("data/processed")
LOOKBACK_YEARS = 30


def _latest_cached_raw_file():
    """Most recent nasdaqcom_*.csv in RAW_DIR, or None if none cached yet."""
    candidates = sorted(RAW_DIR.glob("nasdaqcom_*.csv"))
    return candidates[-1] if candidates else None


def extract():
    """Fetch raw NASDAQCOM CSV from FRED, reusing today's cached copy if present."""
    today = date.today()
    start_date = today.replace(year=today.year - LOOKBACK_YEARS)
    raw_path = RAW_DIR / f"nasdaqcom_{today.isoformat()}.csv"

    if raw_path.exists():
        print(f"Using cached raw file: {raw_path}")
        return raw_path.read_text(), start_date.isoformat(), today.isoformat()

    try:
        raw_csv_text = fetch_nasdaq_csv(start_date=start_date.isoformat())
    except FredFetchError as e:
        fallback_path = _latest_cached_raw_file()
        if fallback_path is None:
            raise RuntimeError(
                f"{e}\nNo previously cached raw data in {RAW_DIR}/ to fall back to "
                "either — can't proceed. Check your network connection and retry."
            ) from e
        print(f"WARNING: live fetch failed ({e})")
        print(f"Falling back to most recent cached raw file: {fallback_path}")
        return fallback_path.read_text(), start_date.isoformat(), today.isoformat()

    RAW_DIR.mkdir(parents=True, exist_ok=True)
    raw_path.write_text(raw_csv_text)
    print(f"Fetched and cached raw file: {raw_path}")
    return raw_csv_text, start_date.isoformat(), today.isoformat()


def transform(raw_csv_text: str, start_date: str, end_date: str):
    """Parse raw CSV, validate against the trading calendar, and add seasonal features."""
    raw_df = pd.read_csv(io.StringIO(raw_csv_text))
    raw_df = raw_df.rename(columns={"observation_date": "date", "NASDAQCOM": "close"})
    raw_df["date"] = pd.to_datetime(raw_df["date"])
    raw_df["close"] = pd.to_numeric(raw_df["close"], errors="coerce")

    valid_trading_days = get_valid_trading_days(start_date, end_date)
    clean_df, flagged_df, summary = validate(raw_df, valid_trading_days)
    enriched_df = add_seasonal_features(clean_df, valid_trading_days)

    return enriched_df, flagged_df, summary


def load(enriched_df: pd.DataFrame, flagged_df: pd.DataFrame, summary: dict):
    """Persist the enriched daily table, flagged dates, and validation summary."""
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)

    enriched_df.to_csv(PROCESSED_DIR / "nasdaq_daily.csv", index=False)
    flagged_df.to_csv(PROCESSED_DIR / "nasdaq_flagged_dates.csv", index=False)
    with open(PROCESSED_DIR / "nasdaq_validation_summary.json", "w") as f:
        json.dump(summary, f, indent=2)

    print(f"Wrote {len(enriched_df)} clean rows, {len(flagged_df)} flagged rows.")
    print(json.dumps(summary, indent=2))


def run():
    raw_csv_text, start_date, end_date = extract()
    enriched_df, flagged_df, summary = transform(raw_csv_text, start_date, end_date)
    load(enriched_df, flagged_df, summary)


if __name__ == "__main__":
    run()
