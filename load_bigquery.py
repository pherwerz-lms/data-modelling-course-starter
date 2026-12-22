"""Loads the raw files into BigQuery with Google's command bq. Only for module 10.

    python load_bigquery.py          show the commands, run nothing
    python load_bigquery.py run      run them

It needs the Google Cloud CLI, signed in, and a project. Every column is loaded as text.
The first file of a table replaces it, the others are added, so it can be run again.
Load jobs of the shared pool are free of charge, but they count for the storage of the sandbox.
"""

import csv
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent / "delivery"
TABLES = {
    "customers": "customers.csv",
    "products": "products.csv",
    "riders": "riders.csv",
    "orders": "orders/*.csv",
    "order_lines": "order_lines/*.csv",
}


def commands():
    yield ["mk", "--dataset", "--force", "--location=EU", "raw"]
    for table, files in TABLES.items():
        for number, path in enumerate(sorted(HERE.glob(files))):
            with open(path, encoding="utf-8", newline="") as file:
                schema = ",".join(f"{name}:STRING" for name in next(csv.reader(file)))
            how = "--replace" if number == 0 else "--noreplace"
            yield ["load", "--location=EU", how, "--source_format=CSV", "--skip_leading_rows=1", f"raw.{table}", str(path), schema]


def main(words):
    bq = shutil.which("bq")
    if words == ["run"] and bq is None:
        print("The command bq was not found. Install the Google Cloud CLI first.")
        return 1
    for command in commands():
        print("bq", " ".join(command))
        if words == ["run"]:
            subprocess.run([bq, *command], check=True)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
