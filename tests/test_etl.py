from datetime import date
from unittest.mock import patch

import pytest

import etl
from src.fred_client import FredFetchError


class _FixedDate(date):
    @classmethod
    def today(cls):
        return date(2024, 1, 15)


@pytest.fixture(autouse=True)
def _fixed_today(monkeypatch):
    monkeypatch.setattr(etl, "date", _FixedDate)


@pytest.fixture
def raw_dir(tmp_path, monkeypatch):
    d = tmp_path / "raw"
    monkeypatch.setattr(etl, "RAW_DIR", d)
    return d


class TestLatestCachedRawFile:
    def test_when_no_files_expects_none(self, raw_dir):
        assert etl._latest_cached_raw_file() is None

    def test_when_multiple_files_expects_most_recent_by_name(self, raw_dir):
        raw_dir.mkdir(parents=True)
        (raw_dir / "nasdaqcom_2024-01-01.csv").write_text("old")
        (raw_dir / "nasdaqcom_2024-01-10.csv").write_text("newer")
        (raw_dir / "nasdaqcom_2023-12-25.csv").write_text("oldest")
        assert etl._latest_cached_raw_file().name == "nasdaqcom_2024-01-10.csv"

    def test_ignores_unrelated_files(self, raw_dir):
        raw_dir.mkdir(parents=True)
        (raw_dir / "nasdaqcom_2024-01-01.csv").write_text("data")
        (raw_dir / "readme.txt").write_text("not raw data")
        assert etl._latest_cached_raw_file().name == "nasdaqcom_2024-01-01.csv"


class TestExtract:
    def test_when_todays_cache_exists_expects_used_without_fetching(self, raw_dir):
        raw_dir.mkdir(parents=True)
        (raw_dir / "nasdaqcom_2024-01-15.csv").write_text("today's cached data")
        with patch("etl.fetch_nasdaq_csv") as mock_fetch:
            raw_csv_text, start_date, end_date = etl.extract()
        mock_fetch.assert_not_called()
        assert raw_csv_text == "today's cached data"
        assert end_date == "2024-01-15"
        assert start_date == "1994-01-15"

    def test_when_no_cache_and_fetch_succeeds_expects_fetched_and_written(self, raw_dir):
        with patch("etl.fetch_nasdaq_csv", return_value="fresh data") as mock_fetch:
            raw_csv_text, _, _ = etl.extract()
        mock_fetch.assert_called_once_with(start_date="1994-01-15")
        assert raw_csv_text == "fresh data"
        assert (raw_dir / "nasdaqcom_2024-01-15.csv").read_text() == "fresh data"

    def test_when_fetch_fails_and_older_cache_exists_expects_fallback_used(self, raw_dir):
        raw_dir.mkdir(parents=True)
        (raw_dir / "nasdaqcom_2024-01-10.csv").write_text("stale but real data")
        with patch("etl.fetch_nasdaq_csv", side_effect=FredFetchError("offline")):
            raw_csv_text, start_date, end_date = etl.extract()
        assert raw_csv_text == "stale but real data"
        assert start_date == "1994-01-15"
        assert end_date == "2024-01-15"

    def test_when_fetch_fails_and_no_cache_at_all_expects_runtime_error(self, raw_dir):
        with patch("etl.fetch_nasdaq_csv", side_effect=FredFetchError("offline")):
            with pytest.raises(RuntimeError, match="No previously cached raw data"):
                etl.extract()

    def test_when_fetch_fails_expects_no_file_written_for_today(self, raw_dir):
        raw_dir.mkdir(parents=True)
        (raw_dir / "nasdaqcom_2024-01-10.csv").write_text("stale but real data")
        with patch("etl.fetch_nasdaq_csv", side_effect=FredFetchError("offline")):
            etl.extract()
        assert not (raw_dir / "nasdaqcom_2024-01-15.csv").exists()
