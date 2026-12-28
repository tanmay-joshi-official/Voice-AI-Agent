SELECT
  fs.slot_start,
  t.name AS technician,
  v.visit_id,
  c.name AS customer,
  v.appliance,
  fs.status,
  fs.reason
FROM final_schedule AS fs
JOIN technicians AS t ON t.technician_id = fs.technician_id
LEFT JOIN visits AS v ON v.visit_id = fs.visit_id
LEFT JOIN customers AS c ON c.customer_id = v.customer_id
WHERE fs.slot_start >= CURRENT_DATE + INTERVAL '1 day'
  AND fs.slot_start < CURRENT_DATE + INTERVAL '2 days'
ORDER BY fs.slot_start, t.name;

