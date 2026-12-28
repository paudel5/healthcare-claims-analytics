-- Denial rate by submission quarter, with the change from the prior quarter.
WITH q AS (
    SELECT strftime('%Y', submitted_date) || '-Q'
             || ((CAST(strftime('%m', submitted_date) AS INTEGER) + 2) / 3) AS quarter,
           COUNT(*) AS decided_claims,
           100.0 * SUM(was_denied) / COUNT(*) AS rate
    FROM claim_summary
    WHERE status <> 'Pending'
    GROUP BY quarter
)
SELECT quarter, decided_claims,
       ROUND(rate, 1) AS denial_rate_pct,
       ROUND(rate - LAG(rate) OVER (ORDER BY quarter), 1) AS change_pts
FROM q
ORDER BY quarter;
