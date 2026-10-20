import pandas as pd

df = pd.read_csv("pnl_standardized.csv").sort_values(["ticker", "year"]).reset_index(drop=True)
df["core_margin"] = (df.revenue - df.cogs - df.sga) / df.revenue * 100

# ---------- Margin bridge (fixed main-driver rule) ----------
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

        # main driver = biggest effect pointing the SAME way as the net change
        same_way = {k: v for k, v in eff.items() if v * actual > 0}
        main = max(same_way, key=lambda k: abs(same_way[k])) if same_way else "none"
        pct = eff[main] / actual * 100 if main != "none" else 0

        row = {"ticker": t, "year": int(c.year), "change_in_NI": actual}
        row.update(eff)
        row.update({"error_$": error, "main_driver": main,
                    "main_$": eff.get(main, 0), "main_%_of_change": pct,
                    "note": "not like-for-like" if (t == "UAA" and c.year == 2022) else ""})
        rows.append(row)

br = pd.DataFrame(rows)
br.to_csv("bridge2.csv", index=False)

show = br.copy()
for c in ["change_in_NI", "main_$"] + DRIVERS:
    show[c] = (show[c] / 1e6).round(1)
show["main_%_of_change"] = show["main_%_of_change"].round(0)
show["error_$"] = show["error_$"].round(2)
show = show[["ticker", "year", "change_in_NI", "main_driver", "main_$", "main_%_of_change", "note"]]

# ---------- Benchmark + durability inputs ----------
sector_median = df.groupby("year")["core_margin"].median()
df["gap_vs_median"] = df.core_margin - df.year.map(sector_median)

summ = []
for t, g in df.groupby("ticker"):
    g = g.sort_values("year")
    summ.append({
        "ticker": t,
        "avg_core_%": g.core_margin.mean(),
        "peak_%": g.core_margin.max(),
        "latest_%": g.core_margin.iloc[-1],
        "drop_from_peak_pp": g.core_margin.iloc[-1] - g.core_margin.max(),
        "volatility_pp": g.core_margin.std(),
        "avg_gap_vs_median_pp": g.gap_vs_median.mean(),
        "avg_charge_%rev": (g.impairment / g.revenue * 100).mean(),
        "avg_tax_benefit_%rev": ((-g.tax).clip(lower=0) / g.revenue * 100).mean(),
    })
sm = pd.DataFrame(summ).round(1)
sm.to_csv("durability_inputs.csv", index=False)

text = "=== MARGIN BRIDGE: main driver per year ($ millions) ===\n" + show.to_string(index=False)
text += "\n\n=== CORE MARGIN BENCHMARK (revenue - COGS - SG&A, % of revenue) ===\n" + sm.to_string(index=False)
text += f"\n\nLargest bridge error in dollars: {br['error_$'].abs().max():.4f}"
print(text)
with open("step7_check.txt", "w") as f:
    f.write(text)
print("\nSaved step7_check.txt, bridge2.csv, durability_inputs.csv")