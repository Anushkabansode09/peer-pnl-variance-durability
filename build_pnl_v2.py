import json
import pandas as pd

TICKERS = ["NKE", "DECK", "CROX", "COLM", "UAA"]
START_YEAR, END_YEAR = 2019, 2025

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

# Interest: (tag, sign). Result = "net interest cost", positive = a cost.
INTEREST = [
    ("InterestExpense", 1),
    ("InterestExpenseNonoperating", 1),
    ("InterestIncomeExpenseNet", -1),
    ("InterestIncomeExpenseNonoperatingNet", -1),
]

# Company-specific extra lines found in Step 4
IMPAIRMENT_TAG = {            # a cost: positive = reduces profit
    "CROX": "AssetImpairmentCharges",
    "COLM": "GoodwillAndIntangibleAssetImpairment",
    "UAA": "RestructuringCostsAndAssetImpairmentCharges",
}
OTHER_NONOP_TAG = {           # positive = adds to profit
    "UAA": "OtherNonoperatingIncomeExpense",
}
INTEREST_INCOME_TAG = {       # subtracted from interest cost
    "DECK": "InvestmentIncomeInterest",
}


def get_series(facts, tag_signs):
    """{period_end_date: value}: first tag with data wins; full-year 10-K values only;
    if reported more than once, keep the most recently filed."""
    out = {}
    for tag, sign in tag_signs:
        if tag not in facts:
            continue
        best = {}
        for x in facts[tag]["units"].get("USD", []):
            if x.get("form") not in ("10-K", "10-K/A") or "start" not in x:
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
    d = pd.Timestamp(end)
    return d.year if d.month > 6 else d.year - 1


rows = []
for t in TICKERS:
    facts = json.load(open(f"raw/{t}.json"))["facts"]["us-gaap"]
    data = {item: get_series(facts, [(tag, 1) for tag in tags]) for item, tags in FLOW.items()}
    data["interest"] = get_series(facts, INTEREST)
    data["impairment"] = get_series(facts, [(IMPAIRMENT_TAG[t], 1)]) if t in IMPAIRMENT_TAG else {}
    data["other_nonop"] = get_series(facts, [(OTHER_NONOP_TAG[t], 1)]) if t in OTHER_NONOP_TAG else {}
    data["int_income"] = get_series(facts, [(INTEREST_INCOME_TAG[t], 1)]) if t in INTEREST_INCOME_TAG else {}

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
        interest = interest - data["int_income"].get(end, 0)

        impairment = data["impairment"].get(end, 0)
        other_nonop = data["other_nonop"].get(end, 0)

        pretax = data["pretax"].get(end)
        pretax_note = "reported"
        if pretax is None:
            pretax, pretax_note = ni + tax, "derived"

        other_items = pretax - (rev - cogs - sga - impairment - interest + other_nonop)
        below_line = ni - (pretax - tax)

        note = "not like-for-like (3-month gap)" if (t == "UAA" and yr == 2022) else ""
        rows.append({
            "ticker": t, "year": yr, "fy_end": end,
            "revenue": rev, "cogs": cogs, "sga": sga, "impairment": impairment,
            "interest": interest, "other_nonop": other_nonop, "other_items": other_items,
            "pretax": pretax, "tax": tax, "below_line": below_line, "net_income": ni,
            "interest_note": interest_note, "pretax_note": pretax_note, "note": note,
        })

df = pd.DataFrame(rows).sort_values(["ticker", "year"])

dups = df[df.duplicated(["ticker", "year"], keep=False)]
if len(dups):
    print("!! Two fiscal years mapped to the same year:")
    print(dups[["ticker", "year", "fy_end"]].to_string(index=False))

df.to_csv("pnl_standardized.csv", index=False)

show = df.copy()
show["other_%rev"] = (show["other_items"] / show["revenue"] * 100).round(1)
show["flag"] = show["other_%rev"].abs().gt(1).map({True: "CHECK", False: ""})
for c in ["revenue", "impairment", "interest", "other_nonop", "other_items", "tax", "net_income"]:
    show[c] = (show[c] / 1e6).round(1)
cols = ["ticker", "year", "revenue", "impairment", "interest", "other_nonop",
        "other_items", "other_%rev", "flag", "tax", "net_income", "interest_note", "note"]
text = show[cols].to_string(index=False)
text += f"\n\nRows with other_items above 1% of revenue: {(show['flag'] == 'CHECK').sum()}"
print(text)
with open("pnl_check_v2.txt", "w") as f:
    f.write(text)
print("\nSaved pnl_standardized.csv and pnl_check_v2.txt")