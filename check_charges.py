import json
import pandas as pd

df = pd.read_csv("pnl_standardized.csv")
KEYWORDS = ["Impairment", "Restructuring"]

lines = []
for t in ["COLM", "NKE", "DECK"]:
    facts = json.load(open(f"raw/{t}.json"))["facts"]["us-gaap"]
    for _, r in df[df.ticker == t].sort_values("year").iterrows():
        end, rev = r["fy_end"], r["revenue"]
        found = {}
        for tag, body in facts.items():
            if not any(k in tag for k in KEYWORDS):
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
                found[tag] = best["val"]
        lines.append(f"\n{t} {int(r['year'])} (year ending {end}, revenue {rev/1e6:,.0f}M)")
        if not found:
            lines.append("    nothing above $5M")
        for tag, v in sorted(found.items(), key=lambda kv: -abs(kv[1]))[:6]:
            lines.append(f"    {v/1e6:8.1f}M  {v/rev*100:5.2f}% of revenue  {tag}")

text = "\n".join(lines)
print(text)
with open("step8_check.txt", "w") as f:
    f.write(text)
print("\nSaved step8_check.txt")