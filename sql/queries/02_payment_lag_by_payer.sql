-- How long do payers take to pay? Median and 90th percentile via window functions.
WITH ranked AS (
    SELECT payer_id, days_to_pay,
           ROW_NUMBER() OVER (PARTITION BY payer_id ORDER BY days_to_pay) AS rn,
           COUNT(*)     OVER (PARTITION BY payer_id) AS n
    FROM claim_summary
    WHERE days_to_pay IS NOT NULL
)
SELECT y.payer_name,
       MAX(r.n) AS paid_claims,
       ROUND(AVG(r.days_to_pay), 1) AS avg_days,
       MIN(CASE WHEN r.rn >= 0.5 * r.n THEN r.days_to_pay END) AS median_days,
       MIN(CASE WHEN r.rn >= 0.9 * r.n THEN r.days_to_pay END) AS p90_days
FROM ranked r
JOIN payers y USING (payer_id)
GROUP BY y.payer_id
ORDER BY median_days DESC, avg_days DESC;
