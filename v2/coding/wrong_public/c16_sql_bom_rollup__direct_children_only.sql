SELECT b.assembly, COUNT(*) AS leaf_count,
       SUM(b.quantity * COALESCE(p.unit_cost, 10)) AS total_cost
FROM uses b LEFT JOIN stock p ON p.part_no = b.component
WHERE b.assembly NOT IN (SELECT component FROM uses)
GROUP BY b.assembly
ORDER BY total_cost DESC, b.assembly ASC;
