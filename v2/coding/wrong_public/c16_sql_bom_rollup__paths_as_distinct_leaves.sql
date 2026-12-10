WITH RECURSIVE walk(root, part, mult) AS (
  SELECT DISTINCT b.assembly, b.assembly, 1
  FROM uses b
  WHERE b.assembly NOT IN (SELECT component FROM uses)
  UNION ALL
  SELECT w.root, b.component, w.mult * b.quantity
  FROM walk w JOIN uses b ON b.assembly = w.part
)
SELECT w.root,
       COUNT(DISTINCT w.part) AS leaf_count,
       SUM(w.mult * COALESCE(p.unit_cost, 10)) AS total_cost
FROM walk w
LEFT JOIN stock p ON p.part_no = w.part
WHERE w.part NOT IN (SELECT assembly FROM uses)
GROUP BY w.root
ORDER BY total_cost DESC, w.root ASC;
