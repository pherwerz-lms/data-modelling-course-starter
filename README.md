# Data engineering 1: the course files

These files belong to the course "Data engineering 1: Modelling and warehouses" by pherwerz. All people, companies, phone numbers and sales in them are invented.

| File or folder | What it is for |
| --- | --- |
| `delivery/` | the raw files of the delivery company in the lessons, January to June 2026. They have faults on purpose. |
| `delivery/later/` | what arrives in July, for module 9 |
| `load_raw.py` | loads the raw files into DuckDB, from module 3 |
| `star_by_hand.sql` | the star schema of modules 4 and 5, in plain SQL |
| `stages/` | the dbt project as it is after each part of the course |
| `use_stage.py` | copies one stage into your folder, if yours does not work: `python use_stage.py 3` |
| `load_bigquery.py` | loads the raw files into the BigQuery sandbox, for module 10 |
| `buses/`, `project/` | the raw files and the program for the project |
| `SHA256SUMS.txt` | the fingerprints of all data files |

You need Python 3.13, `duckdb==2.0.1`, `duckdb-cli==2.0.1` and `dbt==2.0.20`. Lesson "Setting up: DuckDB and the course data" shows how to install them.

## Licence

The code and the invented data in this repository are under the MIT licence: see `LICENSE`. You may copy, change and publish them, as long as the notice stays.
