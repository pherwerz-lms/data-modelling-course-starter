"""Loads the raw data of the project, builds it with dbt, and writes down what came out.

    python buses.py first     the raw files up to 30 April 2026
    python buses.py second    the raw files up to 30 June 2026
    python buses.py collect   everything from the beginning, and results.json at the end

"collect" deletes the database. Then it loads "first" and builds, loads "second" and builds,
and builds once more without new data. The site checks results.json against your files.
"""

import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

import duckdb

HERE = Path(__file__).resolve().parent
DATABASE = "warehouse.duckdb"
SCHEMA = "analytics"

# If you use your own data, change these eight settings, and nothing below them.
# Each raw table has a list of files in the folder data, and a condition or None.
FIRST = {
    "routes": (["routes_2026-01-01.csv"], None),
    "buses": (["buses.csv"], None),
    "trips": (["trips.csv"], None),
    "tickets": ([f"tickets/tickets_2026-0{month}.csv" for month in range(1, 5)], None),
    "refunds": (["refunds.csv"], "refunded_at < '2026-05-01'"),
}
SECOND = FIRST | {
    "routes": (["routes_2026-05-01.csv"], None),
    "tickets": ([f"tickets/tickets_2026-0{month}.csv" for month in range(1, 7)], None),
    "refunds": (["refunds.csv"], None),
}
FACT = "fct_tickets"
FACT_KEY = "ticket_key"
FACT_AMOUNT = "price"
MART = "mart_daily_route_sales"
HISTORY = "routes_history"
HISTORY_KEY = "route_id"

# Questions whose answers the site compares, if you use the supplied data.
QUESTIONS = {
    "mart": f"SELECT count(*), sum(ticket_count), sum(ticket_sales), sum(refund_amount), sum(net_sales) FROM {SCHEMA}.{MART}",
    "bands": f"SELECT fare_band, sum(ticket_count) FROM {SCHEMA}.{MART} WHERE route_id = 'RT07' GROUP BY fare_band ORDER BY fare_band",
    "unknown_route": f"SELECT sum(ticket_count) FROM {SCHEMA}.{MART} WHERE route_id = 'unknown'",
    "passenger_types": f"SELECT DISTINCT passenger_type FROM {SCHEMA}.{FACT} ORDER BY passenger_type",
    "unknown_bus": f"SELECT count(*) FROM {SCHEMA}.{FACT} JOIN {SCHEMA}.dim_bus USING (bus_key) WHERE bus_id = 'unknown'",
}


def load(batch):
    # dbt has an older DuckDB inside than Python, so the file is made in the older format.
    db = duckdb.connect()
    db.execute(f"ATTACH '{(HERE / DATABASE).as_posix()}' AS warehouse (STORAGE_VERSION 'v1.5.0')")
    db.execute("USE warehouse")
    db.execute("CREATE SCHEMA IF NOT EXISTS raw")
    for table, (files, condition) in batch.items():
        paths = [(HERE / "data" / name).as_posix() for name in files]
        where = f"WHERE {condition}" if condition else ""
        db.execute(f"CREATE OR REPLACE TABLE raw.{table} AS SELECT * FROM read_csv({paths}, header = true, all_varchar = true) {where}")
        print(f"raw.{table}: {db.execute(f'SELECT count(*) FROM raw.{table}').fetchone()[0]} rows")
    db.close()


def ask(db, sql):
    try:
        return [[None if value is None else str(value) for value in row] for row in db.execute(sql).fetchall()]
    except duckdb.Error as error:
        return "error: " + str(error).splitlines()[0]


