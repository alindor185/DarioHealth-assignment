"""Streamlit application: presents processed data with interactive views."""

import calendar
import json
from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st

from src.insights import summarize_by_group, summarize_excess_by_year

DATA_PATH = Path("data/processed/nasdaq_daily.csv")
SUMMARY_PATH = Path("data/processed/nasdaq_validation_summary.json")

MONTH_NAMES = {i: calendar.month_abbr[i] for i in range(1, 13)}

st.set_page_config(page_title="DarioHealth Assignment", layout="wide")


@st.cache_data
def load_data() -> pd.DataFrame:
    return pd.read_csv(DATA_PATH, parse_dates=["date"])


@st.cache_data
def load_summary() -> dict:
    with open(SUMMARY_PATH) as f:
        return json.load(f)


def _pct(x: float) -> str:
    return f"{x * 100:.3f}%"


def _bar_chart(summary: pd.DataFrame, category_col: str, highlight: str = None) -> alt.Chart:
    color = alt.value("#1f77b4")
    if highlight is not None:
        color = alt.condition(
            alt.datum[category_col] == highlight, alt.value("#d62728"), alt.value("#1f77b4")
        )
    return (
        alt.Chart(summary)
        .mark_bar()
        .encode(
            x=alt.X(f"{category_col}:N", sort=None, title=None),
            y=alt.Y("mean_return:Q", title="Mean daily return", axis=alt.Axis(format=".2%")),
            color=color,
            tooltip=[category_col, alt.Tooltip("mean_return:Q", format=".3%"), "trading_days"],
        )
        .properties(height=300)
    )


def _strip_plot(yearly: pd.DataFrame, pooled_gap: float) -> alt.Chart:
    zero = alt.Chart(pd.DataFrame({"y": [0]})).mark_rule(color="#888888").encode(y="y:Q")
    points = (
        alt.Chart(yearly)
        .mark_circle(size=70, stroke="white", strokeWidth=0.6)
        .encode(
            x=alt.X("year:O", title=None),
            y=alt.Y("excess_return:Q", title="Excess return (effect − baseline, that year)", axis=alt.Axis(format=".2%")),
            color=alt.condition(alt.datum.excess_return >= 0, alt.value("#1f77b4"), alt.value("#d62728")),
            tooltip=[
                "year:O",
                alt.Tooltip("excess_return:Q", format=".3%", title="excess vs. baseline"),
                alt.Tooltip("mean_return_effect:Q", format=".3%", title="effect mean"),
                alt.Tooltip("mean_return_baseline:Q", format=".3%", title="baseline mean"),
                "trading_days",
            ],
        )
    )
    rule = (
        alt.Chart(pd.DataFrame({"pooled_gap": [pooled_gap]}))
        .mark_rule(strokeDash=[4, 3], color="#888888")
        .encode(y="pooled_gap:Q")
    )
    return (zero + rule + points).properties(height=220)


def _render_yearly_breakdown(df, group_col, effect_value, pooled_gap, year_col="year"):
    yearly = summarize_excess_by_year(df, group_col, effect_value, year_col=year_col)
    st.altair_chart(_strip_plot(yearly, pooled_gap), use_container_width=True)
    st.caption(
        "One dot per year: that year's effect-group mean minus that same year's baseline mean — "
        "i.e. the size of the claimed edge, not just the effect group's raw return. The solid "
        "line is zero (no edge that year); the dashed line is the pooled gap from the bars above. "
        "Dots scattered above zero on both sides of the dashed line suggest a broad-based effect; "
        "a pooled gap propped up by one or two dots far from the rest is not."
    )


