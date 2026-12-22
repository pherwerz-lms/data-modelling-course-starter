"""Loads the raw files of the delivery company into the schema raw of delivery.duckdb.

    python load_raw.py                  all files up to 30 June 2026
    python load_raw.py day 2026-07-01   the orders of one more day
    python load_raw.py customers        the customers as they were on 2 July 2026

Every command can be run again: it replaces what it loaded the last time.
"""

import sys
from pathlib import Path

import duckdb

HERE = Path(__file__).resolve().parent


def connect():
    # dbt 2.0 has DuckDB 1.5 inside. It cannot read a file in the format of DuckDB 2.0,
    # so a new file is made in the older format, which both can read.
    db = duckdb.connect()
    db.execute(f"ATTACH '{(HERE / 'delivery.duckdb').as_posix()}' AS delivery (STORAGE_VERSION 'v1.5.0')")
    db.execute("USE delivery")
    db.execute("CREATE SCHEMA IF NOT EXISTS raw")
    return db


def read(files):
    # Every column stays text. Types are given in the staging models.
    return f"read_csv('{(HERE / 'delivery' / files).as_posix()}', header = true, all_varchar = true)"


def count(db, table):
    print(f"raw.{table}: {db.execute(f'SELECT count(*) FROM raw.{table}').fetchone()[0]} rows")


def load_all(db):
    for table, files in {
        "customers": "customers.csv",
        "products": "products.csv",
        "riders": "riders.csv",
        "orders": "orders/*.csv",
        "order_lines": "order_lines/*.csv",
    }.items():
        db.execute(f"CREATE OR REPLACE TABLE raw.{table} AS SELECT * FROM {read(files)}")
        count(db, table)


def load_day(db, day):
    orders, lines = read(f"later/orders_{day}.csv"), read(f"later/order_lines_{day}.csv")
    db.execute("BEGIN")
    db.execute(f"DELETE FROM raw.order_lines WHERE order_id IN (SELECT id FROM {orders})")
    db.execute(f"DELETE FROM raw.orders WHERE id IN (SELECT id FROM {orders})")
    db.execute(f"INSERT INTO raw.orders SELECT * FROM {orders}")
    db.execute(f"INSERT INTO raw.order_lines SELECT * FROM {lines}")
    db.execute("COMMIT")
    count(db, "orders")
    count(db, "order_lines")


def main(words):
    db = connect()
    if not words:
        load_all(db)
    elif words[0] == "day" and len(words) == 2:
        load_day(db, words[1])
    elif words == ["customers"]:
        db.execute(f"CREATE OR REPLACE TABLE raw.customers AS SELECT * FROM {read('later/customers_2026-07-02.csv')}")
        count(db, "customers")
    else:
        print(__doc__)
    db.close()


if __name__ == "__main__":
    main(sys.argv[1:])
