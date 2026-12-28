-- Synthetic medical claims database (SQLite)
PRAGMA foreign_keys = ON;

CREATE TABLE payers (
    payer_id    INTEGER PRIMARY KEY,
    payer_name  TEXT NOT NULL UNIQUE,
    payer_type  TEXT NOT NULL CHECK (payer_type IN ('Commercial', 'Medicare', 'Medicaid'))
);

CREATE TABLE providers (
    provider_id   INTEGER PRIMARY KEY,
    provider_name TEXT NOT NULL UNIQUE,
    specialty     TEXT NOT NULL
);

CREATE TABLE patients (
    patient_id INTEGER PRIMARY KEY,
    birth_year INTEGER NOT NULL,
    payer_id   INTEGER NOT NULL REFERENCES payers (payer_id)
);

CREATE TABLE procedures (
    procedure_code TEXT PRIMARY KEY,          -- invented codes, not CPT/HCPCS
    description    TEXT NOT NULL,
    specialty      TEXT NOT NULL,
    base_charge    REAL NOT NULL CHECK (base_charge > 0)
);

CREATE TABLE claims (
    claim_id       INTEGER PRIMARY KEY,
    patient_id     INTEGER NOT NULL REFERENCES patients (patient_id),
    provider_id    INTEGER NOT NULL REFERENCES providers (provider_id),
    payer_id       INTEGER NOT NULL REFERENCES payers (payer_id),
    service_date   TEXT NOT NULL,
    submitted_date TEXT NOT NULL,
    status         TEXT NOT NULL CHECK (status IN ('Paid', 'Denied', 'Pending')),
    CHECK (submitted_date >= service_date)
);

CREATE TABLE claim_lines (
    claim_id       INTEGER NOT NULL REFERENCES claims (claim_id),
    line_number    INTEGER NOT NULL,
    procedure_code TEXT NOT NULL REFERENCES procedures (procedure_code),
    charge_amount  REAL NOT NULL CHECK (charge_amount > 0),
    PRIMARY KEY (claim_id, line_number)
);

-- A claim is denied at most once. If the appeal succeeds, it also has a payment.
CREATE TABLE denials (
    claim_id    INTEGER PRIMARY KEY REFERENCES claims (claim_id),
    denied_date TEXT NOT NULL,
    reason      TEXT NOT NULL,
    overturned  INTEGER NOT NULL DEFAULT 0 CHECK (overturned IN (0, 1))
);

CREATE TABLE payments (
    claim_id    INTEGER PRIMARY KEY REFERENCES claims (claim_id),
    paid_date   TEXT NOT NULL,
    paid_amount REAL NOT NULL CHECK (paid_amount > 0)
);

CREATE INDEX idx_claims_payer    ON claims (payer_id);
CREATE INDEX idx_claims_provider ON claims (provider_id, submitted_date);
CREATE INDEX idx_claims_status   ON claims (status);

-- One row per claim, with everything the analysis queries need.
CREATE VIEW claim_summary AS
SELECT c.claim_id, c.payer_id, c.provider_id, c.submitted_date, c.status,
       l.total_charge,
       d.claim_id IS NOT NULL AS was_denied,
       d.reason, COALESCE(d.overturned, 0) AS overturned,
       p.paid_amount,
       CAST(julianday(p.paid_date) - julianday(c.submitted_date) AS INTEGER) AS days_to_pay
FROM claims c
JOIN (SELECT claim_id, SUM(charge_amount) AS total_charge
      FROM claim_lines GROUP BY claim_id) l USING (claim_id)
LEFT JOIN denials d USING (claim_id)
LEFT JOIN payments p USING (claim_id);
