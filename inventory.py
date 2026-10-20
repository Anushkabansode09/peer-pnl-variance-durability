import json, os
import pandas as pd

TICKERS = ["NKE", "DECK", "CROX", "COLM", "UAA"]

# Each line item and the different names companies might use for it
CANDIDATES = {
    "revenue": ["Revenues", "RevenueFromContractWithCustomerExcludingAssessedTax", "SalesRevenueNet"],
    "cogs": ["CostOfGoodsAndServicesSold", "CostOfRevenue", "CostOfGoodsSold"],
    "sga": ["SellingGeneralAndAdministrativeExpense", "OperatingExpenses", "CostsAndExpenses"],
    "interest": ["InterestExpense", "InterestExpenseNonoperating",
                 "InterestIncomeExpenseNet", "InterestIncomeExpenseNonoperatingNet"],
    "pretax": ["IncomeLossFromContinuingOperationsBeforeIncomeTaxesExtraordinaryItemsNoncontrollingInterest",
               "IncomeLossFromContinuingOperationsBeforeIncomeTaxesMinorityInterestAndIncomeLossFromEquityMethodInvestments"],
    "tax": ["IncomeTaxExpenseBenefit"],
    "net_income": ["NetIncomeLoss", "ProfitLoss"],
    "assets": ["Assets"],
    "equity": ["StockholdersEquity"],
    "debt": ["LongTermDebt", "LongTermDebtNoncurrent"],
}

rows = []
for t in TICKERS:
    path = f"raw/{t}.json"
    if not os.path.exists(path):
        print(t, "file missing")
        continue
    facts = json.load(open(path))["facts"].get("us-gaap", {})
    for item, tags in CANDIDATES.items():
        for tag in tags:
            if tag not in facts:
                continue
            ends = set()
            for x in facts[tag]["units"].get("USD", []):
                if x.get("form") not in ("10-K", "10-K/A") or x.get("fp") != "FY":
                    continue
                if "start" in x:  # keep only full-year periods
                    days = (pd.to_datetime(x["end"]) - pd.to_datetime(x["start"])).days
                    if not 350 <= days <= 380:
                        continue
                ends.add(x["end"])
            if ends:
                rows.append({"ticker": t, "item": item, "tag": tag[:45],
                             "years": len(ends), "first": min(ends), "last": max(ends)})

inv = pd.DataFrame(rows).sort_values(["ticker", "item", "tag"])
text = inv.to_string(index=False)
print(text)
with open("inventory.txt", "w") as f:
    f.write(text)
print("\nSaved to inventory.txt")