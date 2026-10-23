import os
import numpy as np
import pandas as pd

NAMES = {"COLM": "Columbia", "CROX": "Crocs", "DECK": "Deckers",
         "NKE": "Nike", "UAA": "Under Armour"}
DRIVERS = ["Revenue growth", "Gross margin", "SG&A leverage", "Impairment/restructuring",
           "Interest", "Other items", "Tax on profit change", "Tax rate / one-off"]

os.makedirs("dashboard", exist_ok=True)

# ---------- Table 1: one row per company-year ----------
df = pd.read_csv("pnl_standardized.csv").sort_values(["ticker", "year"]).reset_index(drop=True)
core = (df.revenue - df.cogs - df.sga) / df.revenue * 100


def flag(r):
    f = []
    if r.impairment / r.revenue >= 0.01:
        f.append("Impairment/restructuring over 1% of revenue")
    if r.tax / r.revenue <= -0.005:
        f.append("Large tax benefit")
    if r.pretax <= 0:
        f.append("Pre-tax loss")
    elif r.tax / r.pretax > 0.35:
        f.append("Tax rate above 35%")
    return "; ".join(f) if f else "None"


cy = pd.DataFrame({
    "company": df.ticker.map(NAMES),
    "year": df.year,
    "fiscal_year_end": df.fy_end,
    "revenue_musd": (df.revenue / 1e6).round(1),
    "net_income_musd": (df.net_income / 1e6).round(1),
    "core_margin_pct": core.round(1),
    "gross_margin_pct": ((df.revenue - df.cogs) / df.revenue * 100).round(1),
    "sga_pct": (df.sga / df.revenue * 100).round(1),
    "net_margin_pct": (df.net_income / df.revenue * 100).round(1),
    "impairment_musd": (df.impairment / 1e6).round(1),
    "tax_rate_pct": (df.tax / df.pretax * 100).where(df.pretax > 0).round(1),
    "rank_in_year": core.groupby(df.year).rank(ascending=False, method="min").astype(int),
    "flag": df.apply(flag, axis=1),
    "note": np.where((df.ticker == "UAA") & (df.year == 2022),
                     "Not like-for-like: 3-month gap after year-end change", ""),
})

# ---------- Table 2: bridge, one row per company-year-driver ----------
br = pd.read_csv("bridge3.csv")
parts = []
for _, r in br.iterrows():
    note = "Not like-for-like" if (r.ticker == "UAA" and r.year == 2022) else ""
    for order, d in enumerate(DRIVERS, start=1):
        parts.append({"company": NAMES[r.ticker], "year": int(r.year), "driver": d,
                      "driver_order": order, "effect_musd": round(r[d] / 1e6, 1),
                      "is_main_driver": "Main driver" if d == r.main_driver else "",
                      "note": note})
    parts.append({"company": NAMES[r.ticker], "year": int(r.year),
                  "driver": "NET CHANGE IN NET INCOME", "driver_order": 9,
                  "effect_musd": round(r.change_in_NI / 1e6, 1),
                  "is_main_driver": "", "note": note})
bridge = pd.DataFrame(parts)

# ---------- Table 3: durability scorecard (same method as score.py) ----------
d = pd.read_csv("durability_inputs.csv").set_index("ticker")
d["one_off_pct_rev"] = d["avg_charge_%rev"] + d["avg_tax_benefit_%rev"]
METRICS = {"Level": ("avg_core_%", True), "Current": ("latest_%", True),
           "Resilience": ("drop_from_peak_pp", True),
           "Stability": ("volatility_pp", False), "Quality": ("one_off_pct_rev", False)}
scores = pd.DataFrame(index=d.index)
for name, (col, higher) in METRICS.items():
    x = d[col]
    s = (x - x.min()) / (x.max() - x.min())
    scores[name] = (s if higher else 1 - s) * 100

w = np.array([25, 20, 20, 10, 25])
base = (scores.values * w / w.sum()).sum(axis=1)

rng = np.random.default_rng(42)
W = rng.dirichlet(np.ones(5), size=10000)
tot = W @ scores.values.T
rank = (-tot).argsort(axis=1).argsort(axis=1) + 1

sc = pd.DataFrame({
    "company": [NAMES[t] for t in d.index],
    "durability_score": base.round(0),
    "avg_core_margin_pct": d["avg_core_%"].values,
    "latest_core_margin_pct": d["latest_%"].values,
    "drop_from_peak_pp": d["drop_from_peak_pp"].values,
    "volatility_pp": d["volatility_pp"].values,
    "one_offs_pct_rev": d["one_off_pct_rev"].round(1).values,
    "pct_ranked_1st": ((rank == 1).mean(axis=0) * 100).round(1),
    "pct_ranked_last": ((rank == 5).mean(axis=0) * 100).round(1),
})

with pd.ExcelWriter("dashboard/dashboard_data.xlsx") as xw:
    cy.to_excel(xw, sheet_name="company_year", index=False)
    bridge.to_excel(xw, sheet_name="bridge", index=False)
    sc.to_excel(xw, sheet_name="scorecard", index=False)

print(sc.to_string(index=False))
print("\nFlagged company-years:")
print(cy[cy.flag != "None"][["company", "year", "flag"]].to_string(index=False))
print("\nRows (company_year, bridge, scorecard):", len(cy), len(bridge), len(sc))
print("Saved dashboard/dashboard_data.xlsx")