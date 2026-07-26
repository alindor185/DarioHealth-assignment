"""Derive seasonal feature columns shared by all six seasonality claims."""

from datetime import timedelta

import pandas as pd

HALF_YEAR_NOV_APR_MONTHS = {11, 12, 1, 2, 3, 4}


def _is_pre_holiday(current_date, next_date, valid_trading_days: set) -> bool:
    """True if a weekday (holiday, not weekend) falls strictly between current and next trading day."""
    if pd.isna(next_date):
        return False
    d = current_date.date() + timedelta(days=1)
    end = next_date.date()
    while d < end:
        if d.weekday() < 5 and d not in valid_trading_days:
            return True
        d += timedelta(days=1)
    return False


def add_seasonal_features(clean_df: pd.DataFrame, valid_trading_days: set) -> pd.DataFrame:
    """Add daily_return plus every column needed by the six seasonality claims."""
    df = clean_df.sort_values("date").reset_index(drop=True).copy()

    df["daily_return"] = df["close"].pct_change()
    df["year"] = df["date"].dt.year
    df["month"] = df["date"].dt.month
    # Groups Jan-Apr with the preceding Nov-Dec so a single Nov-Apr half (or
    # Santa Claus window) isn't split across two calendar-year buckets.
    df["season_year"] = df["year"] - (df["month"] <= 4).astype(int)

    month_groups = df.groupby(["year", "month"])
    df["trading_day_of_month"] = month_groups.cumcount() + 1
    df["trading_day_of_month_from_end"] = month_groups.cumcount(ascending=False) + 1

    df["is_turn_of_month"] = (df["trading_day_of_month_from_end"] == 1) | (
        df["trading_day_of_month"] <= 3
    )

    df["half_year_period"] = df["month"].apply(
        lambda m: "Nov-Apr" if m in HALF_YEAR_NOV_APR_MONTHS else "May-Oct"
    )

    df["is_santa_claus_window"] = (
        (df["month"] == 12) & (df["trading_day_of_month_from_end"] <= 5)
    ) | ((df["month"] == 1) & (df["trading_day_of_month"] <= 2))

    next_dates = df["date"].shift(-1)
    df["is_pre_holiday"] = [
        _is_pre_holiday(cur, nxt, valid_trading_days)
        for cur, nxt in zip(df["date"], next_dates)
    ]

    return df[
        [
            "date",
            "close",
            "daily_return",
            "year",
            "month",
            "season_year",
            "trading_day_of_month",
            "trading_day_of_month_from_end",
            "is_turn_of_month",
            "is_pre_holiday",
            "half_year_period",
            "is_santa_claus_window",
        ]
    ]
