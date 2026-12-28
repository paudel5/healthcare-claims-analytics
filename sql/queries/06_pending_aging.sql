-- How old are the claims still waiting for a decision (as of 2025-12-31)?
WITH aged AS (
    SELECT total_charge,
           julianday('2025-12-31') - julianday(submitted_date) AS age
    FROM claim_summary
    WHERE status = 'Pending'
)
SELECT CASE WHEN age <= 30 THEN '0-30 days'
            WHEN age <= 60 THEN '31-60 days'
            WHEN age <= 90 THEN '61-90 days'
            ELSE '90+ days' END AS age_bucket,
       COUNT(*) AS claims,
       ROUND(SUM(total_charge), 2) AS outstanding_charges
FROM aged
GROUP BY age_bucket
ORDER BY MIN(age);
