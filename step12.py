import pandas as pd

df = pd.read_csv("pnl_standardized.csv").sort_values(["ticker", "year"]).reset_index(drop=True)

DRIVERS = ["Revenue growth", "Gross margin", "SG&A leverage", "Impairment/restructuring",
           "Interest", "Other items", "Tax on profit change", "Tax rate / one-off"]
rows = []
for t, g in df.groupby("ticker"):
    g = g.sort_values("year").reset_index(drop=True)
    for i in range(1, len(g)):
        p, c = g.iloc[i - 1], g.iloc[i]
        if c.year - p.year != 1:
            continue
        cogs_c, cogs_p = c.cogs / c.revenue, p.cogs / p.revenue
        sga_c, sga_p = c.sga / c.revenue, p.sga / p.revenue

        # split the tax change when both tax rates are normal (0% to 60%)
        rate_p = p.tax / p.pretax if p.pretax > 0 else None
        rate_c = c.tax / c.pretax if c.pretax > 0 else None
        normal = (rate_p is not None and rate_c is not None
                  and 0 <= rate_p <= 0.6 and 0 <= rate_c <= 0.6)
        if normal:
            tax_profit = -(c.pretax - p.pretax) * rate_p
            tax_rate = -c.pretax * (rate_c - rate_p)
        else:
            tax_profit, tax_rate = 0.0, -(c.tax - p.tax)

        eff = {
            "Revenue growth": (c.revenue - p.revenue) * (1 - cogs_p - sga_p),
            "Gross margin": -(cogs_c - cogs_p) * c.revenue,
            "SG&A leverage": -(sga_c - sga_p) * c.revenue,
            "Impairment/restructuring": -(c.impairment - p.impairment),
            "Interest": -(c.interest - p.interest),
            "Other items": (c.other_nonop - p.other_nonop)
                           + (c.other_items - p.other_items)
                           + (c.below_line - p.below_line),
            "Tax on profit change": tax_profit,
            "Tax rate / one-off": tax_rate,
        }
        actual = c.net_income - p.net_income
        error = sum(eff.values()) - actual
        same_way = {k: v for k, v in eff.items() if v * actual > 0}
        main = max(same_way, key=lambda k: abs(same_way[k])) if same_way else "none"
        pct = eff[main] / actual * 100 if main != "none" else 0

        row = {"ticker": t, "year": int(c.year), "change_in_NI": actual}
        row.update(eff)
        row.update({"error_$": error, "main_driver": main, "main_$": eff.get(main, 0),
                    "main_%_of_change": pct,
                    "tax_split": "split" if normal else "lumped",
                    "note": "not like-for-like" if (t == "UAA" and c.year == 2022) else ""})
        rows.append(row)

br = pd.DataFrame(rows)
br.to_csv("bridge3.csv", index=False)

show = br[["ticker", "year", "change_in_NI", "main_driver", "main_$", "main_%_of_change",
           "Tax on profit change", "Tax rate / one-off", "tax_split", "note"]].copy()
for c in ["change_in_NI", "main_$", "Tax on profit change", "Tax rate / one-off"]:
    show[c] = (show[c] / 1e6).round(1)
show["main_%_of_change"] = show["main_%_of_change"].round(0)

avg_rev = df.groupby("ticker").revenue.mean()
gross = br.groupby("ticker")[DRIVERS].agg(lambda s: s.abs().sum()).div(avg_rev, axis=0) * 100

text = "=== BRIDGE WITH TAX SPLIT ($ millions) ===\n" + show.to_string(index=False)
text += "\n\n=== GROSS MOVEMENT: sum of |yearly effect| as % of average revenue ===\n"
text += "(a one-year charge counts twice: the hit and the rebound)\n"
text += gross.round(1).to_string()
text += f"\n\nLargest bridge error in dollars: {br['error_$'].abs().max():.4f}"
print(text)
with open("step12_check.txt", "w") as f:
    f.write(text)
print("\nSaved step12_check.txt and bridge3.csv")