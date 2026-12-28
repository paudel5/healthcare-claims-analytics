-- Which payers deny the most claims, and how often are denials overturned?
-- Pending claims are excluded unless they were already denied.
SELECT y.payer_name, y.payer_type,
       COUNT(*) AS decided_claims,
       SUM(s.was_denied) AS denied_claims,
       ROUND(100.0 * SUM(s.was_denied) / COUNT(*), 1) AS denial_rate_pct,
       ROUND(100.0 * SUM(s.overturned) / NULLIF(SUM(s.was_denied), 0), 1) AS overturn_rate_pct
FROM claim_summary s
JOIN payers y USING (payer_id)
WHERE s.status <> 'Pending'
GROUP BY y.payer_id
ORDER BY denial_rate_pct DESC;
