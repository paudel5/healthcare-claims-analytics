"""Generate synthetic claims and load them into SQLite.

Every record is random. No real patients, providers, payers or billing codes.
"""
import argparse
import random
import sqlite3
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_DB = ROOT / "data" / "claims.db"
START, AS_OF = date(2024, 1, 1), date(2025, 12, 31)

# name, type, share of patients, denial probability, typical days to decide
PAYERS = [
    ("Northlake Health", "Commercial", 0.27, 0.11, 24),
    ("Prairie Mutual", "Commercial", 0.20, 0.16, 33),
    ("Summit Benefit Co", "Commercial", 0.13, 0.08, 19),
    ("Federal Senior Plan", "Medicare", 0.25, 0.07, 15),
    ("State Assist Plan", "Medicaid", 0.15, 0.13, 38),
]
PROCEDURES = {
    "Primary Care": [("Office visit", 150), ("Annual exam", 220), ("Basic lab panel", 85)],
    "Cardiology": [("Cardiac consult", 320), ("Echocardiogram", 1250), ("Stress test", 900)],
    "Orthopedics": [("Joint evaluation", 280), ("Joint injection", 450), ("Knee scope", 5200)],
    "Radiology": [("X-ray", 180), ("CT scan", 1100), ("MRI", 1700)],
}
REASONS = {
    "Missing prior authorization": 30,
    "Incorrect coding": 25,
    "Patient not eligible": 18,
    "Duplicate claim": 12,
    "Not medically necessary": 9,
    "Filed too late": 6,
}


def build(db_path=DEFAULT_DB, n_claims=20_000, n_patients=3_000, seed=42):
    """Create the database from scratch and return its path."""
    rng = random.Random(seed)
    db_path = Path(db_path)
    db_path.parent.mkdir(parents=True, exist_ok=True)
    db_path.unlink(missing_ok=True)

    payers = [(i, name, kind) for i, (name, kind, *_) in enumerate(PAYERS, 1)]
    specialties = list(PROCEDURES)
    providers = [(i, f"Provider {i:02d}", specialties[i % len(specialties)]) for i in range(1, 41)]
    # Each provider gets a fixed multiplier, so some are consistently worse than peers.
    provider_risk = {p[0]: rng.uniform(0.6, 1.5) for p in providers}
    patients = [
        (i, rng.randint(1935, 2020), rng.choices(range(1, 6), [p[2] for p in PAYERS])[0])
        for i in range(1, n_patients + 1)
    ]
    procedures = [
        (f"{spec[:3].upper()}{n:02d}", desc, spec, float(charge))
        for spec, items in PROCEDURES.items()
        for n, (desc, charge) in enumerate(items, 1)
    ]
    by_specialty = {s: [p for p in procedures if p[2] == s] for s in specialties}

    claims, lines, denials, payments = [], [], [], []
    for claim_id in range(1, n_claims + 1):
        patient_id, _, payer_id = rng.choice(patients)
        provider_id, _, specialty = rng.choice(providers)
        _, _, _, denial_prob, typical_days = PAYERS[payer_id - 1]

        submitted = START + timedelta(days=rng.randint(0, (AS_OF - START).days))
        service = submitted - timedelta(days=rng.randint(0, 14))
        total = 0.0
        chosen = rng.sample(by_specialty[specialty], rng.choices([1, 2, 3], [65, 27, 8])[0])
        for n, (code, _, _, base) in enumerate(chosen, 1):
            charge = round(base * rng.uniform(0.85, 1.2), 2)
            total += charge
            lines.append((claim_id, n, code, charge))

        decided = submitted + timedelta(days=max(3, round(rng.gammavariate(6, typical_days / 6))))
        status, paid_on = "Pending", None
        if decided <= AS_OF:
            # Denials drift upward over the two years.
            drift = 0.85 + 0.35 * (submitted - START).days / (AS_OF - START).days
            if rng.random() < denial_prob * provider_risk[provider_id] * drift:
                status = "Denied"
                appeal_paid = decided + timedelta(days=rng.randint(20, 75))
                overturned = rng.random() < 0.35 and appeal_paid <= AS_OF
                reason = rng.choices(list(REASONS), REASONS.values())[0]
                denials.append((claim_id, decided.isoformat(), reason, int(overturned)))
                if overturned:
                    status, paid_on = "Paid", appeal_paid
            else:
                status, paid_on = "Paid", decided
        if paid_on:
            payments.append((claim_id, paid_on.isoformat(), round(total * rng.uniform(0.45, 0.8), 2)))
        claims.append((claim_id, patient_id, provider_id, payer_id,
                       service.isoformat(), submitted.isoformat(), status))

    con = sqlite3.connect(db_path)
    try:
        con.executescript((ROOT / "sql" / "schema.sql").read_text())
        with con:
            for table, rows in [
                ("payers", payers), ("providers", providers), ("patients", patients),
                ("procedures", procedures), ("claims", claims), ("claim_lines", lines),
                ("denials", denials), ("payments", payments),
            ]:
                marks = ",".join("?" * len(rows[0]))
                con.executemany(f"INSERT INTO {table} VALUES ({marks})", rows)
    finally:
        con.close()
    return db_path


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--claims", type=int, default=20_000)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()
    print(f"Built {build(n_claims=args.claims, seed=args.seed)}")
