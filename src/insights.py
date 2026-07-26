"""Shared aggregation helper for the six calendar-anomaly dashboard sections."""

import pandas as pd


def summarize_by_group(df: pd.DataFrame, group_col: str, value_col: str = "daily_return") -> pd.DataFrame:
    """Mean return and trading-day count per group, dropping the one NaN first-row return."""
    return (
        df.dropna(subset=[value_col])
        .groupby(group_col)[value_col]
        .agg(mean_return="mean", trading_days="count")
        .reset_index()
    )


def summarize_excess_by_year(
    df: pd.DataFrame,
    group_col: str,
    effect_value,
    year_col: str = "year",
    value_col: str = "daily_return",
    min_year_completeness: float = 0.7,
) -> pd.DataFrame:
    """Per-year excess of the effect group's mean return over that same year's baseline
    (every other row of group_col that year) — i.e. the size of the claimed edge, per year.

    Every one of the six claims is really a two-group comparison (effect days vs.
    baseline days, or one month/half-year vs. the rest). A year where the effect
    group's own mean looks good tells you nothing if the baseline did just as well
    that year — the claim is about the gap, so that's what gets plotted per year,
    not the effect group's raw mean in isolation.

    Pass year_col="season_year" for effects whose window spans a calendar year
    boundary (e.g. Nov-Apr, Santa Claus) so a single occurrence isn't split
    across two years.

    The dataset itself starts and ends mid-year, so a group_col that recurs
    many times a year (turn-of-month, pre-holiday) gets a truncated first
    and/or last year with far fewer effect-group observations than a normal
    year — that reads as a wild outlier year when it's really just missing
    months. Drop the first/last year only, and only when it's well under a
    normal year's count, so a genuinely thin interior year (e.g. September
    2001) stays in.
    """
    d = df.dropna(subset=[value_col])
    effect = d[d[group_col] == effect_value].groupby(year_col)[value_col].agg(mean_return="mean", trading_days="count")
    baseline = d[d[group_col] != effect_value].groupby(year_col)[value_col].agg(mean_return="mean")
    yearly = (
        effect.join(baseline, how="inner", lsuffix="_effect", rsuffix="_baseline")
        .reset_index()
        .rename(columns={year_col: "year"})
        .sort_values("year")
        .reset_index(drop=True)
    )
    yearly["excess_return"] = yearly["mean_return_effect"] - yearly["mean_return_baseline"]
    is_edge = yearly.index.isin([0, len(yearly) - 1])
    is_truncated = yearly["trading_days"] < min_year_completeness * yearly["trading_days"].max()
    return yearly[~(is_edge & is_truncated)].reset_index(drop=True)
