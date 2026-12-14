# PromoPilot

Retail Promotion Intelligence & Revenue Optimization

## Overview
PromoPilot analyzes retail transactions, customer behavior,
and promotional campaigns to support data-driven pricing
and business decisions.

## Technology
- Python, Pandas, NumPy
- PostgreSQL, SQL
- Scikit-learn, Statsmodels
- Streamlit, Plotly
- Operations Research and Optimization

## Dataset
dunnhumby - The Complete Journey

## Development Roadmap
- [ ] Data ingestion and cleaning
- [ ] SQL analytics and database modeling
- [ ] Customer segmentation
- [ ] Promotion effectiveness analysis
- [ ] Demand forecasting
- [ ] Revenue optimization
- [ ] Interactive analytics dashboard

## Status
Phase 1: Data exploration and validation

## Reproduce Phase 1

Use Python 3.13 and place the eight original Complete Journey CSVs in
`data/raw/archive/`. Keep raw data local. From the repository root run

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m pytest -q
.venv/bin/python -m src.explore
```

Open the [quality report and charts](reports/quality.md). The loader normalizes
headers to lowercase and preserves display and mailer codes as strings.
The promotion file must be sorted by product ID. Each batch carries its last
product forward so duplicate checks include matches across batch boundaries.

A receipt with two products worth $3 and $5 contributes two lines, one basket
and $8 in retailer receipts. Counting rows would double the visit count.
The analysis counts distinct basket IDs per household across the full study,
without adjusting for how long each household was active.
