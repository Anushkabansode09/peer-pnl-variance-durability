import os
import sqlite3
import pandas as pd

df = pd.read_csv("pnl_standardized.csv")
con = sqlite3.connect("pnl.db")
df.to_sql("pnl", con, if_exists="replace", index=False)

QUERIES = {
    "q1_core_margin_yoy": """
SELECT ticker, year,
       ROUND(100.0*(revenue-cogs-sga)/revenue, 1) AS core_margin,
       ROUND(100.0*(revenue-cogs-sga)/revenue
             - LAG(100.0*(revenue-cogs-sga)/revenue)
               OVER (PARTITION BY ticker ORDER BY year), 1) AS change_pp
FROM pnl
ORDER BY ticker, year;
""",
    "q2_rank_within_year": """
SELECT year, ticker, ROUND(core, 1) AS core_margin,
       RANK() OVER (PARTITION BY year ORDER BY core DESC) AS rank_in_year
FROM (SELECT ticker, year, 100.0*(revenue-cogs-sga)/revenue AS core FROM pnl)
ORDER BY year, rank_in_year;
""",
    "q3_drop_from_peak": """
WITH m AS (
    SELECT ticker, year, 100.0*(revenue-cogs-sga)/revenue AS core FROM pnl
),
p AS (
    SELECT ticker, MAX(core) AS peak FROM m GROUP BY ticker
)
SELECT m.ticker, ROUND(p.peak, 1) AS peak, ROUND(m.core, 1) AS latest,
       ROUND(m.core - p.peak, 1) AS drop_pp
FROM m JOIN p ON m.ticker = p.ticker
WHERE m.year = (SELECT MAX(year) FROM m m2 WHERE m2.ticker = m.ticker)
ORDER BY drop_pp DESC;
""",
    "q4_one_off_years": """
SELECT ticker, year,
       ROUND(100.0*impairment/revenue, 1) AS impairment_pct_rev,
       ROUND(100.0*tax/pretax, 1)         AS tax_rate_pct,
       ROUND(pretax/1e6, 1)               AS pretax_musd,
       ROUND(tax/1e6, 1)                  AS tax_musd
FROM pnl
WHERE impairment/revenue >= 0.01
   OR tax < 0
   OR pretax <= 0
   OR tax/pretax > 0.35
ORDER BY ticker, year;
""",
}

os.makedirs("sql", exist_ok=True)
out = []
for name, q in QUERIES.items():
    with open(f"sql/{name}.sql", "w") as f:
        f.write(q.strip() + "\n")
    res = pd.read_sql_query(q, con)
    out.append(f"=== {name} ===\n{res.to_string(index=False)}\n")

text = "\n".join(out)
print(text)
with open("sql_results.txt", "w") as f:
    f.write(text)
con.close()
print("Saved pnl.db, sql/*.sql, sql_results.txt")