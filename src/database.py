"""Refresh the dedicated local PromoPilot database from the Phase 1 archive."""
import csv
from decimal import Decimal

import psycopg

from .data import RAW, ROOT

SQL = ROOT / "sql"


def connect():
    return psycopg.connect(host=str(ROOT / "data/processed/socket"), port=5432,
                           user="promopilot", dbname="promopilot")


def copy_table(cur, name):
    # Names are fixed by refresh(). COPY is positional, so reject reordered headers.
    cur.execute(f"SELECT * FROM {name} LIMIT 0")
    columns = [column.name for column in cur.description]
    with (RAW / f"{name}.csv").open("rb") as source:
        header = next(csv.reader([source.readline().decode("utf-8-sig")]))
        if [field.lower() for field in header] != columns:
            raise ValueError(f"Unexpected header for {name}: {header}")
        with cur.copy(f"COPY {name} FROM STDIN WITH (FORMAT csv)") as stream:
            while chunk := source.read(1024 * 1024):
                stream.write(chunk)
    print(name, cur.rowcount, flush=True)


def refresh():
    with connect() as conn, conn.cursor() as cur:
        cur.execute((SQL / "schema.sql").read_text())
        for name in ("product", "campaign_desc", "campaign_table", "coupon", "transaction_data"):
            copy_table(cur, name)
        cur.execute((SQL / "transform.sql").read_text())
        for name in ("hh_demographic", "coupon_redempt", "causal_data"):
            copy_table(cur, name)
        cur.execute((SQL / "finalize.sql").read_text())
        cur.execute("SELECT count(*), sum(sales_value) FROM sales")
        if cur.fetchone() != (2595732, Decimal("8057463.08")):
            raise ValueError("Sales failed Phase 1 reconciliation")
        cur.execute("""SELECT EXISTS (SELECT FROM campaign_table JOIN campaign_desc d USING (campaign)
                       WHERE campaign_table.description <> d.description)
                       OR EXISTS (SELECT FROM coupon_redempt JOIN campaign_desc USING (campaign)
                       WHERE day NOT BETWEEN start_day AND end_day)""")
        if cur.fetchone()[0]:
            raise ValueError("Campaign description or redemption date mismatch")
    print("Refresh committed to PostgreSQL")


if __name__ == "__main__":
    refresh()
