# Pizza Sales Data Pipeline

A data pipeline that loads a year of pizza restaurant sales into a PostgreSQL database (running in Docker), one month at a time, then uses SQL to answer business questions for the restaurant.

> 🚧 **Work in progress.** This is a learning project. See [Project Status](#project-status).

## Architecture

```
data/raw/pizzas.csv, pizza_types.csv ──────────────┐
                                                    ├─► transform ─► load ─► PostgreSQL (Docker) ─► SQL analysis
data/incoming/orders_YYYY-MM.csv (one per month) ──┘                  │
                                                                      └─ load_log: which months are already loaded
```

- **Menu** (`pizza_types`, `pizzas`) is loaded once, the first time.
- **Orders** arrive as one file per month. Each month is loaded once and recorded in `load_log`.
- **Re-running is safe:** months already in `load_log` are skipped, so data is never duplicated.
- **Each month is one transaction:** either the whole month is loaded, or none of it.
- **After loading, data quality checks run.** If one fails, the pipeline stops with an error.

## Tech Stack

- **Python** (pandas) for extract and transform
- **PostgreSQL 17** as the database, running in **Docker** (docker compose)
- **psycopg** to connect Python to PostgreSQL
- **SQL** for analysis
- **Git / GitHub** with feature branches and pull requests

## Project Structure

```
pizza-sales-data-pipeline/
├── data/
│   ├── raw/            # original CSV files (never edited)
│   └── incoming/       # monthly order files (created by tools/split_months.py)
├── pipeline/
│   ├── extract.py      # read raw files
│   ├── transform.py    # clean data
│   ├── load.py         # load into PostgreSQL month by month
│   ├── checks.py       # data quality checks
│   └── log_setup.py    # logging to screen and logs/pipeline.log
├── tools/
│   └── split_months.py # split the yearly orders into monthly files
├── sql/
│   └── schema.sql      # table definitions
├── notebooks/
│   ├── 01_exploration.ipynb
│   └── 02_analysis.ipynb
├── logs/               # pipeline.log (created when the pipeline runs)
├── docker-compose.yml  # PostgreSQL container
├── .env.example        # database settings template (copy to .env)
├── run_pipeline.py     # run everything with one command
└── README.md
```

## How to Run

Requires [Docker Desktop](https://www.docker.com/products/docker-desktop/) and Python 3.12.

```bash
# 1. Database settings: copy the template, then set your own password in .env
cp .env.example .env

# 2. Start PostgreSQL in Docker
docker compose up -d

# 3. Install Python packages
pip install -r requirements.txt

# First run: create the monthly files and build the database
python run_pipeline.py --split

# Later runs: load only new monthly files (already loaded months are skipped)
python run_pipeline.py

# Start again from empty tables
python run_pipeline.py --reset --split
```

On Windows, use `py` instead of `python` if `python` does not run, and `copy` instead of `cp`.

`.env` holds the database password, so it is in `.gitignore` and never committed. Only `.env.example` (with a placeholder password) is in the repo.

To look inside the database:

```bash
docker compose exec db psql -U pizza -d pizza -c "SELECT COUNT(*) FROM orders;"
```

Data is kept in a Docker volume, so it survives `docker compose down` and restarts.

`run_pipeline.py` works from any folder. It exits with code 1 if a data quality check fails, so a scheduler can tell that the run failed.

## Data Quality Checks and Logging

After every load, `pipeline/checks.py` checks the database. If any **error** check fails, the pipeline stops.

Foreign keys do not need a separate check: PostgreSQL rejects a row that points to a missing order or pizza at insert time, and the whole month is rolled back.

| Check | Level |
|---|---|
| Every order has at least one pizza | Error |
| Orders per month match the counts recorded in `load_log` | Error |
| Every order date is inside 2015 | Error |
| Menu items that were never sold | Warning |
| No monthly files found in `data/incoming/` | Warning |

Every run is logged to the screen and to `logs/pipeline.log` with time and level:

```
2026-12-14 22:00:30 INFO    check passed: dates in range
2026-12-14 22:00:30 ERROR   check failed: every order has pizzas (1 problems)
2026-12-14 22:00:30 ERROR   pipeline stopped: 3 data quality checks failed
```

## Database Schema

```
orders (order_id PK, order_datetime)
   ▲
   │ order_id
order_details (order_details_id PK, order_id FK, pizza_id FK, quantity)
   │ pizza_id
   ▼
pizzas (pizza_id PK, pizza_type_id FK, size, price_cents)
   │ pizza_type_id
   ▼
pizza_types (pizza_type_id PK, name, category, ingredients)

load_log (file_name PK, loaded_at, row_count)
```

Design choices:

- **Real types:** `order_datetime` and `loaded_at` are `TIMESTAMP`, so a value that is not a date is rejected.
- **Foreign keys are enforced:** an order line cannot point to a pizza or order that does not exist.
- **`CHECK` rules:** `size` must be S, M, L, XL or XXL; `category` must be one of four; `quantity` and `price_cents` must be greater than 0.
- **Money is stored in cents** (`price_cents`, an integer) to avoid floating-point rounding errors when adding up revenue.

## Data Source

**Pizza Place Sales** from the [Maven Analytics Data Playground](https://mavenanalytics.io/data-playground/pizza-place-sales). Original source: Vincent Arel-Bundock (Rdatasets). License: Public Domain.

One year (2015) of sales from a fictional pizza restaurant, in four tables:

| Table | Rows | Contents |
|---|---|---|
| `orders` | 21,350 | order ID, date, time |
| `order_details` | 48,620 | which pizza and how many in each order |
| `pizzas` | 96 | size and price of each pizza |
| `pizza_types` | 32 | name, category, ingredients |

## Data Quality Findings

Issues found while exploring the raw data, and how the pipeline handles them:

| Finding | Handling |
|---|---|
| `date` and `time` are stored as text | Combined into one `order_datetime` with an explicit format |
| `pizza_types.csv` is not UTF-8 (one ingredient shows a broken character) | Read with `cp1252` encoding |
| Prices are decimals (e.g. 16.75) | Stored as integer cents (1675) |
| 7 days of 2015 have no orders (24–25 Sep, four Mondays in Oct, 25 Dec) | Kept as is; daily averages use the 358 days with orders, not 365 |
| 5 menu items were never sold | Kept; "worst seller" queries use `LEFT JOIN` from the menu |
| Rows ≠ pizzas: 48,620 rows but 49,574 pizzas (some rows have quantity > 1) | Count pizzas with `SUM(quantity)`, not `COUNT(*)` |
| The dataset page lists "499 records, 25 fields", which does not match the files | Trust the data, not the label |

## Business Questions

1. What days and times is the restaurant busiest?
2. How many pizzas are made during peak periods?
3. What are the best and worst selling pizzas?
4. What is the average order value?
5. How well is the restaurant using its seating capacity (15 tables, 60 seats)?
6. How much revenue did the restaurant make, and is there seasonality?
7. Which pizzas should come off the menu, and what promotions could help?

**Answers so far**

- **Busiest day:** Friday, about 71 orders per open day. Quietest is Sunday, about 50.
- **Best sellers** (pizzas sold in 2015):

  | Pizza | Pizzas sold |
  |---|---|
  | The Classic Deluxe Pizza | 2,453 |
  | The Barbecue Chicken Pizza | 2,432 |
  | The Hawaiian Pizza | 2,422 |
  | The Pepperoni Pizza | 2,418 |
  | The Thai Chicken Pizza | 2,371 |

- **Revenue in 2015:** $817,860.05

## Project Status

**Part A: Data Engineering (main goal)**

| Stage | Description | Status |
|---|---|---|
| A0 | Project structure | ✅ |
| A1 | Explore the raw data | ✅ |
| A2 | Extract and transform | ✅ |
| A3 | Schema with keys and rules; load into SQLite (first version) | ✅ |
| A4 | Incremental load by month, safe to re-run | ✅ |
| A5 | Automated data quality checks and logging | ✅ |
| A6 | One-command run | ✅ |
| A7 | Move to PostgreSQL + Docker | ✅ |

**Part B: Analysis (secondary goal):** answer the 7 business questions with SQL. 🔄

## What I Learned

<!-- Fill this in as you go. Write in your own words. -->
