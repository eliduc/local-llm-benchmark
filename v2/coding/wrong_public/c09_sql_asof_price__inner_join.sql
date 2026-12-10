SELECT substr(s.booked_on, 1, 7) AS period, COALESCE(SUM(s.nights * p.rate_cents), 0), 0
FROM bookings s
JOIN rates p ON p.room_id = s.room_id
 AND p.starts_on = (SELECT MAX(p2.starts_on) FROM rates p2
                      WHERE p2.room_id = s.room_id AND p2.starts_on <= s.booked_on AND p2.rate_cents IS NOT NULL)
GROUP BY period ORDER BY period DESC;
