"""Data quality checks, run after every load.

Each check returns a list of problems. An empty list means the check passed.
"""
from log_setup import get_logger

log = get_logger()

EXPECTED_START = "2015-01-01 00:00:00"
EXPECTED_END = "2016-01-01 00:00:00"  # orders must be before this


class CheckFailed(Exception):
    pass


def check_foreign_keys(con):
    # 1. No row points to something that does not exist
    rows = con.execute("PRAGMA foreign_key_check").fetchall()
    return [f"table {table} row {rowid} points to missing {parent}" for table, rowid, parent, _ in rows]


def check_orders_have_pizzas(con):
    # 2. Every order has at least one order_details row
    rows = con.execute("""
        SELECT o.order_id
        FROM orders AS o
        LEFT JOIN order_details AS d ON o.order_id = d.order_id
        WHERE d.order_id IS NULL
    """).fetchall()
    return [f"order {order_id} has no pizzas" for (order_id,) in rows]


def check_load_log_counts(con):
    # 3. Orders per month match what load_log recorded
    logged = {
        file_name.removeprefix("orders_").removesuffix(".csv"): row_count
        for file_name, row_count in con.execute("SELECT file_name, row_count FROM load_log")
    }
    actual = dict(con.execute("""
        SELECT substr(order_datetime, 1, 7) AS month, COUNT(*)
        FROM orders
        GROUP BY month
    """).fetchall())

    problems = []
    for month in sorted(set(logged) | set(actual)):
        if logged.get(month) != actual.get(month):
            problems.append(f"{month}: load_log says {logged.get(month)}, orders table has {actual.get(month)}")
    return problems


def check_dates_in_range(con):
    # 4. Every order date is inside the expected period
    rows = con.execute("""
        SELECT order_id, order_datetime
        FROM orders
        WHERE order_datetime < ? OR order_datetime >= ?
    """, (EXPECTED_START, EXPECTED_END)).fetchall()
    return [f"order {order_id} has date {when}" for order_id, when in rows]


def check_unsold_pizzas(con):
    # 5. Menu items never sold (a warning, not an error)
    rows = con.execute("""
        SELECT p.pizza_id
        FROM pizzas AS p
        LEFT JOIN order_details AS d ON p.pizza_id = d.pizza_id
        WHERE d.pizza_id IS NULL
    """).fetchall()
    return [pizza_id for (pizza_id,) in rows]


ERROR_CHECKS = [
    ("foreign keys", check_foreign_keys),
    ("every order has pizzas", check_orders_have_pizzas),
    ("load_log counts", check_load_log_counts),
    ("dates in range", check_dates_in_range),
]


def run_checks(con):
    failed = 0
    for name, check in ERROR_CHECKS:
        problems = check(con)
        if problems:
            failed += 1
            log.error("check failed: %s (%d problems)", name, len(problems))
            for problem in problems[:5]:  # show the first 5 only
                log.error("  %s", problem)
        else:
            log.info("check passed: %s", name)

    unsold = check_unsold_pizzas(con)
    if unsold:
        log.warning("%d menu items never sold: %s", len(unsold), ", ".join(unsold))

    if failed:
        raise CheckFailed(f"{failed} data quality checks failed")
