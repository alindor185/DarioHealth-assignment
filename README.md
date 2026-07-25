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

TBD — free public API to be selected.

## Notes

- Raw data is cached in `data/raw/` to avoid unnecessary API calls.
- Processed outputs consumed by the Streamlit app live in `data/processed/`.
- The full AI-assisted development conversation is archived in `ai_transcript/`.
