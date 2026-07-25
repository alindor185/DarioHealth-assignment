"""Client for FRED's public fredgraph.csv download endpoint (no API key required)."""

from __future__ import annotations

import requests

FREDGRAPH_URL = "https://fred.stlouisfed.org/graph/fredgraph.csv"


def fetch_nasdaq_csv(start_date: str, end_date: str | None = None) -> str:
    """Fetch raw NASDAQCOM daily observations as CSV text.

    start_date / end_date are 'YYYY-MM-DD' strings mapped to FRED's cosd/coed
    (chart observation start/end date) query params. end_date defaults to the
    latest available observation when omitted.
    """
    params = {"id": "NASDAQCOM", "cosd": start_date}
    if end_date:
        params["coed"] = end_date

    response = requests.get(FREDGRAPH_URL, params=params, timeout=30)
    response.raise_for_status()
    return response.text
