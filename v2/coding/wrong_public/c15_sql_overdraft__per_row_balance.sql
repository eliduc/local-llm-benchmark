WITH bal AS (
  SELECT holder, on_day,
         SUM(COALESCE(net, 0)) OVER (PARTITION BY holder ORDER BY on_day, rowid
                                       ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) AS balance
  FROM postings
), low AS (
  SELECT holder, MIN(on_day) AS first_low FROM bal WHERE balance <= -20 GROUP BY holder
)
SELECT n.holder, n.first_low,
       (SELECT MIN(b.on_day) FROM bal b WHERE b.holder = n.holder AND b.on_day > n.first_low AND b.balance > -20),
       (SELECT COUNT(*) FROM bal x WHERE x.holder = n.holder AND x.balance <= -20)
FROM low n ORDER BY n.first_low DESC, n.holder;
