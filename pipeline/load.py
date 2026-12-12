"""Load the cleaned tables into a SQLite database."""
import sqlite3
from pathlib import Path

DB_PATH = "data/pizza.db"
SCHEMA_PATH = "sql/schema.sql"

# Parents before children, so every foreign key has something to point to.
LOAD_ORDER = ["pizza_types", "pizzas", "orders", "order_details"]

def connect(db_path=DB_PATH):
    con = sqlite3.connect(db_path)
    con.execute("PRAGMA foreign_keys = ON")
    return con


def reset_schema(con, schema_path=SCHEMA_PATH):
    # Drop children before parents (the reverse of LOAD_ORDER).
    for table in reversed(LOAD_ORDER):
        con.execute(f"DROP TABLE IF EXISTS {table}")

    schema_sql = Path(schema_path).read_text(encoding="utf-8")
    con.executescript(schema_sql)


def to_db_format(name, df):
    # SQLite has no date type: write datetimes as text in an explicit format.
    if name == "orders":
        df = df.copy()
        df["order_datetime"] = df["order_datetime"].dt.strftime("%Y-%m-%d %H:%M:%S")
    return df


def load(clean, db_path=DB_PATH, schema_path=SCHEMA_PATH):
    con = connect(db_path)
    try:
        reset_schema(con, schema_path)

        for name in LOAD_ORDER:
            df = to_db_format(name, clean[name])
            # "append" keeps the tables from schema.sql.
            df.to_sql(name, con, if_exists="append", index=False)

        counts = {}
        for name in LOAD_ORDER:
            counts[name] = con.execute(f"SELECT COUNT(*) FROM {name}").fetchone()[0]
        return counts
    finally:
        con.close()


if __name__ == "__main__":
    from extract import extract
    from transform import transform

    counts = load(transform(extract()))
    for name, n in counts.items():
        print(name, n)
