from datetime import date

import pandas as pd
import pytest


@pytest.fixture
def valid_trading_days_case_table():
    return {date(2024, 1, 2), date(2024, 1, 3), date(2024, 1, 4)}


@pytest.fixture
def raw_df_all_cases():
    """One row per validate() case A-E, against valid_trading_days_case_table.

    2024-01-02: case A (valid trading day, has value)
    2024-01-03: case B (valid trading day, absent from raw entirely -- intentionally not a row here)
    2024-01-04: case C (valid trading day, present with no value)
    2024-01-01: case D (not a trading day, present with no value -- silently dropped)
    2024-01-06: case E (not a trading day, has a value)
    """
    return pd.DataFrame(
        {
            "date": pd.to_datetime(["2024-01-02", "2024-01-04", "2024-01-01", "2024-01-06"]),
            "close": [100.0, float("nan"), float("nan"), 50.0],
        }
    )
