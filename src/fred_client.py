"""Client for FRED's public fredgraph.csv download endpoint (no API key required)."""

from __future__ import annotations

import requests

FREDGRAPH_URL = "https://fred.stlouisfed.org/graph/fredgraph.csv"
EXPECTED_HEADER = "observation_date"


class FredFetchError(Exception):
    """Raised when FRED can't be reached, or responds with something unusable."""


def fetch_nasdaq_csv(start_date: str, end_date: str | None = None) -> str:
    """Fetch raw NASDAQCOM daily observations as CSV text.

    start_date / end_date are 'YYYY-MM-DD' strings mapped to FRED's cosd/coed
    (chart observation start/end date) query params. end_date defaults to the
    latest available observation when omitted.
    """
    params = {"id": "NASDAQCOM", "cosd": start_date}
    if end_date:
        params["coed"] = end_date

    try:
        response = requests.get(FREDGRAPH_URL, params=params, timeout=30)
        response.raise_for_status()
    except requests.exceptions.RequestException as e:
        raise FredFetchError(f"Could not reach FRED at {FREDGRAPH_URL}: {e}") from e

    text = response.text
    first_line = text.splitlines()[0] if text.strip() else ""
    if EXPECTED_HEADER not in first_line:
        raise FredFetchError(
            f"FRED returned a response that doesn't look like the expected CSV "
            f"(first 200 chars): {text[:200]!r}"
        )
    return text
