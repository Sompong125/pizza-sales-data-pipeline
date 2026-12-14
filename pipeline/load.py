"""Load pizza data into PostgreSQL, one month at a time.

- The menu (pizza_types, pizzas) is loaded once, the first time.
- Each month of orders is loaded once. load_log remembers which files
  are done, so running this again skips them (idempotent).
- Each month is one transaction: all of it goes in, or none of it.

After loading, data quality checks run (pipeline/checks.py).
Everything is logged to the screen and to logs/pipeline.log.

Connection settings come from the .env file (never committed).

Run from the repo root:  py pipeline/load.py
"""
import os
from datetime import datetime
from pathlib import Path

import pandas as pd
import psycopg
from dotenv import load_dotenv

from checks import CheckFailed, run_checks
from extract import extract
from log_setup import get_logger
from transform import transform, transform_orders

log = get_logger()

SCHEMA_PATH = "sql/schema.sql"
INCOMING_DIR = Path("data/incoming")


TABLES = ["pizza_types", "pizzas", "orders", "order_details", "load_log"]


def connect():
    # Read POSTGRES_* settings from .env, then connect.
    load_dotenv()
    return psycopg.connect(
        host=os.environ["POSTGRES_HOST"],
        port=os.environ["POSTGRES_PORT"],
        user=os.environ["POSTGRES_USER"],
        password=os.environ["POSTGRES_PASSWORD"],
        dbname=os.environ["POSTGRES_DB"],
        autocommit=True,  # we open transactions ourselves with con.transaction()
    )


def create_tables(con, schema_path=SCHEMA_PATH):
    # CREATE TABLE IF NOT EXISTS: makes missing tables, keeps existing data.
    schema_sql = Path(schema_path).read_text(encoding="utf-8")
    con.execute(schema_sql)


def drop_tables(con):
    # Used by --reset. Children first is not needed: CASCADE handles it.
    con.execute(f"DROP TABLE IF EXISTS {', '.join(TABLES)} CASCADE")
    log.info("reset: dropped all tables")


def insert_rows(con, table, df):
    columns = ", ".join(df.columns)
    placeholders = ", ".join("%s" for _ in df.columns)
    rows = df.itertuples(index=False, name=None)
    with con.cursor() as cur:
        cur.executemany(f"INSERT INTO {table} ({columns}) VALUES ({placeholders})", rows)


def load_menu(con):
    already = con.execute("SELECT COUNT(*) FROM pizza_types").fetchone()[0]
    if already > 0:
        log.info("menu: already loaded, skip")
        return

    clean = transform(extract())
    with con.transaction():  # one transaction
        insert_rows(con, "pizza_types", clean["pizza_types"])
        insert_rows(con, "pizzas", clean["pizzas"])
    log.info("menu: loaded")


def is_loaded(con, file_name):
    row = con.execute("SELECT 1 FROM load_log WHERE file_name = %s", (file_name,)).fetchone()
    return row is not None


def load_month(con, month):
    orders_file = INCOMING_DIR / f"orders_{month}.csv"
    details_file = INCOMING_DIR / f"order_details_{month}.csv"

    if is_loaded(con, orders_file.name):
        log.info("%s already loaded, skip", month)
        return

    orders = transform_orders(pd.read_csv(orders_file))  # order_datetime stays a real datetime
    details = pd.read_csv(details_file)
    now = datetime.now()

    with con.transaction():  # one transaction: commit if everything works, roll back if anything fails
        insert_rows(con, "orders", orders)
        insert_rows(con, "order_details", details)
        con.execute(
            "INSERT INTO load_log (file_name, loaded_at, row_count) VALUES (%s, %s, %s)",
            (orders_file.name, now, len(orders)),
        )
    log.info("%s loaded: %d orders, %d details", month, len(orders), len(details))


def find_months():
    # orders_2015-01.csv -> "2015-01"
    return sorted(path.stem.removeprefix("orders_") for path in INCOMING_DIR.glob("orders_*.csv"))


def count_rows(con):
    return {t: con.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0] for t in TABLES}


def load(reset=False):
    con = connect()
    try:
        if reset:
            drop_tables(con)
        create_tables(con)
        load_menu(con)
        months = find_months()
        if not months:
            log.warning("no monthly files found in %s (run tools/split_months.py?)", INCOMING_DIR)
        for month in months:
            load_month(con, month)
        run_checks(con)
        return count_rows(con)
    finally:
        con.close()


def main(reset=False):
    log.info("pipeline started")
    try:
        counts = load(reset)
    except CheckFailed as error:
        log.error("pipeline stopped: %s", error)
        return 1
    for name, n in counts.items():
        log.info("%s: %d rows", name, n)
    log.info("pipeline finished")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
