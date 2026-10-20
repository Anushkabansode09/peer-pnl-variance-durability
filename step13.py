import pandas as pd

df = pd.read_csv("pnl_standardized.csv")
df["core_margin_%"] = (df.revenue - df.cogs - df.sga) / df.revenue * 100
df["tax_rate_%"] = (df.tax / df.pretax * 100).where(df.pretax > 0)

out = df[["ticker", "year", "pretax", "tax", "tax_rate_%", "core_margin_%"]].round(1)
out.to_csv("tax_rates.csv", index=False)

print(out.pivot(index="ticker", columns="year", values="tax_rate_%").to_string())
print()
print(out.pivot(index="ticker", columns="year", values="core_margin_%").to_string())