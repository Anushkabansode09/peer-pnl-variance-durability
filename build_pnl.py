import json
import pandas as pd

TICKERS = ["NKE", "DECK", "CROX", "COLM", "UAA"]
START_YEAR, END_YEAR = 2019, 2025

# For each line item: tag names in priority order (first one that has data wins)
FLOW = {
    "revenue": ["RevenueFromContractWithCustomerExcludingAssessedTax", "Revenues", "SalesRevenueNet"],
    "cogs": ["CostOfGoodsAndServicesSold", "CostOfGoodsSold", "CostOfRevenue"],
    "sga": ["SellingGeneralAndAdministrativeExpense"],
    "pretax": [
        "IncomeLossFromContinuingOperationsBeforeIncomeTaxesExtraordinaryItemsNoncontrollingInterest",
        "IncomeLossFromContinuingOperationsBeforeIncomeTaxesMinorityInterestAndIncomeLossFromEquityMethodInvestments",
    ],
    "tax": ["IncomeTaxExpenseBenefit"],
    "net_income": ["NetIncomeLoss", "ProfitLoss"],
}

# Interest: (tag, sign). We want "net interest cost" where positive = a cost.
# Gross expense tags keep their sign; net income/expense tags are flipped.
INTEREST = [
    ("InterestExpense", 1),
    ("InterestExpenseNonoperating", 1),
    ("InterestIncomeExpenseNet", -1),
    ("InterestIncomeExpenseNonoperatingNet", -1),
]


def get_series(facts, tag_signs):
    """Return {period_end_date: value} using the first tag that has data for that date.
    Only full-year values from 10-K filings. If a value was reported more than once,
    keep the most recently filed one."""
    out = {}
    for tag, sign in tag_signs:
        if tag not in facts:
            continue
        best = {}
        for x in facts[tag]["units"].get("USD", []):
            if x.get("form") not in ("10-K", "10-K/A"):
                continue
            if "start" not in x:
                continue
            days = (pd.to_datetime(x["end"]) - pd.to_datetime(x["start"])).days
            if not 350 <= days <= 380:
                continue
            end = x["end"]
            if end not in best or x["filed"] > best[end]["filed"]:
                best[end] = x
        for end, x in best.items():
            if end not in out:
                out[end] = x["val"] * sign
    return out


def analysis_year(end):
    # label the year by the calendar year that holds most of its months
    d = pd.Timestamp(end)
    return d.year if d.month > 6 else d.year - 1


rows = []
for t in TICKERS:
    facts = json.load(open(f"raw/{t}.json"))["facts"]["us-gaap"]
    data = {item: get_series(facts, [(tag, 1) for tag in tags]) for item, tags in FLOW.items()}
    data["interest"] = get_series(facts, INTEREST)

    for end in sorted(data["revenue"]):
        yr = analysis_year(end)
        if not START_YEAR <= yr <= END_YEAR:
            continue
        rev = data["revenue"].get(end)
        cogs = data["cogs"].get(end)
        sga = data["sga"].get(end)
        tax = data["tax"].get(end)
        ni = data["net_income"].get(end)
        if None in (rev, cogs, sga, tax, ni):
            print(f"!! {t} {end}: missing a core line, skipped")
            continue

        interest = data["interest"].get(end)
        interest_note = "ok"
        if interest is None:
            interest, interest_note = 0, "missing->0"

        pretax = data["pretax"].get(end)
        pretax_note = "reported"
        if pretax is None:
            pretax, pretax_note = ni + tax, "derived"

        other_items = pretax - (rev - cogs - sga - interest)  # leftover, + adds to profit
        below_line = ni - (pretax - tax)                      # discontinued ops, minority interest

        rows.append({
            "ticker": t, "year": yr, "fy_end": end,
            "revenue": rev, "cogs": cogs, "sga": sga, "interest": interest,
            "other_items": other_items, "pretax": pretax, "tax": tax,
            "below_line": below_line, "net_income": ni,
            "interest_note": interest_note, "pretax_note": pretax_note,
        })

df = pd.DataFrame(rows).sort_values(["ticker", "year"])

dups = df[df.duplicated(["ticker", "year"], keep=False)]
if len(dups):
    print("!! Two fiscal years mapped to the same year:")
    print(dups[["ticker", "year", "fy_end"]].to_string(index=False))

df.to_csv("pnl_standardized.csv", index=False)

show = df.copy()
show["other_%rev"] = (show["other_items"] / show["revenue"] * 100).round(1)
for c in ["revenue", "cogs", "sga", "interest", "other_items", "tax", "below_line", "net_income"]:
    show[c] = (show[c] / 1e6).round(1)
cols = ["ticker", "year", "fy_end", "revenue", "cogs", "sga", "interest",
        "other_items", "other_%rev", "tax", "below_line", "net_income",
        "interest_note", "pretax_note"]
text = show[cols].to_string(index=False)
print(text)
with open("pnl_check.txt", "w") as f:
    f.write(text)
print("\nSaved pnl_standardized.csv and pnl_check.txt")