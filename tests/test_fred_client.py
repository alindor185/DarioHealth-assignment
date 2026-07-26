from unittest.mock import Mock, patch

import pytest
import requests

from src.fred_client import FredFetchError, fetch_nasdaq_csv


class TestFetchNasdaqCsv:
    @patch("src.fred_client.requests.get")
    def test_when_request_succeeds_expects_response_text_returned(self, mock_get):
        mock_get.return_value = Mock(text="observation_date,NASDAQCOM\n2024-01-02,15000.0\n")
        result = fetch_nasdaq_csv(start_date="2024-01-01")
        assert result == "observation_date,NASDAQCOM\n2024-01-02,15000.0\n"

    @patch("src.fred_client.requests.get")
    def test_when_offline_expects_fred_fetch_error_raised(self, mock_get):
        mock_get.side_effect = requests.exceptions.ConnectionError("no network")
        with pytest.raises(FredFetchError, match="Could not reach FRED"):
            fetch_nasdaq_csv(start_date="2024-01-01")

    @patch("src.fred_client.requests.get")
    def test_when_request_times_out_expects_fred_fetch_error_raised(self, mock_get):
        mock_get.side_effect = requests.exceptions.Timeout("timed out")
        with pytest.raises(FredFetchError, match="Could not reach FRED"):
            fetch_nasdaq_csv(start_date="2024-01-01")

    @patch("src.fred_client.requests.get")
    def test_when_response_is_non_2xx_expects_fred_fetch_error_raised(self, mock_get):
        response = Mock()
        response.raise_for_status.side_effect = requests.exceptions.HTTPError("500 Server Error")
        mock_get.return_value = response
        with pytest.raises(FredFetchError, match="Could not reach FRED"):
            fetch_nasdaq_csv(start_date="2024-01-01")

    @patch("src.fred_client.requests.get")
    def test_when_response_body_is_not_csv_expects_fred_fetch_error_raised(self, mock_get):
        mock_get.return_value = Mock(text="<html><body>Service Unavailable</body></html>")
        with pytest.raises(FredFetchError, match="doesn't look like the expected CSV"):
            fetch_nasdaq_csv(start_date="2024-01-01")

    @patch("src.fred_client.requests.get")
    def test_when_response_body_is_empty_expects_fred_fetch_error_raised(self, mock_get):
        mock_get.return_value = Mock(text="")
        with pytest.raises(FredFetchError, match="doesn't look like the expected CSV"):
            fetch_nasdaq_csv(start_date="2024-01-01")

    @patch("src.fred_client.requests.get")
    def test_when_end_date_given_expects_coed_param_included(self, mock_get):
        mock_get.return_value = Mock(text="observation_date,NASDAQCOM\n2024-01-02,15000.0\n")
        fetch_nasdaq_csv(start_date="2024-01-01", end_date="2024-01-31")
        _, kwargs = mock_get.call_args
        assert kwargs["params"]["coed"] == "2024-01-31"

    @patch("src.fred_client.requests.get")
    def test_when_end_date_omitted_expects_no_coed_param(self, mock_get):
        mock_get.return_value = Mock(text="observation_date,NASDAQCOM\n2024-01-02,15000.0\n")
        fetch_nasdaq_csv(start_date="2024-01-01")
        _, kwargs = mock_get.call_args
        assert "coed" not in kwargs["params"]
