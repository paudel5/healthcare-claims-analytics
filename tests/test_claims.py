import sqlite3
import statistics
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from analyze import run_queries
from build_database import build


@pytest.fixture(scope="module")
def db(tmp_path_factory):
    return build(tmp_path_factory.mktemp("db") / "test.db", n_claims=2_000, n_patients=300)


@pytest.fixture(scope="module")
def con(db):
    con = sqlite3.connect(db)
    yield con
    con.close()


def test_foreign_keys_are_valid(con):
    assert con.execute("PRAGMA foreign_key_check").fetchall() == []


def test_status_matches_payments_and_denials(con):
    bad = con.execute("""
        SELECT COUNT(*) FROM claim_summary
        WHERE (status = 'Paid') <> (paid_amount IS NOT NULL)
           OR (status = 'Denied') <> (was_denied = 1 AND overturned = 0)
           OR (status = 'Pending' AND was_denied = 1)""").fetchone()[0]
    assert bad == 0


def test_same_seed_gives_same_data(db, tmp_path):
    again = build(tmp_path / "again.db", n_claims=2_000, n_patients=300)
    dumps = []
    for path in (db, again):
        c = sqlite3.connect(path)
        dumps.append(list(c.iterdump()))
        c.close()
    assert dumps[0] == dumps[1]


def test_payer_query_matches_python(db, con):
    df = run_queries(db)["01_denial_rate_by_payer"]
    decided = con.execute("SELECT COUNT(*) FROM claims WHERE status <> 'Pending'").fetchone()[0]
    denied = con.execute("SELECT COUNT(*) FROM denials").fetchone()[0]
    assert (df.decided_claims.sum(), df.denied_claims.sum()) == (decided, denied)


def test_sql_median_matches_python(db, con):
    df = run_queries(db)["02_payment_lag_by_payer"].set_index("payer_name")
    for payer_id, name in con.execute("SELECT payer_id, payer_name FROM payers"):
        days = [r[0] for r in con.execute(
            "SELECT days_to_pay FROM claim_summary WHERE payer_id = ? AND days_to_pay IS NOT NULL",
            (payer_id,))]
        assert df.loc[name, "median_days"] == statistics.median_low(days)


def test_denial_reasons_sum_to_100(db):
    assert run_queries(db)["03_denial_reasons"].cumulative_pct.iloc[-1] == 100
