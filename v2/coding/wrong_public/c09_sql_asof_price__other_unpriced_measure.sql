WITH priced AS (
  SELECT substr(s.booked_on, 1, 7) AS period, s.nights AS amount,
         (SELECT p.rate_cents FROM rates p
           WHERE p.room_id = s.room_id AND p.starts_on <= s.booked_on AND p.rate_cents IS NOT NULL
           ORDER BY p.starts_on DESC LIMIT 1) AS price
  FROM bookings s
)
SELECT period,
       COALESCE(SUM(CASE WHEN price IS NOT NULL THEN amount * price END), 0) AS revenue_cents,
       COALESCE(SUM(CASE WHEN price IS NULL THEN amount END), 0) AS unpriced
FROM priced
GROUP BY period
ORDER BY period DESC;