def build():
    made = HERE / "target" / "run_results.json"
    made.unlink(missing_ok=True)
    code = subprocess.run(["dbt", "build"], cwd=HERE, env={**os.environ, "DO_NOT_TRACK": "1"}).returncode
    ran = json.loads(made.read_text(encoding="utf-8"))["results"] if made.exists() else []
    if not ran:
        sys.exit("dbt could not begin to build. Repair what it says above, then run this program again. results.json was not written.")
    db = duckdb.connect(str(HERE / DATABASE), read_only=True)
    seen = {
        "exit_code": code,
        "nodes": {one["unique_id"]: [one["status"], one.get("failures")] for one in ran},
        "fact": ask(db, f"SELECT count(*), count(DISTINCT {FACT_KEY}), sum({FACT_AMOUNT}) FROM {SCHEMA}.{FACT}"),
        "history": ask(db, f"SELECT count(*), count(DISTINCT {HISTORY_KEY}), count(*) FILTER (WHERE dbt_valid_to IS NULL) FROM {SCHEMA}.{HISTORY}"),
    }
    db.close()
    return seen


def fingerprint(path):
    return hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def own_files():
    """The files of the project that dbt reads, without data and without what dbt makes."""
    folders = ["models", "snapshots", "tests", "macros", "seeds"]
    found = [path for folder in folders for path in (HERE / folder).rglob("*") if path.suffix in (".sql", ".yml", ".yaml", ".csv")]
    found += [HERE / name for name in ("dbt_project.yml", "profiles.yml") if (HERE / name).exists()]
    return {path.relative_to(HERE).as_posix(): fingerprint(path) for path in sorted(found)}


def describe():
    """What dbt knows about the project: the short form of target/manifest.json."""
    manifest = json.loads((HERE / "target" / "manifest.json").read_text(encoding="utf-8"))
    project = manifest["metadata"]["project_name"]
    nodes = {}
    for name, node in manifest["nodes"].items():
        if node["package_name"] != project:
            continue
        config = node.get("config", {})
        nodes[name] = {
            "kind": node["resource_type"],
            "path": node["original_file_path"].replace("\\", "/"),
            "built_as": config.get("materialized"),
            "unique_key": config.get("unique_key"),
            "severity": config.get("severity"),
            "contract": bool((config.get("contract") or {}).get("enforced")),
            "described": bool((node.get("description") or "").strip()),
            "columns": {key: bool((column.get("description") or "").strip()) for key, column in (node.get("columns") or {}).items()},
            "reads": (node.get("depends_on") or {}).get("nodes", []),
            "test": (node.get("test_metadata") or {}).get("name"),
            "test_column": node.get("column_name"),
        }
    return {
        "nodes": nodes,
        "sources": sorted(name for name, source in manifest["sources"].items() if source["package_name"] == project),
        "unit_tests": {name: (one.get("depends_on") or {}).get("nodes", []) for name, one in manifest.get("unit_tests", {}).items()},
        "exposures": {name: (one.get("depends_on") or {}).get("nodes", []) for name, one in manifest.get("exposures", {}).items()},
    }


def collect():
    (HERE / "results.json").unlink(missing_ok=True)
    if (HERE / DATABASE).exists():
        (HERE / DATABASE).unlink()
    rounds = []
    for number, batch in enumerate((FIRST, SECOND, None), start=1):
        print(f"\n== Round {number} of 3")
        if batch:
            load(batch)
        rounds.append(build())
    db = duckdb.connect(str(HERE / DATABASE), read_only=True)
    results = {
        "settings": {"fact": FACT, "fact_key": FACT_KEY, "mart": MART, "history": HISTORY, "raw_tables": sorted(FIRST)},
        "data": {path.relative_to(HERE / "data").as_posix(): fingerprint(path) for path in sorted((HERE / "data").rglob("*.csv"))},
        "files": own_files(),
        "project": describe(),
        "rounds": rounds,
        "mart_columns": ask(db, f"DESCRIBE {SCHEMA}.{MART}"),
        "answers": {name: ask(db, sql) for name, sql in QUESTIONS.items()},
    }
    db.close()
    (HERE / "results.json").write_text(json.dumps(results, indent=1) + "\n", encoding="utf-8")
    print("\nresults.json is written.")
    for number, one in enumerate(rounds, start=1):
        print(f"Round {number}: dbt ended with {one['exit_code']}, the fact (rows, keys, amount) is {one['fact']}")


if __name__ == "__main__":
    work = {"first": lambda: load(FIRST), "second": lambda: load(SECOND), "collect": collect}.get(" ".join(sys.argv[1:]))
    work() if work else print(__doc__)
