import json
import pandas as pd

TARGETS = [
    ("CROX", "2025-12-31"),
    ("UAA", "2020-12-31"),
    ("UAA", "2021-12-31"),
    ("UAA", "2025-03-31"),
    ("UAA", "2026-03-31"),
    ("DECK", "2024-03-31"),
]
KEYWORDS = ["Impairment", "Restructuring", "Interest", "Nonoperating", "OtherOperating",
            "OtherIncome", "OtherExpense", "Goodwill", "GainLoss", "Charge"]

lines = []
for t, end in TARGETS:
    facts = json.load(open(f"raw/{t}.json"))["facts"]["us-gaap"]
    found = {}
    for tag, body in facts.items():
        if not any(k in tag for k in KEYWORDS):
            continue
        if tag.startswith(("IncreaseDecrease", "Payments", "Proceeds")):
            continue
        best = None
        for x in body["units"].get("USD", []):
            if x["end"] != end or x.get("form") not in ("10-K", "10-K/A") or "start" not in x:
                continue
            days = (pd.to_datetime(x["end"]) - pd.to_datetime(x["start"])).days
            if not 350 <= days <= 380:
                continue
            if best is None or x["filed"] > best["filed"]:
                best = x
        if best and abs(best["val"]) >= 5e6:
            found[tag] = best["val"] / 1e6
    lines.append(f"\n=== {t} year ending {end} (values in $ millions) ===")
    for tag, v in sorted(found.items(), key=lambda kv: -abs(kv[1]))[:25]:
        lines.append(f"{v:10.1f}  {tag}")

text = "\n".join(lines)
print(text)
with open("find_tags_output.txt", "w") as f:
    f.write(text)