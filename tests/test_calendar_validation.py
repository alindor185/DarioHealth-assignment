from collections import Counter
from datetime import date

import pandas as pd

from src.calendar_validation import get_valid_trading_days, validate


class TestGetValidTradingDays:
    def test_when_range_includes_known_holiday_expects_holiday_excluded(self):
        days = get_valid_trading_days("2023-12-18", "2023-12-29")
        assert date(2023, 12, 25) not in days  # Christmas Day, NASDAQ closed

    def test_when_range_includes_weekend_expects_weekend_excluded(self):
        days = get_valid_trading_days("2023-12-18", "2023-12-29")
        assert date(2023, 12, 23) not in days  # Saturday
        assert date(2023, 12, 24) not in days  # Sunday

    def test_expects_returns_set_of_date_objects(self):
        days = get_valid_trading_days("2024-01-02", "2024-01-02")
        assert all(type(d) is date for d in days)

    def test_when_start_equals_end_and_is_trading_day_expects_single_day_set(self):
        days = get_valid_trading_days("2024-01-02", "2024-01-02")
        assert days == {date(2024, 1, 2)}


class TestValidate:
    def test_case_a_trading_day_with_value_expects_in_clean_and_not_flagged(
        self, valid_trading_days_case_table, raw_df_all_cases
    ):
        clean_df, flagged_df, _ = validate(raw_df_all_cases, valid_trading_days_case_table)
        assert date(2024, 1, 2) in set(clean_df["date"].dt.date)
        assert date(2024, 1, 2) not in set(flagged_df["date"])

    def test_case_b_trading_day_missing_from_raw_expects_flagged_missing_on_trading_day(
        self, valid_trading_days_case_table, raw_df_all_cases
    ):
        _, flagged_df, _ = validate(raw_df_all_cases, valid_trading_days_case_table)
        row = flagged_df[flagged_df["date"] == date(2024, 1, 3)].iloc[0]
        assert row["issue_type"] == "missing_on_trading_day"

    def test_case_c_trading_day_present_with_nan_expects_flagged_empty_value_on_trading_day(
        self, valid_trading_days_case_table, raw_df_all_cases
    ):
        _, flagged_df, _ = validate(raw_df_all_cases, valid_trading_days_case_table)
        row = flagged_df[flagged_df["date"] == date(2024, 1, 4)].iloc[0]
        assert row["issue_type"] == "empty_value_on_trading_day"

    def test_case_d_non_trading_day_present_with_nan_expects_silently_dropped(
        self, valid_trading_days_case_table, raw_df_all_cases
    ):
        clean_df, flagged_df, _ = validate(raw_df_all_cases, valid_trading_days_case_table)
        assert date(2024, 1, 1) not in set(clean_df["date"].dt.date)
        assert date(2024, 1, 1) not in set(flagged_df["date"])

    def test_case_e_non_trading_day_with_value_expects_flagged_value_present_on_non_trading_day(
        self, valid_trading_days_case_table, raw_df_all_cases
    ):
        _, flagged_df, _ = validate(raw_df_all_cases, valid_trading_days_case_table)
        row = flagged_df[flagged_df["date"] == date(2024, 1, 6)].iloc[0]
        assert row["issue_type"] == "value_present_on_non_trading_day"

    def test_when_date_absent_from_both_raw_and_valid_days_expects_not_considered_at_all(
        self, valid_trading_days_case_table, raw_df_all_cases
    ):
        _, flagged_df, summary = validate(raw_df_all_cases, valid_trading_days_case_table)
        assert date(2024, 1, 5) not in set(flagged_df["date"])
        assert summary["flagged_total"] == len(flagged_df)

    def test_clean_df_expects_only_date_and_close_columns_sorted_by_date(
        self, valid_trading_days_case_table, raw_df_all_cases
    ):
        clean_df, _, _ = validate(raw_df_all_cases, valid_trading_days_case_table)
        assert list(clean_df.columns) == ["date", "close"]
        assert list(clean_df["date"]) == sorted(clean_df["date"])

    def test_flagged_df_expects_date_and_issue_type_columns(
        self, valid_trading_days_case_table, raw_df_all_cases
    ):
        _, flagged_df, _ = validate(raw_df_all_cases, valid_trading_days_case_table)
        assert list(flagged_df.columns) == ["date", "issue_type"]

    def test_summary_expects_correct_date_range_and_counts(
        self, valid_trading_days_case_table, raw_df_all_cases
    ):
        clean_df, flagged_df, summary = validate(raw_df_all_cases, valid_trading_days_case_table)
        assert summary["date_range"] == {"start": "2024-01-01", "end": "2024-01-06"}
        assert summary["valid_trading_days_expected"] == 3
        assert summary["clean_rows"] == len(clean_df) == 1
        assert summary["flagged_total"] == len(flagged_df) == 3

    def test_summary_flagged_counts_expects_matches_counter_of_flagged_df_issue_types(
        self, valid_trading_days_case_table, raw_df_all_cases
    ):
        _, flagged_df, summary = validate(raw_df_all_cases, valid_trading_days_case_table)
        assert summary["flagged_counts"] == dict(Counter(flagged_df["issue_type"]))

    def test_when_all_days_clean_expects_empty_flagged_df_and_zero_flagged_counts(self):
        valid_days = {date(2024, 2, 1), date(2024, 2, 2)}
        raw_df = pd.DataFrame(
            {
                "date": pd.to_datetime(["2024-02-01", "2024-02-02"]),
                "close": [10.0, 11.0],
            }
        )
        clean_df, flagged_df, summary = validate(raw_df, valid_days)
        assert len(clean_df) == 2
        assert len(flagged_df) == 0
        assert summary["flagged_total"] == 0
        assert summary["flagged_counts"] == {}
