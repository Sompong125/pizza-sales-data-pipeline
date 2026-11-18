"""Read the raw CSV files into DataFrames."""
from pathlib import Path

import pandas as pd

RAW_FILES = {
    "orders": "ordersd.csv",
    "order_details": "order_details.csv",
    "pizzas": "pizzas.csv",
    "pizza_types": "pizza_types.csv",
}


def extract(raw_dir="data/raw"):
    raw_dir = Path(raw_dir)
    tables = {}

    for name, filename in RAW_FILES.items():
        path = raw_dir / filename

        if not path.exists():   
            raise FileNotFoundError(f"File not found: {path}")

        if name == "pizza_types":   
            df = pd.read_csv(path, encoding="cp1252")
        else:
            df = pd.read_csv(path)

        tables[name] = df

    return tables


if __name__ == "__main__":
    tables = extract()
    for name, df in tables.items():
        print(name, df.shape)