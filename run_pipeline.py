"""Run the whole pipeline with one command.

Usage (from anywhere):
    python run_pipeline.py            load new monthly files, then run checks
    python run_pipeline.py --split    first create monthly files from data/raw
    python run_pipeline.py --reset    first delete data/pizza.db and start fresh

Flags can be combined:  python run_pipeline.py --reset --split
"""
import argparse
import os
import sys
from pathlib import Path

# Work from the project folder, so relative paths like data/raw always work.
PROJECT_DIR = Path(__file__).resolve().parent
os.chdir(PROJECT_DIR)
sys.path.insert(0, str(PROJECT_DIR / "pipeline"))
sys.path.insert(0, str(PROJECT_DIR / "tools"))

import load  # noqa: E402
from log_setup import get_logger  # noqa: E402
from split_months import split_months  # noqa: E402

log = get_logger()


def parse_args():
    parser = argparse.ArgumentParser(description="Pizza sales data pipeline")
    parser.add_argument("--split", action="store_true", help="create monthly files from data/raw first")
    parser.add_argument("--reset", action="store_true", help="delete the database and start fresh")
    return parser.parse_args()


def main():
    args = parse_args()

    if args.reset:
        db = Path(load.DB_PATH)
        if db.exists():
            db.unlink()
            log.info("reset: deleted %s", db)

    if args.split:
        log.info("split: creating monthly files in data/incoming")
        split_months()

    return load.main()


if __name__ == "__main__":
    raise SystemExit(main())
