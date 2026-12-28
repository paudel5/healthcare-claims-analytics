-- Pareto view: which reasons account for most denied dollars?
WITH by_reason AS (
    SELECT reason, COUNT(*) AS denials, SUM(total_charge) AS denied_charges
    FROM claim_summary
    WHERE was_denied = 1
    GROUP BY reason
)
SELECT reason, denials,
       ROUND(denied_charges, 2) AS denied_charges,
       ROUND(100.0 * denied_charges / SUM(denied_charges) OVER (), 1) AS pct_of_total,
       ROUND(100.0 * SUM(denied_charges) OVER (ORDER BY denied_charges DESC)
             / SUM(denied_charges) OVER (), 1) AS cumulative_pct
FROM by_reason
ORDER BY by_reason.denied_charges DESC;
