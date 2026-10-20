import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

df = pd.read_csv("pnl_standardized.csv")
br = pd.read_csv("bridge2.csv")
df["core_margin"] = (df.revenue - df.cogs - df.sga) / df.revenue * 100
NAMES = {"COLM": "Columbia", "CROX": "Crocs", "DECK": "Deckers",
         "NKE": "Nike", "UAA": "Under Armour"}

# ---- Chart 1: core margin over time ----
fig, ax = plt.subplots(figsize=(9, 5))
for t, g in df.groupby("ticker"):
    ax.plot(g.year, g.core_margin, marker="o",
            linewidth=3.5 if t == "DECK" else 1.8, label=NAMES[t])
ax.axhline(0, color="grey", linewidth=0.8)
ax.set_title("Core operating margin (revenue - COGS - SG&A), % of revenue")
ax.set_xlabel("Analysis year (fiscal years aligned by majority of months)")
ax.set_ylabel("% of revenue")
ax.legend()
fig.tight_layout()
fig.savefig("chart1_core_margin.png", dpi=150)

# ---- Chart 2: what moved net income, 2019 -> 2025 ----
drivers = ["Revenue growth", "Gross margin", "SG&A leverage",
           "Impairment/restructuring", "Interest", "Other items", "Tax"]
cum = br.groupby("ticker")[drivers].sum()
avg_rev = df.groupby("ticker").revenue.mean()
heat = cum.div(avg_rev, axis=0) * 100
heat.index = [NAMES[t] for t in heat.index]

fig, ax = plt.subplots(figsize=(10, 4))
vmax = heat.abs().max().max()
im = ax.imshow(heat.values, cmap="RdYlGn", vmin=-vmax, vmax=vmax, aspect="auto")
ax.set_xticks(range(len(drivers)))
ax.set_xticklabels(drivers, rotation=25, ha="right")
ax.set_yticks(range(len(heat)))
ax.set_yticklabels(heat.index)
for i in range(heat.shape[0]):
    for j in range(heat.shape[1]):
        ax.text(j, i, f"{heat.values[i, j]:.1f}", ha="center", va="center", fontsize=9)
ax.set_title("What moved net income, 2019 to 2025 (cumulative, % of average revenue)")
fig.colorbar(im, ax=ax, label="% of avg revenue")
fig.tight_layout()
fig.savefig("chart2_driver_heatmap.png", dpi=150)

heat = heat.round(1)
heat["Total"] = heat.sum(axis=1).round(1)
heat.to_csv("cumulative_drivers.csv")
print(heat.to_string())
print("\nSaved chart1_core_margin.png, chart2_driver_heatmap.png, cumulative_drivers.csv")