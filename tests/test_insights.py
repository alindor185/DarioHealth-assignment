import pandas as pd
import pytest

from src.insights import summarize_by_group, summarize_excess_by_year


def _group_df(rows):
    """rows: list of (group, daily_return) tuples."""
    return pd.DataFrame(rows, columns=["group", "daily_return"])


def _multi_year_df(
    effect_counts,
    effect_value="X",
    baseline_value="Y",
    group_col="group",
    year_col="year",
    effect_return=0.02,
    baseline_return=0.01,
    baseline_count=100,
    years_without_baseline=None,
):
    """Build a synthetic df with `count` effect rows per year, plus a fixed
    number of baseline rows for every year unless listed in years_without_baseline
    (summarize_excess_by_year inner-joins effect/baseline per year, so a year
    missing one side drops out entirely)."""
    years_without_baseline = years_without_baseline or set()
    rows = []
    for year, count in effect_counts.items():
        rows.extend({year_col: year, group_col: effect_value, "daily_return": effect_return} for _ in range(count))
        if year not in years_without_baseline:
            rows.extend(
                {year_col: year, group_col: baseline_value, "daily_return": baseline_return}
                for _ in range(baseline_count)
            )
    return pd.DataFrame(rows)


class TestSummarizeByGroup:
    def test_expects_mean_and_count_per_group(self):
        df = _group_df([("A", 0.01), ("A", 0.03), ("B", 0.02)])
        result = summarize_by_group(df, "group")
        a_row = result[result["group"] == "A"].iloc[0]
        b_row = result[result["group"] == "B"].iloc[0]
        assert a_row["mean_return"] == pytest.approx(0.02)
        assert a_row["trading_days"] == 2
        assert b_row["mean_return"] == pytest.approx(0.02)
        assert b_row["trading_days"] == 1

    def test_expects_nan_value_rows_dropped_and_excluded_from_count(self):
        df = _group_df([("A", 0.01), ("A", float("nan"))])
        result = summarize_by_group(df, "group")
        row = result[result["group"] == "A"].iloc[0]
        assert row["trading_days"] == 1
        assert row["mean_return"] == pytest.approx(0.01)

    def test_when_value_col_specified_expects_uses_that_column(self):
        df = pd.DataFrame({"group": ["A", "A"], "other_return": [0.1, 0.3]})
        result = summarize_by_group(df, "group", value_col="other_return")
        assert result.iloc[0]["mean_return"] == pytest.approx(0.2)

    def test_when_group_col_has_single_value_expects_single_row_result(self):
        df = _group_df([("A", 0.01), ("A", 0.02)])
        result = summarize_by_group(df, "group")
        assert len(result) == 1


class TestSummarizeExcessByYear:
    def test_when_first_year_is_truncated_expects_first_year_dropped(self):
        df = _multi_year_df({2020: 30, 2021: 250, 2022: 250})
        result = summarize_excess_by_year(df, "group", "X")
        assert list(result["year"]) == [2021, 2022]

    def test_when_last_year_is_truncated_expects_last_year_dropped(self):
        df = _multi_year_df({2020: 250, 2021: 250, 2022: 40})
        result = summarize_excess_by_year(df, "group", "X")
        assert list(result["year"]) == [2020, 2021]

    def test_when_first_and_last_years_both_truncated_expects_both_dropped(self):
        df = _multi_year_df({2020: 30, 2021: 250, 2022: 40})
        result = summarize_excess_by_year(df, "group", "X")
        assert list(result["year"]) == [2021]

    def test_when_interior_year_is_thin_but_not_edge_expects_year_kept(self):
        df = _multi_year_df({2020: 250, 2021: 30, 2022: 250})
        result = summarize_excess_by_year(df, "group", "X")
        assert list(result["year"]) == [2020, 2021, 2022]

    def test_when_edge_year_meets_completeness_threshold_expects_year_kept(self):
        df = _multi_year_df({2020: 200, 2021: 250, 2022: 250})
        result = summarize_excess_by_year(df, "group", "X")
        assert list(result["year"]) == [2020, 2021, 2022]

    def test_when_only_one_year_present_expects_year_kept(self):
        df = _multi_year_df({2020: 5})
        result = summarize_excess_by_year(df, "group", "X")
        assert list(result["year"]) == [2020]

    def test_when_two_years_present_and_only_first_truncated_expects_first_dropped_second_kept(self):
        df = _multi_year_df({2020: 30, 2021: 250})
        result = summarize_excess_by_year(df, "group", "X")
        assert list(result["year"]) == [2021]

    def test_when_year_has_effect_rows_but_no_baseline_rows_expects_year_dropped(self):
        df = _multi_year_df({2020: 50, 2021: 250}, years_without_baseline={2020})
        result = summarize_excess_by_year(df, "group", "X")
        assert list(result["year"]) == [2021]

    def test_expects_effect_and_baseline_means_computed_separately(self):
        rows = (
            [{"year": 2020, "group": "X", "daily_return": 0.02}] * 10
            + [{"year": 2020, "group": "Y", "daily_return": -0.01}] * 5
            + [{"year": 2020, "group": "Z", "daily_return": 0.5}] * 3  # also baseline: group != "X"
        )
        df = pd.DataFrame(rows)
        result = summarize_excess_by_year(df, "group", "X")
        row = result.iloc[0]
        assert row["mean_return_effect"] == pytest.approx(0.02)
        expected_baseline = (5 * -0.01 + 3 * 0.5) / 8
        assert row["mean_return_baseline"] == pytest.approx(expected_baseline)
        assert row["trading_days"] == 10  # effect-only count, not effect+baseline
        assert row["excess_return"] == pytest.approx(row["mean_return_effect"] - row["mean_return_baseline"])

    def test_when_custom_year_col_specified_expects_uses_that_column(self):
        df = _multi_year_df({2020: 250, 2021: 250}, year_col="season_year")
        result = summarize_excess_by_year(df, "group", "X", year_col="season_year")
        assert list(result["year"]) == [2020, 2021]

    def test_when_custom_min_year_completeness_expects_different_threshold_applied(self):
        df = _multi_year_df({2020: 100, 2021: 250, 2022: 250})
        default_result = summarize_excess_by_year(df, "group", "X")
        lenient_result = summarize_excess_by_year(df, "group", "X", min_year_completeness=0.3)
        assert 2020 not in list(default_result["year"])
        assert 2020 in list(lenient_result["year"])

    def test_expects_nan_value_rows_dropped_before_aggregation(self):
        df = _multi_year_df({2020: 3})
        nan_rows = pd.DataFrame([{"year": 2020, "group": "X", "daily_return": float("nan")}] * 2)
        df = pd.concat([df, nan_rows], ignore_index=True)
        result = summarize_excess_by_year(df, "group", "X")
        assert result.iloc[0]["trading_days"] == 3
