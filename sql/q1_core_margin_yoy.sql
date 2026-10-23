SELECT ticker, year,
       ROUND(100.0*(revenue-cogs-sga)/revenue, 1) AS core_margin,
       ROUND(100.0*(revenue-cogs-sga)/revenue
             - LAG(100.0*(revenue-cogs-sga)/revenue)
               OVER (PARTITION BY ticker ORDER BY year), 1) AS change_pp
FROM pnl
ORDER BY ticker, year;
