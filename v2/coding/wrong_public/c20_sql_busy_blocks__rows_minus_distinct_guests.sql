WITH ordered AS (
  SELECT rowid AS rid, suite, from_day, until_day, party,
         MAX(until_day) OVER (PARTITION BY suite ORDER BY from_day, until_day, rowid
                            ROWS BETWEEN UNBOUNDED PRECEDING AND 1 PRECEDING) AS reach
  FROM slots
), flagged AS (
  SELECT *, CASE WHEN reach IS NULL OR from_day > reach + 1 THEN 1 ELSE 0 END AS opens
  FROM ordered
), numbered AS (
  SELECT *, SUM(opens) OVER (PARTITION BY suite ORDER BY from_day, until_day, rid
                             ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) AS block
  FROM flagged
)
SELECT suite, MIN(from_day) AS block_start, MAX(until_day) AS block_end,
       COUNT(*) AS n_bookings, COUNT(*) - COUNT(DISTINCT party) AS fifth
FROM numbered
GROUP BY suite, block
ORDER BY block_start, suite;
