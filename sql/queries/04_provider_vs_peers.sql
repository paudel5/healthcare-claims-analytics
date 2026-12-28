-- Which providers sit furthest above the denial rate of their specialty?
WITH rates AS (
    SELECT p.provider_name, p.specialty,
           COUNT(*) AS decided_claims, SUM(s.was_denied) AS denied
    FROM claim_summary s
    JOIN providers p USING (provider_id)
    WHERE s.status <> 'Pending'
    GROUP BY p.provider_id
)
SELECT provider_name, specialty, decided_claims,
       ROUND(100.0 * denied / decided_claims, 1) AS denial_rate_pct,
       ROUND(100.0 * SUM(denied) OVER w / SUM(decided_claims) OVER w, 1) AS specialty_rate_pct,
       ROUND(100.0 * denied / decided_claims
             - 100.0 * SUM(denied) OVER w / SUM(decided_claims) OVER w, 1) AS gap_pts
FROM rates
WINDOW w AS (PARTITION BY specialty)
ORDER BY gap_pts DESC
LIMIT 10;
