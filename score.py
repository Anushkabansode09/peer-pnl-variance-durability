import numpy as np
import pandas as pd

d = pd.read_csv("durability_inputs.csv").set_index("ticker")
d["one_off_%rev"] = d["avg_charge_%rev"] + d["avg_tax_benefit_%rev"]

# name -> (column, is higher better?)
METRICS = {
    "Level (avg core margin)":      ("avg_core_%", True),
    "Current (latest margin)":      ("latest_%", True),
    "Resilience (drop from peak)":  ("drop_from_peak_pp", True),
    "Stability (volatility)":       ("volatility_pp", False),
    "Earnings quality (one-offs)":  ("one_off_%rev", False),
}

scores = pd.DataFrame(index=d.index)
for name, (col, higher) in METRICS.items():
    x = d[col]
    s = (x - x.min()) / (x.max() - x.min())
    scores[name] = (s if higher else 1 - s) * 100

SCENARIOS = {
    "My base weights":     [25, 20, 20, 10, 25],
    "Equal weights":       [20, 20, 20, 20, 20],
    "Quality-heavy":       [10, 10, 10, 10, 60],
    "Level-heavy":         [50, 15, 15, 10, 10],
    "Resilience-heavy":    [10, 25, 45, 10, 10],
}

lines = ["=== METRIC SCORES (0 = worst of the five, 100 = best) ==="]
lines.append(scores.round(0).astype(int).to_string())

lines.append("\n=== RANKING UNDER DIFFERENT WEIGHTS ===")
for label, w in SCENARIOS.items():
    w = pd.Series(w, index=scores.columns)
    total = (scores * w / w.sum()).sum(axis=1).sort_values(ascending=False)
    txt = "  ".join(f"{i+1}.{t}({v:.0f})" for i, (t, v) in enumerate(total.items()))
    lines.append(f"{label:18s} {txt}")

# 10,000 random weightings
rng = np.random.default_rng(42)
W = rng.dirichlet(np.ones(scores.shape[1]), size=10000)
tot = W @ scores.values.T
rank = (-tot).argsort(axis=1).argsort(axis=1) + 1
rank_df = pd.DataFrame(rank, columns=scores.index)
mc = pd.DataFrame({
    "pct_ranked_1st": (rank_df == 1).mean() * 100,
    "pct_top_2": (rank_df <= 2).mean() * 100,
    "pct_last": (rank_df == 5).mean() * 100,
    "avg_rank": rank_df.mean(),
}).round(1).sort_values("avg_rank")
lines.append("\n=== 10,000 RANDOM WEIGHTINGS ===")
lines.append(mc.to_string())

text = "\n".join(lines)
print(text)
with open("step10_check.txt", "w") as f:
    f.write(text)
print("\nSaved step10_check.txt")