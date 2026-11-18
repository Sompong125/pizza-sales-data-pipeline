# Pizza Sales Data Pipeline

An end-to-end data pipeline that turns a year of raw pizza restaurant sales CSVs into a clean, query-ready database, then uses SQL to answer business questions for the restaurant.

> 🚧 **Work in progress.** This is a learning project. See [Project Status](#project-status) for what is done.

## Architecture

```
data/raw/*.csv ──► extract ──► transform ──► load ──► SQLite database ──► SQL analysis
  (4 tables)                   (clean +                (PostgreSQL in
                                validate)                a later stage)
```

## Tech Stack

- **Python** (pandas) for extract and transform
- **SQLite** as the first database, **PostgreSQL + Docker** planned
- **SQL** for analysis
- **Git / GitHub** for version control

## Project Structure

```
pizza-sales-data-pipeline/
├── data/
│   ├── raw/            # original CSV files (never edited)
│   └── incoming/       # monthly order files for incremental loading
├── pipeline/
│   ├── extract.py      # read raw files
│   ├── transform.py    # clean data
│   ├── load.py         # write to the database
│   └── checks.py       # data quality checks
├── sql/
│   └── schema.sql      # table definitions
├── notebooks/
│   ├── 01_exploration.ipynb
│   └── 02_analysis.ipynb
├── run_pipeline.py     # run the whole pipeline with one command
└── README.md
```

## How to Run

```bash
pip install -r requirements.txt
python run_pipeline.py    # coming soon
```

## Data Source

**Pizza Place Sales** from the [Maven Analytics Data Playground](https://mavenanalytics.io/data-playground/pizza-place-sales). Original source: Vincent Arel-Bundock (Rdatasets). License: Public Domain.

One year (2015) of sales from a fictional pizza restaurant, in four tables:

| Table | Rows | Contents |
|---|---|---|
| `orders` | 21,350 | order ID, date, time |
| `order_details` | 48,620 | which pizza and how many in each order |
| `pizzas` | 96 | size and price of each pizza |
| `pizza_types` | 32 | name, category, ingredients |

```
order_details.order_id  → orders.order_id
order_details.pizza_id  → pizzas.pizza_id
pizzas.pizza_type_id    → pizza_types.pizza_type_id
```

## Data Quality Findings

Issues found while exploring the raw data, and how the pipeline handles them:

| Finding | Handling |
|---|---|
| `date` and `time` are stored as text | Convert to date/time types |
| `pizza_types.csv` is not UTF-8 (one ingredient shows a broken character) | Read with `cp1252` encoding |
| 7 days of 2015 have no orders (24–25 Sep, four Mondays in Oct, 25 Dec) | Keep as is; daily averages use the 358 days with orders, not 365 |
| 5 menu items were never sold | Keep them; "worst seller" queries use `LEFT JOIN` from the menu |
| Rows ≠ pizzas: 48,620 rows but 49,574 pizzas (some rows have quantity > 1) | Count pizzas with `SUM(quantity)`, not `COUNT(*)` |
| The dataset page lists "499 records, 25 fields", which does not match the files | Trust the data, not the label |

## Business Questions

From the Maven Pizza Challenge and the Data Playground:

1. What days and times is the restaurant busiest?
2. How many pizzas are made during peak periods?
3. What are the best and worst selling pizzas?
4. What is the average order value?
5. How well is the restaurant using its seating capacity (15 tables, 60 seats)?
6. How much revenue did the restaurant make, and is there seasonality?
7. Which pizzas should come off the menu, and what promotions could help?

**Answers so far**

- **Busiest day:** Friday, about 71 orders per open day. Quietest is Sunday, about 50. (Averages use days the restaurant had orders, so months and weekdays with missing days are compared fairly.)

## Project Status

**Part A: Data Engineering (main goal)**

| Stage | Description | Status |
|---|---|---|
| A0 | Project structure | ⬜ |
| A1 | Explore the raw data | ✅ |
| A2 | Transform: cleaning functions | ⬜ |
| A3 | Load: schema with primary and foreign keys, into SQLite | ⬜ |
| A4 | Incremental load: add orders month by month, safe to re-run | ⬜ |
| A5 | Automated data quality checks and logging | ⬜ |
| A6 | One-command run | ⬜ |
| A7 | Move to PostgreSQL + Docker | ⬜ |

**Part B: Analysis (secondary goal)**: answer the 7 business questions with SQL. ⬜

## What I Learned

<!-- Fill this in as you go. Write in your own words. -->