"""Clean the raw tables so they are ready to load."""
import pandas as pd


def transform_orders(orders):
    orders = orders.copy()

    orders["order_datetime"] = pd.to_datetime(
    orders["date"] + " " + orders["time"], 
    format="%Y-%m-%d %H:%M:%S")
    
    orders = orders[["order_id", "order_datetime"]]

    return orders


def transform(tables):
    clean = dict(tables)
    clean["orders"] = transform_orders(tables["orders"])
    return clean


if __name__ == "__main__":
    from extract import extract

    clean = transform(extract())
    print(clean["orders"].dtypes)
    print(clean["orders"].head())