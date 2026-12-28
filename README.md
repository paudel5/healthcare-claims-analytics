# healthcare-claims-analytics

SQL database and Python analysis of synthetic medical claims: denial rates, payment lag, and provider trends.

> **All data is synthetic.** Patients, providers, payers and procedure codes are randomly generated or invented. The patterns below come from settings in the generator, so they show what the analysis can detect, not facts about real insurers.

## What it does

- Generates 20,000 claims over 2024-2025 and loads them into an 8-table SQLite database with foreign keys and checks
- Answers six billing questions in SQL, using CTEs, window functions and a reusable view
- Prints each result and saves the charts with pandas and matplotlib
- Checks the data and the main queries with pytest

## Findings

![Denial rate by payer](charts/denial_rate_by_payer.png)

- **Prairie Mutual denies the most claims:** 17.5%, against 7.2% for Federal Senior Plan.
- **Three reasons cause 71% of denied charges:** missing prior authorization, incorrect coding and patient eligibility.
- **State Assist Plan pays slowest:** a median of 36 days, with 10% of payments taking 63 days or more.

![Median days to payment](charts/payment_lag_by_payer.png)

- **Denials rose over time:** from 10.0% in 2024-Q1 to 13.7% in 2025-Q3. The 2025-Q4 figure is provisional because many of its claims are still pending.

![Denial rate by quarter](charts/quarterly_denial_rate.png)

## Run it

```bash
git clone https://github.com/paudel5/healthcare-claims-analytics.git
cd healthcare-claims-analytics
pip install -r requirements.txt
python src/build_database.py   # creates data/claims.db
python src/analyze.py          # prints results, saves charts
python -m pytest
```

The random seed is fixed, so a rebuild gives the same data. Use `--claims` and `--seed` to change it.

## Queries

| File | Question |
|---|---|
| `01_denial_rate_by_payer.sql` | Which payers deny most, and how often are denials overturned? |
| `02_payment_lag_by_payer.sql` | How long does payment take (average, median, 90th percentile)? |
| `03_denial_reasons.sql` | Which reasons account for most denied charges? |
| `04_provider_vs_peers.sql` | Which providers exceed their specialty's denial rate? |
| `05_quarterly_trend.sql` | How does the denial rate change each quarter? |
| `06_pending_aging.sql` | How old are the claims still awaiting a decision? |

## Schema

```mermaid
erDiagram
    payers ||--o{ patients : covers
    payers ||--o{ claims : receives
    patients ||--o{ claims : has
    providers ||--o{ claims : submits
    claims ||--|{ claim_lines : contains
    procedures ||--o{ claim_lines : "billed as"
    claims ||--o| denials : "may have"
    claims ||--o| payments : "may have"
```

## License

MIT
