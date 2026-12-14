"""Load pizza data into SQLite, one month at a time.

- The menu (pizza_types, pizzas) is loaded once, the first time.
- Each month of orders is loaded once. load_log remembers which files
  are done, so running this again skips them (idempotent).
- Each month is one transaction: all of it goes in, or none of it.

After loading, data quality checks run (pipeline/checks.py).
Everything is logged to the screen and to logs/pipeline.log.

Run from the repo root:  py pipeline/load.py
"""
import sqlite3
from datetime import datetime
from pathlib import Path

import pandas as pd

from checks import CheckFailed, run_checks
from extract import extract
from log_setup import get_logger
from transform import transform, transform_orders

log = get_logger()

DB_PATH = "data/pizza.db"
SCHEMA_PATH = "sql/schema.sql"
INCOMING_DIR = Path("data/incoming")


def connect(db_path=DB_PATH):
    con = sqlite3.connect(db_path)
    con.execute("PRAGMA foreign_keys = ON")
    return con


def create_tables(con, schema_path=SCHEMA_PATH):
    # CREATE TABLE IF NOT EXISTS: makes missing tables, keeps existing data.
    schema_sql = Path(schema_path).read_text(encoding="utf-8")
    con.executescript(schema_sql)


def insert_rows(con, table, df):
    columns = ", ".join(df.columns)
    placeholders = ", ".join("?" for _ in df.columns)
    rows = df.itertuples(index=False, name=None)
    con.executemany(f"INSERT INTO {table} ({columns}) VALUES ({placeholders})", rows)


def load_menu(con):
    already = con.execute("SELECT COUNT(*) FROM pizza_types").fetchone()[0]
    if already > 0:
        log.info("menu: already loaded, skip")
        return

    clean = transform(extract())
    with con:  # one transaction
        insert_rows(con, "pizza_types", clean["pizza_types"])
        insert_rows(con, "pizzas", clean["pizzas"])
    log.info("menu: loaded")


def is_loaded(con, file_name):
    row = con.execute("SELECT 1 FROM load_log WHERE file_name = ?", (file_name,)).fetchone()
    return row is not None


def load_month(con, month):
    orders_file = INCOMING_DIR / f"orders_{month}.csv"
    details_file = INCOMING_DIR / f"order_details_{month}.csv"

    if is_loaded(con, orders_file.name):
        log.info("%s already loaded, skip", month)
        return

    orders = transform_orders(pd.read_csv(orders_file))
    orders["order_datetime"] = orders["order_datetime"].dt.strftime("%Y-%m-%d %H:%M:%S")
    details = pd.read_csv(details_file)
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    with con:  # one transaction: commit if everything works, roll back if anything fails
        insert_rows(con, "orders", orders)
        insert_rows(con, "order_details", details)
        con.execute(
            "INSERT INTO load_log (file_name, loaded_at, row_count) VALUES (?, ?, ?)",
            (orders_file.name, now, len(orders)),
        )
    log.info("%s loaded: %d orders, %d details", month, len(orders), len(details))


def find_months():
    # orders_2015-01.csv -> "2015-01"
    return sorted(path.stem.removeprefix("orders_") for path in INCOMING_DIR.glob("orders_*.csv"))


def count_rows(con):
    tables = ["pizza_types", "pizzas", "orders", "order_details", "load_log"]
    return {t: con.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0] for t in tables}


def load():
    con = connect()
    try:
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


def main():
    log.info("pipeline started")
    try:
        counts = load()
    except CheckFailed as error:
        log.error("pipeline stopped: %s", error)
        return 1
    for name, n in counts.items():
        log.info("%s: %d rows", name, n)
    log.info("pipeline finished")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
