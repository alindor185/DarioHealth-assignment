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

| # | Claim | Verdict | Statistically significant? |
|---|-------|---------|-----------------------------|
| 1 | Turn-of-the-month | Direction confirmed — roughly 2x the mean return of other days. | No (t ≈ 1.05) |
| 2 | Pre-holiday drift | Direction confirmed — the largest gap observed, nearly 3x non-pre-holiday days. | No (t ≈ 1.08) |
| 3 | Sell in May / Halloween indicator | Direction confirmed, but the gap between the two halves is small. | No (t ≈ 0.33) |
| 4 | September effect | Direction confirmed — September and February are the only two months with negative average returns over the last 30 years. | No (t ≈ -1.48) |
| 5 | January effect | Not faded — January still outperforms the average of other months, contrary to the "priced away" expectation. | No (t ≈ 0.45) |
| 6 | Santa Claus rally | Direction confirmed — nearly 3.5x the return of the rest of the year. | No (t ≈ 1.09) |

Verdicts describe the *direction* of each gap (effect-group mean vs. baseline mean) as measured on this dataset — not statistical proof of an edge. Every gap above was checked with a Welch's t-test (effect group vs. baseline daily returns); **none clear the conventional |t| > 2 (p < 0.05) threshold**, so none of these can be called "true" anomalies in a rigorous sense — they're all statistically indistinguishable from noise at this sample size. Treat the table as "this direction is what the data leans toward," not "this edge is confirmed and tradeable."

### Caveats

- **No significance testing beyond the table above.** The per-tab charts in the app itself show raw mean returns and per-year breakdowns without p-values or confidence intervals — the significance check above was done separately and isn't currently surfaced in the UI. A future iteration should compute and display it per tab (or a bootstrap confidence interval) so a reader doesn't have to take the "True/False" framing on faith.
- **30 years means a handful of outlier years can move the average.** The app's **per-year breakdown** chart makes it easy to spot recent trends and anomalies. A further improvement — out of scope given the time available — would be to weight recent years more heavily and normalize outliers.
- **Multiple comparisons.** Six claims were tested; at conventional significance thresholds you'd expect some false positives by chance alone even if no real effect existed anywhere. This is another reason to read the verdicts above as exploratory, not confirmatory.