def _render_binary_tab(df, group_col, effect_value, effect_label, baseline_label, title, caption, year_col="year"):
    summary = summarize_by_group(df, group_col)
    summary["label"] = summary[group_col].apply(lambda v: effect_label if v == effect_value else baseline_label)
    effect_row = summary[summary[group_col] == effect_value].iloc[0]
    baseline_row = summary[summary[group_col] != effect_value].iloc[0]

    st.subheader(title)
    col1, col2 = st.columns(2)
    for col, (_, row) in zip((col1, col2), summary.iterrows()):
        col.metric(row["label"], _pct(row["mean_return"]), f"{int(row['trading_days'])} trading days")
    st.altair_chart(_bar_chart(summary, "label", highlight=effect_label), use_container_width=True)
    st.caption(caption)

    st.markdown("**Per-year breakdown**")
    pooled_gap = effect_row["mean_return"] - baseline_row["mean_return"]
    _render_yearly_breakdown(df, group_col, effect_value, pooled_gap, year_col=year_col)


def _render_month_tab(df, monthly, target_month, title, caption):
    display = monthly.copy()
    display["label"] = display["month"].map(MONTH_NAMES)
    display = display.sort_values("month")

    target_label = MONTH_NAMES[target_month]
    target_row = monthly[monthly["month"] == target_month].iloc[0]
    other = monthly[monthly["month"] != target_month]
    other_mean = (other["mean_return"] * other["trading_days"]).sum() / other["trading_days"].sum()

    st.subheader(title)
    col1, col2 = st.columns(2)
    col1.metric(target_label, _pct(target_row["mean_return"]), f"{int(target_row['trading_days'])} trading days")
    col2.metric("All other months", _pct(other_mean))
    st.altair_chart(_bar_chart(display, "label", highlight=target_label), use_container_width=True)
    st.caption(caption)

    st.markdown("**Per-year breakdown**")
    pooled_gap = target_row["mean_return"] - other_mean
    _render_yearly_breakdown(df, "month", target_month, pooled_gap)


def main():
    df = load_data()
    summary = load_summary()

    with st.sidebar:
        st.markdown("**Data**")
        st.caption("NASDAQ Composite (FRED: NASDAQCOM)")
        st.caption(f"{summary['date_range']['start']} → {summary['date_range']['end']}")
        st.caption(f"{summary['clean_rows']} trading days")

    st.title("Calendar Market Anomalies — NASDAQ Composite")

    monthly = summarize_by_group(df, "month")

    tabs = st.tabs(
        [
            "Turn of Month",
            "Pre-Holiday",
            "Sell in May",
            "September Effect",
            "January Effect",
            "Santa Claus Rally",
        ]
    )

    with tabs[0]:
        _render_binary_tab(
            df,
            "is_turn_of_month",
            True,
            "Turn-of-month days",
            "Other days",
            "Turn-of-month effect",
            "The last trading day of the month plus the first three of the next have historically "
            "captured a disproportionate share of market returns compared with all other days.",
        )

    with tabs[1]:
        _render_binary_tab(
            df,
            "is_pre_holiday",
            True,
            "Day before a holiday",
            "Other days",
            "Pre-holiday drift",
            "Trading days immediately before a market closure have historically shown above-average returns.",
        )

    with tabs[2]:
        _render_binary_tab(
            df,
            "half_year_period",
            "Nov-Apr",
            "November-April",
            "May-October",
            "Sell in May / Halloween indicator",
            "The November-April half-year has historically outperformed the May-October half-year.",
            year_col="season_year",
        )

    with tabs[3]:
        _render_month_tab(
            df,
            monthly,
            9,
            "September effect",
            "September has a reputation as the weakest calendar month for average return, historically "
            "the only one reliably negative — see below how it compares to the rest of the year here.",
        )

    with tabs[4]:
        _render_month_tab(
            df,
            monthly,
            1,
            "January effect",
            "Documented in the 1970s, the January effect is expected to have faded after publication as "
            "markets priced it in.",
        )

    with tabs[5]:
        _render_binary_tab(
            df,
            "is_santa_claus_window",
            True,
            "Santa Claus window",
            "Rest of year",
            "Santa Claus rally",
            "The last five trading days of December plus the first two of January have historically "
            "shown above-average returns.",
            year_col="season_year",
        )


if __name__ == "__main__":
    main()
