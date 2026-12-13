"""Split the raw yearly orders into one pair of files per month.

This simulates new order files arriving each month in data/incoming/.
Run once from the repo root:  py tools/split_months.py
"""
from pathlib import Path

import pandas as pd

RAW_DIR = Path("data/raw")
INCOMING_DIR = Path("data/incoming")


def split_months():
    orders = pd.read_csv(RAW_DIR / "orders.csv")
    order_details = pd.read_csv(RAW_DIR / "order_details.csv")

    # "2015-01-01" -> "2015-01"
    orders["month"] = orders["date"].str[:7]

    for month, month_orders in orders.groupby("month"):
        month_details = order_details[order_details["order_id"].isin(month_orders["order_id"])]

        month_orders.drop(columns="month").to_csv(INCOMING_DIR / f"orders_{month}.csv", index=False)
        month_details.to_csv(INCOMING_DIR / f"order_details_{month}.csv", index=False)

        print(month, len(month_orders), "orders,", len(month_details), "details")


if __name__ == "__main__":
    split_months()
