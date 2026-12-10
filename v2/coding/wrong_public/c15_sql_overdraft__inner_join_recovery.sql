WITH daily AS (
  SELECT holder, on_day, SUM(COALESCE(net, 0)) AS change
  FROM postings GROUP BY holder, on_day
), bal AS (
  SELECT holder, on_day,
         SUM(change) OVER (PARTITION BY holder ORDER BY on_day) AS balance
  FROM daily
), low AS (
  SELECT holder, MIN(on_day) AS first_low FROM bal WHERE balance <= -20 GROUP BY holder
)
SELECT n.holder, n.first_low, MIN(b.on_day), (SELECT COUNT(*) FROM bal x WHERE x.holder = n.holder AND x.balance <= -20)
FROM low n JOIN bal b ON b.holder = n.holder AND b.on_day > n.first_low AND b.balance > -20
GROUP BY n.holder, n.first_low
ORDER BY n.first_low DESC, n.holder;
