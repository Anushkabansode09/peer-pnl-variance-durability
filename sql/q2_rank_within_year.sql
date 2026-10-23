SELECT year, ticker, ROUND(core, 1) AS core_margin,
       RANK() OVER (PARTITION BY year ORDER BY core DESC) AS rank_in_year
FROM (SELECT ticker, year, 100.0*(revenue-cogs-sga)/revenue AS core FROM pnl)
ORDER BY year, rank_in_year;
