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
SELECT n.holder,
       n.first_low,
       (SELECT MIN(b.on_day) FROM bal b
         WHERE b.holder = n.holder AND b.on_day > n.first_low AND b.balance > -20) AS recovery_day,
       (SELECT COUNT(*) FROM postings r JOIN bal x ON x.holder = r.holder AND x.on_day = r.on_day WHERE r.holder = n.holder AND x.balance <= -20) AS fourth
FROM low n
ORDER BY n.first_low DESC, n.holder;
