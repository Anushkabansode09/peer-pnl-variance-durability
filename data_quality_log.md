# Data Quality Log

Project: Peer P&L Variance Decomposition & Earnings Durability Analysis
Companies: Nike (NKE), Deckers (DECK), Crocs (CROX), Columbia (COLM), Under Armour (UAA)
Source: SEC EDGAR companyfacts JSON. Analysis years 2019-2025 (fiscal-year labels, see section 1).

Status key: VERIFIED = checked against a filing or company release. DERIVED = my calculation from the data. OPEN = not yet verified, do not state as fact.

## 1. Fiscal-year alignment

| Rule | Detail |
|---|---|
| Label rule | Period end month > 6 -> same calendar year; otherwise year - 1 |
| NKE | FY ends May. Label 2025 = year ended 2026-05-31 |
| DECK | FY ends March. Label 2025 = year ended 2026-03-31 |
| UAA | FY ends March from 2022 label onward. Label 2025 = year ended 2026-03-31 |
| COLM, CROX | FY ends December |

Known comparability limits:
- UAA changed year-end from December to March. Its 2022 row ends 2023-03-31 while 2021 ends 2021-12-31 (3-month gap). The 2021->2022 bridge is NOT like-for-like and is flagged "not like-for-like" in the output. Do not draw conclusions from it.
- Nike's 2019 label (year ended May 2020) includes COVID. Do not compare 2020 across companies.

## 2. Tag handling

| Item | Treatment |
|---|---|
| Tag choice | Multiple XBRL tags tried per line item in priority order; most recently filed value kept |
| Interest | Converted to "net interest cost" (positive = cost, negative = net income) |
| DECK interest 2019-2021 | Interest expense missing -> set to 0 (immaterial). Interest income (InvestmentIncomeInterest) netted against interest, so the column is small negative numbers, not zero |
| DECK pretax | DERIVED (not reported) in all years. Other companies use reported pretax |
| Extra lines added | CROX: AssetImpairmentCharges. COLM: GoodwillAndIntangibleAssetImpairment. UAA: RestructuringCostsAndAssetImpairmentCharges and OtherNonoperatingIncomeExpense |
| Residual "other_items" | Under 1% of revenue in every company-year (max 0.8%) |

## 3. Bridge method

Fixed order: Revenue growth = change in revenue x prior-year core margin. Gross margin = -change in (COGS / revenue) x current revenue. SG&A leverage = same for SG&A. Impairment = -change. Interest = -change. Other items = change in (other_nonop + other_items + below_line). Tax = -change.

- The bridge ties by construction (largest error $0.0000). A zero error is NOT evidence the decomposition is right. The real test is the size of the residual "other_items".
- Main driver = largest effect in the same direction as the net income change. Report $ and % of change. Over 100% means other effects offset it.
- Tax split into "tax on profit change" (prior rate x change in pretax) and "rate / one-off". Split only when both years' effective tax rates are between 0% and 60%. Otherwise lumped into "rate / one-off".
- Result (DERIVED): CROX 2023 is the only split Crocs year. All six UAA years are lumped. All COLM, DECK and NKE years are split.
- Consequence: the "Tax rate / one-off" column is not comparable across companies. For UAA and most CROX years it holds all tax effects. Compare the sum of both tax columns.
- Gross movement = sum of |yearly effect| as % of average revenue. A one-year charge counts twice (hit and rebound).

## 4. Effective tax rates (DERIVED, tax / pretax, %)

| | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 |
|---|---|---|---|---|---|---|---|
| COLM | 18.5 | 22.6 | 21.6 | 21.6 | 22.9 | 25.1 | 22.8 |
| CROX | -0.1 | -51.2 | -9.3 | 24.8 | 9.6 | -4.3 | 211.3 |
| DECK | 19.0 | 23.7 | 20.0 | 22.4 | 22.4 | 22.3 | 22.8 |
| NKE | 12.1 | 14.0 | 9.1 | 18.2 | 14.9 | 17.1 | 20.3 |
| UAA | 33.4 | n/m | 7.9 | -40.6 | 11.4 | n/m | n/m |

n/m = pretax loss, rate not meaningful. Saved in tax_rates.csv.

## 5. Verified against filings

| Item | Finding | Status |
|---|---|---|
| CROX 2025 impairment | $738.1M, mainly partial impairment of the HEYDUDE indefinite-lived trademark (about $430M) and HEYDUDE goodwill ($307M), booked in the quarter ended June 30, 2025 | VERIFIED |
| CROX 2025 tax | $154.2M tax on $73.0M pretax (211.3%). Cause: the HEYDUDE impairments are not tax deductible | VERIFIED |
| CROX 2025 reconciliation | 4,040.6 - 1,683.6 - 1,469.4 - 738.1 = 149.5 = reported operating income | VERIFIED |
| CROX 2024 tax benefit | Largely one-off: $141.2M release of uncertain tax positions (2020 and 2021 IP transactions) plus a $123.2M deferred tax asset change, each with a matching tax benefit | VERIFIED |
| UAA FY2026 (label 2025) tax | $294.8M tax charge on a pretax loss. $247M is a valuation allowance against U.S. federal deferred tax assets. Net loss $495.6M | VERIFIED |
| UAA 2020 other_nonop | +$168M is mostly a $182M gain on the MyFitnessPal sale. Treat as a one-off | VERIFIED |
| UAA 2019 below_line | -$47.7M is the impairment of the equity investment in its Japanese licensee | VERIFIED |
| COLM impairments | Charges in 2020 ($17.5M, prAna trademark), 2022, 2023, 2025 ($29M, prAna and Mountain Hardwear) = 4 of 7 years. None in 2019 or 2021 | VERIFIED (2020, 2021, 2025, 2019); 2022-2023 amounts from data |

## 6. Corrections made to earlier statements

- COLM "write-downs in 5 of 7 years" was wrong. Correct count is 4 of 7. The 2019 "store-asset charge in SG&A" had no support in the filings I checked. Removed.
- DECK vs CROX core margin: DECK led in 2019-2020 and 2025; CROX led 2021-2024. The earlier claim that DECK passes CROX "only in 2025" was wrong.
- DECK SG&A is 32.3-35.9% of revenue, not "flat ~34%".
- DECK gross movement is not "near zero": revenue growth 17.5 and gross margin 14.0 are large. Only impairment is zero.
- CROX 2021 tax effect (-$44.0M) is the change in tax, which worsened as the 2020 benefit shrank. The tax benefit still flatters the level of 2021 profit. Do not mix the two ideas.

## 7. Open items (do not state as fact in the memo)

- COLM: 10-K note says indefinite-lived intangible impairments are included in SG&A. Our data (2020 pretax ties with a separate $17.5M deduction) treats them as a separate line. Confirm on the income statement.
- UAA FY2026 tax: $247M explained by the valuation allowance. About $48M of the $294.8M is not traced.
- UAA other_nonop: -$51M (2021) and +$32M (2023) not explained.
- COLM other_items appears to be net licensing income (2020: $14.1M). Not confirmed.
- CROX 2020 and 2021 tax benefit causes not verified.
- NKE $443M restructuring in the year ended May 2025 (label 2024), assumed inside SG&A. Not verified.
- DECK brand-concentration risk and CROX 2022 HEYDUDE acquisition effect: general knowledge, check the 10-Ks.
- NKE, DECK and UAA FY2026 figures come from EDGAR files and were not independently re-checked, except the UAA tax items above.
