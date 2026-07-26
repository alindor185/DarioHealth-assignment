from datetime import date

import pandas as pd
import pytest

from src.features import _is_pre_holiday, add_seasonal_features

EXPECTED_COLUMNS = [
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


def _clean_df(dates):
    ts = pd.to_datetime(sorted(dates))
    return pd.DataFrame({"date": ts, "close": list(range(100, 100 + len(ts)))})


class TestIsPreHoliday:
    def test_when_gap_is_regular_weekend_expects_false(self):
        current = pd.Timestamp("2024-01-05")  # Friday
        next_date = pd.Timestamp("2024-01-08")  # Monday
        valid_days = {date(2024, 1, 5), date(2024, 1, 8)}
        assert _is_pre_holiday(current, next_date, valid_days) is False

    def test_when_gap_includes_a_weekday_holiday_expects_true(self):
        current = pd.Timestamp("2024-01-02")  # Tuesday
        next_date = pd.Timestamp("2024-01-04")  # Thursday, Wed 1/3 is a missing weekday
        valid_days = {date(2024, 1, 2), date(2024, 1, 4)}
        assert _is_pre_holiday(current, next_date, valid_days) is True

    def test_when_next_date_is_nan_expects_false(self):
        current = pd.Timestamp("2024-01-02")
        assert _is_pre_holiday(current, pd.NaT, set()) is False

    def test_when_next_date_is_the_following_calendar_day_expects_false(self):
        current = pd.Timestamp("2024-01-02")
        next_date = pd.Timestamp("2024-01-03")
        valid_days = {date(2024, 1, 2), date(2024, 1, 3)}
        assert _is_pre_holiday(current, next_date, valid_days) is False

    def test_when_gap_spans_holiday_plus_weekend_expects_true(self):
        current = pd.Timestamp("2024-01-05")  # Friday
        next_date = pd.Timestamp("2024-01-09")  # Tuesday, Monday 1/8 missing
        valid_days = {date(2024, 1, 5), date(2024, 1, 9)}
        assert _is_pre_holiday(current, next_date, valid_days) is True


class TestSeasonYear:
    @pytest.mark.parametrize(
        "month_date,expected_season_year",
        [
            ("2023-11-15", 2023),
            ("2023-12-15", 2023),
            ("2024-01-15", 2023),
            ("2024-04-15", 2023),
            ("2024-05-15", 2024),
        ],
    )
    def test_season_year_for_single_month(self, month_date, expected_season_year):
        df = _clean_df([month_date])
        valid_days = {pd.Timestamp(month_date).date()}
        result = add_seasonal_features(df, valid_days)
        assert result.loc[0, "season_year"] == expected_season_year

    def test_season_year_across_nov_apr_window_expects_single_consistent_value(self):
        dates = [
            "2023-11-15",
            "2023-12-15",
            "2024-01-15",
            "2024-02-15",
            "2024-03-15",
            "2024-04-15",
        ]
        df = _clean_df(dates)
        valid_days = {pd.Timestamp(d).date() for d in dates}
        result = add_seasonal_features(df, valid_days)
        assert result["season_year"].nunique() == 1
        assert result["season_year"].iloc[0] == 2023


class TestTradingDayOfMonth:
    def test_expects_1_indexed_within_month(self):
        dates = pd.bdate_range("2024-03-04", periods=5)
        df = _clean_df(dates)
        valid_days = {d.date() for d in dates}
        result = add_seasonal_features(df, valid_days)
        assert list(result["trading_day_of_month"]) == [1, 2, 3, 4, 5]

    def test_from_end_expects_1_on_last_trading_day_of_month(self):
        dates = pd.bdate_range("2024-03-04", periods=5)
        df = _clean_df(dates)
        valid_days = {d.date() for d in dates}
        result = add_seasonal_features(df, valid_days)
        assert list(result["trading_day_of_month_from_end"]) == [5, 4, 3, 2, 1]

    def test_resets_across_month_boundary_expects_starts_at_1_for_new_month(self):
        march_days = pd.bdate_range("2024-03-25", periods=4)
        april_days = pd.bdate_range("2024-04-01", periods=2)
        dates = list(march_days) + list(april_days)
        df = _clean_df(dates)
        valid_days = {d.date() for d in dates}
        result = add_seasonal_features(df, valid_days)
        april_row = result[result["month"] == 4].iloc[0]
        assert april_row["trading_day_of_month"] == 1


class TestIsTurnOfMonth:
    def test_when_last_trading_day_of_month_expects_true(self):
        dates = pd.bdate_range("2024-03-25", periods=5)  # ends Fri 3/29, last biz day of March
        df = _clean_df(dates)
        valid_days = {d.date() for d in dates}
        result = add_seasonal_features(df, valid_days)
        assert result.iloc[-1]["is_turn_of_month"] == True  # noqa: E712

    def test_when_first_three_trading_days_of_month_expects_true(self):
        dates = pd.bdate_range("2024-04-01", periods=5)
        df = _clean_df(dates)
        valid_days = {d.date() for d in dates}
        result = add_seasonal_features(df, valid_days)
        assert list(result["is_turn_of_month"].iloc[:3]) == [True, True, True]

    def test_when_fourth_trading_day_of_month_expects_false(self):
        dates = pd.bdate_range("2024-04-01", periods=5)
        df = _clean_df(dates)
        valid_days = {d.date() for d in dates}
        result = add_seasonal_features(df, valid_days)
        assert result.iloc[3]["is_turn_of_month"] == False  # noqa: E712

    def test_when_middle_of_month_expects_false(self):
        dates = pd.bdate_range("2024-04-01", periods=10)
        df = _clean_df(dates)
        valid_days = {d.date() for d in dates}
        result = add_seasonal_features(df, valid_days)
        mid_row = result.iloc[5]  # 6th trading day of a 10-day month: clear of both edges
        assert mid_row["is_turn_of_month"] == False  # noqa: E712


class TestHalfYearPeriod:
    @pytest.mark.parametrize(
        "month_date,expected_label",
        [
            ("2024-11-15", "Nov-Apr"),
            ("2024-12-15", "Nov-Apr"),
            ("2024-01-15", "Nov-Apr"),
            ("2024-02-15", "Nov-Apr"),
            ("2024-03-15", "Nov-Apr"),
            ("2024-04-15", "Nov-Apr"),
            ("2024-05-15", "May-Oct"),
            ("2024-06-15", "May-Oct"),
            ("2024-10-15", "May-Oct"),
        ],
    )
    def test_half_year_period_label(self, month_date, expected_label):
        df = _clean_df([month_date])
        valid_days = {pd.Timestamp(month_date).date()}
        result = add_seasonal_features(df, valid_days)
        assert result.loc[0, "half_year_period"] == expected_label


class TestIsSantaClausWindow:
    def test_when_last_five_trading_days_of_december_expects_true(self):
        dates = pd.bdate_range("2024-12-01", "2024-12-31")
        df = _clean_df(dates)
        valid_days = {d.date() for d in dates}
        result = add_seasonal_features(df, valid_days)
        assert result.iloc[-5:]["is_santa_claus_window"].all()

    def test_when_sixth_to_last_trading_day_of_december_expects_false(self):
        dates = pd.bdate_range("2024-12-01", "2024-12-31")
        df = _clean_df(dates)
        valid_days = {d.date() for d in dates}
        result = add_seasonal_features(df, valid_days)
        assert result.iloc[-6]["is_santa_claus_window"] == False  # noqa: E712

    def test_when_first_two_trading_days_of_january_expects_true(self):
        dates = pd.bdate_range("2025-01-01", "2025-01-31")
        df = _clean_df(dates)
        valid_days = {d.date() for d in dates}
        result = add_seasonal_features(df, valid_days)
        assert result.iloc[:2]["is_santa_claus_window"].all()

    def test_when_third_trading_day_of_january_expects_false(self):
        dates = pd.bdate_range("2025-01-01", "2025-01-31")
        df = _clean_df(dates)
        valid_days = {d.date() for d in dates}
        result = add_seasonal_features(df, valid_days)
        assert result.iloc[2]["is_santa_claus_window"] == False  # noqa: E712

    def test_when_other_months_expects_false(self):
        df = _clean_df(["2024-06-14"])
        valid_days = {date(2024, 6, 14)}
        result = add_seasonal_features(df, valid_days)
        assert result.loc[0, "is_santa_claus_window"] == False  # noqa: E712


class TestDailyReturn:
    def test_expects_pct_change_of_close(self):
        dates = pd.bdate_range("2024-03-04", periods=3)
        df = pd.DataFrame({"date": dates, "close": [100.0, 110.0, 99.0]})
        valid_days = {d.date() for d in dates}
        result = add_seasonal_features(df, valid_days)
        assert result["daily_return"].iloc[1] == pytest.approx(0.10)
        assert result["daily_return"].iloc[2] == pytest.approx(-0.1, rel=1e-2)

    def test_first_row_expects_nan(self):
        dates = pd.bdate_range("2024-03-04", periods=2)
        df = pd.DataFrame({"date": dates, "close": [100.0, 110.0]})
        valid_days = {d.date() for d in dates}
        result = add_seasonal_features(df, valid_days)
        assert pd.isna(result["daily_return"].iloc[0])


class TestAddSeasonalFeaturesSchema:
    def test_expects_exactly_twelve_expected_columns_in_order(self):
        dates = pd.bdate_range("2024-03-04", periods=3)
        df = _clean_df(dates)
        valid_days = {d.date() for d in dates}
        result = add_seasonal_features(df, valid_days)
        assert list(result.columns) == EXPECTED_COLUMNS

    def test_expects_same_row_count_as_input(self):
        dates = pd.bdate_range("2024-03-04", periods=5)
        df = _clean_df(dates)
        valid_days = {d.date() for d in dates}
        result = add_seasonal_features(df, valid_days)
        assert len(result) == len(df)

    def test_when_input_unsorted_expects_output_sorted_by_date(self):
        dates = list(pd.bdate_range("2024-03-04", periods=5))
        shuffled = [dates[2], dates[0], dates[4], dates[1], dates[3]]
        df = pd.DataFrame({"date": shuffled, "close": [1, 2, 3, 4, 5]})
        valid_days = {d.date() for d in dates}
        result = add_seasonal_features(df, valid_days)
        assert list(result["date"]) == sorted(shuffled)
