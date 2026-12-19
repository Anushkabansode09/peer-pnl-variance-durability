# Peer P&L Variance Decomposition & Earnings Durability

Which line items drove each company's net income change from 2019 to 2025, and which company has the most durable margins?

Companies: Nike (NKE), Deckers (DECK), Crocs (CROX), Columbia (COLM), Under Armour (UAA).
Data: SEC EDGAR companyfacts JSON. Tools: Python, pandas.

## Answer

Deckers has the most durable margins of the five. Under Armour has the least.

| Company | Core margin, peak to 2025 (% of revenue) |
|---|---|
| Deckers | 23.6 to 23.1 |
| Crocs | 29.5 to 22.0 |
| Nike | 15.6 to 8.2 |
| Columbia | 13.8 to 6.3 |
| Under Armour | 9.1 to -0.7 |

Core margin = (revenue - COGS - SG&A) / revenue.

- Deckers ranked first in all 5 weighting scenarios of the durability score and in 99.9% of 10,000 random weightings.
- Under Armour ranked last in 77.9% of random weightings.
- Ranks 2 to 4 (Columbia, Crocs, Nike) are not separable. Do not read them as a ranking.
- This is a finding about earnings durability on 2019-2025 data, not investment advice.

## What drove each company

- **Deckers:** revenue growth was the largest effect in 5 of 6 yearly bridges. SG&A stayed at 32-36% of revenue. No impairments.
- **Columbia:** SG&A rose from 37.8% to 44.2% of revenue (2021-2025) while gross margin held near 49-52%. Net income fell four years running ($354M to $177M).
- **Crocs:** highest core margin in 2021-2024, but net income swings come from tax and impairments. In 2025 a $738.1M HEYDUDE impairment and a 211% tax rate turned a $950M profit into an $81M loss.
- **Nike:** SG&A up $3.1B on $1.9B more revenue between the years ended May 2021 and May 2026.
- **Under Armour:** negative core margin in 3 of 7 years. Latest year includes a $247M tax valuation allowance.

## Method

1. Pull annual line items from EDGAR companyfacts JSON. Multiple tags are tried per line item in priority order and the latest-filed value is kept.
2. Align fiscal years by majority of months: period end after June gets the same calendar year, otherwise the year before.
3. Standardize into one P&L per company-year (`pnl_standardized.csv`).
4. Build a year-over-year net income bridge in a fixed order: revenue growth, gross margin, SG&A leverage, impairment, interest, other items, tax. The bridge ties by construction, so the check is the residual "other items" (under 1% of revenue everywhere, maximum 0.8%).
5. Split tax into the effect of the profit change and the effect of rate changes or one-offs, only when both years' tax rates are between 0% and 60%.
6. Score durability on five metrics (average margin, latest margin, drop from peak, volatility, one-offs), each scaled 0-100 among the five firms, then test the ranking under 5 weighting scenarios and 10,000 random weightings.

## Files

| File | Contents |
|---|---|
| `raw/*.json` | EDGAR companyfacts downloads |
| `pnl_standardized.csv` | Standardized P&L, one row per company-year |
| `bridge2.csv`, `bridge3.csv` | Net income bridges |
| `durability_inputs.csv` | Inputs to the durability score |
| `commonsize.csv` | Line items as % of revenue |
| `cumulative_drivers.csv` | Cumulative driver totals |
| `tax_rates.csv` | Effective tax rate by company-year |
| `chart1_core_margin.png`, `chart2_driver_heatmap.png` | Charts |
| `step10_check.txt`, `step12_check.txt` | Check outputs |
| `data_quality_log.md` | Every adjustment, what was verified against filings, and what is still open |

## How to reproduce

Python 3.13 on Windows. Run from the project folder, in this order:

```
py download_data.py   # downloads raw/*.json from SEC EDGAR
py build_pnl_v2.py    # writes pnl_standardized.csv
py bridge.py          # writes commonsize.csv (also writes bridge.csv, superseded by bridge2.csv)
py bridge2.py         # writes bridge2.csv and durability_inputs.csv
py score.py           # durability score and weighting tests (printed)
py charts.py          # writes both charts and cumulative_drivers.csv
py step12.py          # writes bridge3.csv (tax split)
py step13.py          # writes tax_rates.csv
py sql_layer.py       # loads pnl_standardized.csv into a SQLite database (pnl.db) and runs the SQL queries
py dashboard_data.py  # writes the dashboard input tables into the dashboard folder
```

`pnl.db` is created when you run `sql_layer.py` and is not stored in the repo.

Exploration scripts, not needed to reproduce: `inventory.py`, `find_tags.py`, `check_charges.py`, and `build_pnl.py` (superseded by `build_pnl_v2.py`).

## Limitations

- Seven years and one cycle, including COVID. 2020 is not comparable across companies.
- Scores are relative among five firms. The weights are my choice and the metrics overlap.
- Under Armour changed its year-end from December to March in 2022, so its 2021 to 2022 bridge is not like-for-like.
- Charges reported inside SG&A are not captured in the one-offs metric, which slightly favors Deckers, Nike and Columbia.
- Fiscal-year labels: Nike's 2025 is the year ended May 2026. Deckers' and Under Armour's 2025 are the years ended March 2026.
- Some items are not yet verified against filings (see `data_quality_log.md`). Deckers' brand concentration risk is not measured.
- A forecast was dropped because seven data points are too few.
