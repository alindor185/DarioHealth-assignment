# DarioHealth Assignment — End-to-End AI-Assisted Data Product

An end-to-end data product built with Python and Streamlit, pulling data from a free public API,
processing it through an ETL pipeline, and presenting insights in an interactive dashboard.

## Project Structure

```
.
├── app.py                 # Streamlit application (UI / presentation layer)
├── etl.py                 # Main ETL / data processing entry point
├── requirements.txt        # Python dependencies
├── data/
│   ├── raw/                # Raw API extracts or cached raw data
│   └── processed/          # Processed analytical outputs
├── ai_transcript/          # Full AI conversation transcript
├── src/                    # Supporting modules (API client, transforms, utils)
└── tests/                  # Tests
```

## Setup

1. Create and activate a virtual environment:
   ```
   python -m venv .venv
   source .venv/bin/activate
   ```
2. Install dependencies:
   ```
   pip install -r requirements.txt
   ```
3. Run the ETL pipeline to fetch and process data:
   ```
   python etl.py
   ```
4. Launch the Streamlit app:
   ```
   streamlit run app.py
   ```

## Data Source

NASDAQ daily index data, spanning roughly the last 30 years.

## Notes

- Raw data is cached in `data/raw/` to avoid unnecessary API calls.
- Processed outputs consumed by the Streamlit app live in `data/processed/`.
- The full AI-assisted development conversation is archived in `ai_transcript/`.

## Background

I recently got into stock market investing, which got me wondering whether there are any well-known "Wall Street hacks" — recurring calendar-based behaviors an investor could actually benefit from. So I asked the AI, and it turns out there are several such claims.

This app sets out to prove or disprove a handful of these myths using 30 years of NASDAQ index data:

1. **Turn-of-the-month** — The last trading day of a month plus the first three of the next capture a disproportionate share of total market returns, compared with all other days.
2. **Pre-holiday drift** — The trading days immediately before a market closure show above-average returns.
3. **Sell in May / Halloween indicator** — The November–April half-year outperforms the May–October half-year.
4. **September effect** — September has the weakest average return of any calendar month, and is historically the only reliably negative one.
5. **January effect** — January shows unusually strong returns; documented in the 1970s and expected to have faded after publication.
6. **Santa Claus rally** — The last five trading days of December plus the first two of January show above-average returns.

### Results

| # | Claim | Verdict |
|---|-------|---------|
| 1 | Turn-of-the-month | **True** — roughly 2x the returns of other days. |
| 2 | Pre-holiday drift | **True** — the strongest effect observed, nearly 3x non-pre-holiday days. |
| 3 | Sell in May / Halloween indicator | **True**, but with only a small gap between the two halves. |
| 4 | September effect | **True** — September and February are the only two months with negative average returns over the last 30 years. |
| 5 | January effect | **False**. |
| 6 | Santa Claus rally | **True** — nearly 3.5x the return of the rest of the year. |

### Caveats

Looking back 30 years means the results can be skewed by a handful of outlier years. To account for this, the app includes a **per-year breakdown** chart, which makes it easy to spot recent trends and anomalies. A further improvement — out of scope given the time available — would be to weight recent years more heavily and normalize outliers.

