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

## Architecture

`etl.py` runs a straight extract → transform → load pipeline, orchestrating the modules in `src/`:

1. **Extract** (`src/fred_client.py`) — pulls `NASDAQCOM` from FRED's keyless `fredgraph.csv` endpoint. The raw CSV is cached to `data/raw/nasdaqcom_<date>.csv`; a rerun on the same day reuses that file instead of re-fetching. If the live fetch fails (offline, FRED down, bad response), `etl.py` falls back to the most recently cached raw file instead of crashing, and only raises if no cache exists at all — any days that fallback can't cover simply show up as flagged `missing_on_trading_day` rows later.
2. **Transform** (`src/calendar_validation.py`, `src/features.py`) — cross-checks FRED's observations against the actual NASDAQ trading calendar (`pandas_market_calendars`), splitting them into a clean series and a flagged set (missing days, empty values, values on non-trading days). The clean series is then enriched with the seasonal feature columns (turn-of-month, pre-holiday, half-year period, Santa Claus window) that every claim in the app is built from.
3. **Load** — writes `data/processed/nasdaq_daily.csv` (clean + enriched), `nasdaq_flagged_dates.csv`, and `nasdaq_validation_summary.json`.
4. **Analytics + presentation** (`src/insights.py`, `app.py`) — `insights.py` holds the two shared aggregations (group means, per-year excess return vs. baseline) that `app.py` renders as metrics and charts, one tab per claim.

## Assumptions

- `NASDAQCOM` (FRED's NASDAQ Composite index series) is used as "the NASDAQ index" — not a total-return series, so dividends aren't reflected in daily returns.
- The NASDAQ market calendar (`pandas_market_calendars`) is treated as ground truth for which dates should have trading activity; FRED's own data is validated against it, not the other way around.
- Each of the six calendar effects is defined by a fixed rule (e.g. "last trading day of month + first three of next") rather than fit to the data, so the effect windows are the same every year.
- 30 years of lookback is a fixed, hardcoded window (`LOOKBACK_YEARS` in `etl.py`), not a configurable parameter.

## AI Usage

This project was built collaboratively with an AI assistant; full unedited transcripts are in `ai_transcript/`. Topic selection (`chat_transcript.txt`) was done in the Claude Desktop app; all code planning and generation was done with Claude Code, mostly in plan mode with edits accepted manually where needed.

- `chat_transcript.txt` — topic selection and choosing a free public API.
- `etl_planning_and_impl.txt` — designing and implementing the extract/validate/feature pipeline.
- `streamlit_planning_and_impl.txt` — designing and implementing the dashboard.
- `test_generation.txt` — generating the unit test suite.
- `add_additional_graph_for_better_insights.txt` — adding the per-year breakdown chart.

The AI proposed the data source, pipeline design, and code; I reviewed, tested, and directed each step (e.g. the calendar-validation case table and the per-year truncation logic came out of iterating on edge cases together). The statistical read of the results — that none of the six claims clear a significance threshold — was a deliberate check I asked for after seeing the raw gaps, to avoid overstating what the data shows.

The finished project was also reviewed jointly by me and Claude Code's review agent, prompted with the assignment's own requirements (extraction, transformation, data quality, analytics, Streamlit app, documentation) as the review criteria; that pass is what surfaced the API error handling and this README's Architecture/Assumptions/AI Usage sections as gaps, which were then addressed.

The test suite (`tests/`) was written by Claude largely on autopilot, given a brief and left to work with little interference beyond a correctness check of the resulting logic. In my experience Claude tends to overkill test coverage rather than underdo it, which for a suite like this is a safe direction to err in.

## Setup

1. Create and activate a virtual environment:
   ```
   python3 -m venv .venv
   source .venv/bin/activate
   ```
2. Install dependencies:
   ```
   pip install -r requirements.txt
   ```
3. Run the ETL pipeline to fetch and process data:
   ```
   python3 etl.py
   ```
4. Launch the Streamlit app:
   ```
   streamlit run app.py
   ```

## Data Source

NASDAQ daily index data, spanning roughly the last 30 years.

## Notes

- Raw data is cached in `data/raw/` to avoid unnecessary API calls, and doubles as an offline fallback if FRED is unreachable (see Architecture above).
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

