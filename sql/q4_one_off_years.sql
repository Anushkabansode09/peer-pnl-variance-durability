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
