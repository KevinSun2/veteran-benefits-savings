"""Recompute numbers the app displays with plain Python loops and compare them with SQL.

Run from the repository root:  uv run python check_numbers.py

Python reads the same CSV files in db/data/ that db/build.py loads into DuckDB,
but it never touches the database, so the two answers are found independently.
"""

import csv
from pathlib import Path

from benefits import compensation_cents, dollars, open_database, search_offers

DATA_FOLDER = Path(__file__).resolve().parent / "db" / "data"


def read_rows(filename):
    rows = []
    with (DATA_FOLDER / filename).open(newline="", encoding="utf-8") as source:
        for row in csv.DictReader(source):
            rows.append(row)
    return rows


def python_offers_in_category(category_name):
    """Loop over offers.csv and keep offers whose category_id points to the chosen category."""
    category_names = {}
    for row in read_rows("categories.csv"):
        category_names[row["category_id"]] = row["name"]
    brand_names = {}
    for row in read_rows("brands.csv"):
        brand_names[row["brand_id"]] = row["name"]
    companies = []
    for offer in read_rows("offers.csv"):
        if category_name == "All categories" or category_names[offer["category_id"]] == category_name:
            companies.append(brand_names[offer["brand_id"]])
    return sorted(companies)


def sql_offers_in_category(connection, category_name):
    """The same answer from the app's SQL join (search_offers in benefits.py)."""
    companies = []
    for row in search_offers(connection, category=category_name):
        companies.append(row["Company"])
    return sorted(companies)


def python_va_estimate(rating, spouse, parents, children):
    """Look up VA's basic rate with a loop, then add the extra amount for each child after the first."""
    total = None
    for row in read_rows("compensation_rates.csv"):
        if (int(row["rating"]) == rating and int(row["spouse"]) == int(spouse)
                and int(row["parents"]) == parents and int(row["has_child"]) == int(children > 0)):
            total = round(float(row["monthly_amount"]) * 100)
    for row in read_rows("child_additions.csv"):
        if int(row["rating"]) == rating and children > 1:
            total += (children - 1) * round(float(row["monthly_amount"]) * 100)
    return total


def python_zip_count():
    """Count distinct ZIP codes in the GeoNames file with a Python set."""
    zips = set()
    for row in read_rows("zip_codes.csv"):
        zips.add(row["zip"])
    return len(zips)


def main():
    connection = open_database()
    results = []

    for category in ("Travel", "All categories"):
        in_python = python_offers_in_category(category)
        in_sql = sql_offers_in_category(connection, category)
        results.append((f"Military discounts, category = {category}: matching offers",
                        len(in_python), len(in_sql), in_python == in_sql))
        if category == "Travel":
            print("Travel companies (Python):", ", ".join(in_python))
            print("Travel companies (SQL):   ", ", ".join(in_sql))

    in_python = python_va_estimate(70, True, 0, 3)
    in_sql = compensation_cents(connection, 70, spouse=True, parents=0, children=3)
    results.append(("VA basic monthly estimate, 70% + spouse + 3 children",
                    dollars(in_python), dollars(in_sql), in_python == in_sql))

    in_python = python_zip_count()
    in_sql = connection.execute("SELECT count(DISTINCT zip) FROM zip_codes").fetchone()[0]
    results.append(("GeoNames ZIP codes loaded", f"{in_python:,}", f"{in_sql:,}", in_python == in_sql))

    print()
    print(f"{'Displayed number':58} {'Python':>12} {'SQL':>12}  Match")
    for label, python_value, sql_value, match in results:
        print(f"{label:58} {python_value!s:>12} {sql_value!s:>12}  {'YES' if match else 'NO'}")
        assert match, label
    print("\nAll recomputed numbers agree with SQL.")


if __name__ == "__main__":
    main()
