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
