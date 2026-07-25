"""Validate FRED NASDAQCOM observations against NASDAQ trading-day calendar.

Splits raw observations into a clean series (real values on real trading days)
and a flagged set of dates where FRED's data disagrees with what the exchange
calendar says should be a trading day.
"""

from collections import Counter

import pandas as pd
import pandas_market_calendars as mcal


def get_valid_trading_days(start_date: str, end_date: str) -> set:
    """Return the set of trading-day dates (datetime.date) for NASDAQ between start/end."""
    cal = mcal.get_calendar("NASDAQ")
    valid_days = cal.valid_days(start_date=start_date, end_date=end_date)
    return {d.date() for d in valid_days.tz_localize(None)}


def validate(raw_df: pd.DataFrame, valid_trading_days: set):
    """Classify every relevant date into clean / flagged, per the A-E case table.

    raw_df must have a 'date' column (datetime64) and a 'close' column (float,
    NaN where FRED returned an empty value).
    """
    fred_dates_all = set(raw_df["date"].dt.date)
    fred_dates_with_value = set(raw_df.loc[raw_df["close"].notna(), "date"].dt.date)

    all_dates_to_check = valid_trading_days | fred_dates_all

    flagged = []
    for d in sorted(all_dates_to_check):
        in_valid = d in valid_trading_days
        in_fred_all = d in fred_dates_all
        has_value = d in fred_dates_with_value

        if in_valid and has_value:
            continue  # case A: normal trading day
        if in_valid and not in_fred_all:
            flagged.append((d, "missing_on_trading_day"))  # case B
        elif in_valid and in_fred_all and not has_value:
            flagged.append((d, "empty_value_on_trading_day"))  # case C
        elif not in_valid and in_fred_all and not has_value:
            continue  # case D: benign holiday/weekend gap
        elif not in_valid and has_value:
            flagged.append((d, "value_present_on_non_trading_day"))  # case E

    clean_df = (
        raw_df[raw_df["close"].notna() & raw_df["date"].dt.date.isin(valid_trading_days)]
        [["date", "close"]]
        .sort_values("date")
        .reset_index(drop=True)
    )

    flagged_df = pd.DataFrame(flagged, columns=["date", "issue_type"])

    summary = {
        "date_range": {
            "start": str(min(all_dates_to_check)),
            "end": str(max(all_dates_to_check)),
        },
        "valid_trading_days_expected": len(valid_trading_days),
        "clean_rows": len(clean_df),
        "flagged_total": len(flagged_df),
        "flagged_counts": dict(Counter(issue for _, issue in flagged)),
    }

    return clean_df, flagged_df, summary
