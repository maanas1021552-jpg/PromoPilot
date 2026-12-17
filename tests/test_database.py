"""Integration checks against the full archive. Run after python -m src.database."""
import os
from decimal import Decimal

import pytest

from src.database import SQL, connect

pytestmark = pytest.mark.skipif(os.getenv("PROMOPILOT_DB_TESTS") != "1",
                                reason="Requires loaded local PromoPilot PostgreSQL")


@pytest.fixture(scope="module")
def db():
    with connect() as conn:
        conn.execute("SET TRANSACTION READ ONLY")
        yield conn


def query(db, name):
    return db.execute((SQL / f"{name}.sql").read_text()).fetchall()


def test_basket_metrics(db):
    assert query(db, "kpis") == [(2595732, 276484, 2500, Decimal("8057463.08"), Decimal("29.14"))]


def test_department_reconciliation(db):
    rows = query(db, "departments")
    assert rows[0][:2] == ("GROCERY", Decimal("4093814.14"))
    assert sum(row[1] for row in rows) == Decimal("8057463.08")


def test_weekly_window(db):
    rows = query(db, "weekly")
    assert len(rows) == 102
    assert rows[0][3] is None
    peak = max(rows, key=lambda row: row[2])
    assert (peak[0], peak[2]) == (92, Decimal("113192.87"))
    expected_change = 100 * (rows[1][2] - rows[0][2]) / rows[0][2]
    assert rows[1][3] == round(expected_change, 2)
    assert sum(row[2] for row in rows) == Decimal("8057463.08")


def test_promotion_coverage_preserves_lines(db):
    rows = query(db, "coverage")
    assert [row[0] for row in rows] == [False, True]
    assert sum(row[1] for row in rows) == 2595732
    assert sum(row[2] for row in rows) == Decimal("8057463.08")


def test_relationships(db):
    for table, expected in {"assignment": 7208, "campaign_desc": 30, "eligible_product": 119384,
                            "coupon_redempt": 2318, "causal_data": 36786524,
                            "product": 92353}.items():
        assert db.execute(f"SELECT count(*) FROM retail.{table}").fetchone() == (expected,)
    assert db.execute("""SELECT count(*), count(d.household_key) FROM retail.household h
                         LEFT JOIN retail.hh_demographic d USING (household_key)""").fetchone() == (2500, 801)
