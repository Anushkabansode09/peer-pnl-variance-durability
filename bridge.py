import pandas as pd

df = pd.read_csv("pnl_standardized.csv").sort_values(["ticker", "year"]).reset_index(drop=True)

# ---------- 1. Common-size: every line as % of revenue ----------
cs = pd.DataFrame({"ticker": df.ticker, "year": df.year})
cs["gross_margin"] = (df.revenue - df.cogs) / df.revenue * 100
cs["sga_%"] = df.sga / df.revenue * 100
cs["core_op_margin"] = (df.revenue - df.cogs - df.sga) / df.revenue * 100
cs["impair_%"] = df.impairment / df.revenue * 100
cs["net_margin"] = df.net_income / df.revenue * 100
cs["eff_tax_rate"] = (df.tax / df.pretax * 100).where(df.pretax > 0)
cs = cs.round(1)
cs.to_csv("commonsize.csv", index=False)

# ---------- 2. Margin bridge ----------
DRIVERS = ["Revenue growth", "Gross margin", "SG&A leverage",
           "Impairment/restructuring", "Interest", "Other items", "Tax"]
rows = []
for t, g in df.groupby("ticker"):
    g = g.sort_values("year").reset_index(drop=True)
    for i in range(1, len(g)):
        p, c = g.iloc[i - 1], g.iloc[i]
        if c.year - p.year != 1:
            continue
        cogs_c, cogs_p = c.cogs / c.revenue, p.cogs / p.revenue
        sga_c, sga_p = c.sga / c.revenue, p.sga / p.revenue
        op_margin_prior = 1 - cogs_p - sga_p

        eff = {
            "Revenue growth": (c.revenue - p.revenue) * op_margin_prior,
            "Gross margin": -(cogs_c - cogs_p) * c.revenue,
            "SG&A leverage": -(sga_c - sga_p) * c.revenue,
            "Impairment/restructuring": -(c.impairment - p.impairment),
            "Interest": -(c.interest - p.interest),
            "Other items": (c.other_nonop - p.other_nonop)
                           + (c.other_items - p.other_items)
                           + (c.below_line - p.below_line),
            "Tax": -(c.tax - p.tax),
        }
        actual = c.net_income - p.net_income
        error = sum(eff.values()) - actual
        gross_move = sum(abs(v) for v in eff.values())
        main = max(eff, key=lambda k: abs(eff[k]))

        row = {"ticker": t, "year": int(c.year), "change_in_NI": actual}
        row.update(eff)
        row.update({"error_$": error, "main_driver": main,
                    "share_of_movement_%": abs(eff[main]) / gross_move * 100,
                    "note": "not like-for-like" if (t == "UAA" and c.year == 2022) else ""})
        rows.append(row)

br = pd.DataFrame(rows)
br.to_csv("bridge.csv", index=False)

show = br.copy()
for c in ["change_in_NI"] + DRIVERS:
    show[c] = (show[c] / 1e6).round(1)
show["share_of_movement_%"] = show["share_of_movement_%"].round(0)
show["error_$"] = show["error_$"].round(2)

text = "=== COMMON-SIZE (% of revenue) ===\n" + cs.to_string(index=False)
text += "\n\n=== MARGIN BRIDGE ($ millions) ===\n" + show.to_string(index=False)
text += f"\n\nLargest bridge error in dollars: {br['error_$'].abs().max():.4f}"
print(text)
with open("step6_check.txt", "w") as f:
    f.write(text)
print("\nSaved step6_check.txt, commonsize.csv, bridge.csv")