SELECT c.name,
       COALESCE(SUM(o.value_cents), 0) AS total,
       COUNT(o.id) AS n_rows
FROM clients c
LEFT JOIN bookings o ON o.client_id = c.id
WHERE c.region IS NOT NULL AND o.state = 'paid'
GROUP BY c.id, c.name
ORDER BY n_rows DESC, c.name ASC;
