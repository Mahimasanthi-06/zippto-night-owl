# Zippto Night Owl — Data Analyst Round 2

A reproducible analysis and Streamlit dashboard answering all 12 required business questions.

## Run locally
```bash
pip install -r requirements.txt
python analysis.py
streamlit run app.py
```

`analysis.py` reads the supplied files from `data/`, normalizes mixed UTC/IST timestamps, standardizes city names, removes duplicate order IDs (preferring the app-local row), excludes test orders, links refunds to their original orders, computes the 12 answers and writes outputs to `outputs/`.

## Important definitions
- Night: 00:00–03:59 IST.
- Since launch: 28 September 2026 onward.
- Contribution margin: 22% × (GMV − discount) + delivery fee − rider cost − ₹7 packaging − night store costs.
- Night store costs include all night-enabled store-nights in the analysis period, even if a store had zero orders.
- Experiment frequency denominator: all assigned users, including zero-order users.

## Files
- `analysis.py`: complete reproducible cleaning and analysis.
- `app.py`: interactive Streamlit dashboard.
- `outputs/answer_table.csv`: all 12 answers and query logic.
- `outputs/experiment_stats.json`: significance test and bootstrap confidence intervals.
- `CFO_memo.md`: one-page decision memo.
- `data/`: original source data files.

## Deploy publicly
Push this folder to a public GitHub repository. In Streamlit Community Cloud, create an app from that repository and set the main file path to `app.py`. The app expects `outputs/` to be committed; run `python analysis.py` before pushing if you regenerate the analysis.
