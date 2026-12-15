"""Split my reviewed list of military discounts into three linked tables.

Run from the repository root:  uv run python db/make_data.py
Then rebuild the database:     uv run python db/build.py

Input:  db/data/discounts.csv  (23 offers I reviewed on each provider's public page)
Output: db/data/categories.csv, db/data/brands.csv and db/data/offers.csv

Each company and category gets an ID number the first time it appears in the
list. offers.csv stores those numbers (brand_id, category_id), and the app's SQL
join uses them to put each offer back together with its company and category.
"""

import csv
from pathlib import Path

DATA_FOLDER = Path(__file__).resolve().parent / "data"


def read_discounts():
    """Read every row of the reviewed discount list."""
    rows = []
    with (DATA_FOLDER / "discounts.csv").open(newline="", encoding="utf-8") as source:
        for row in csv.DictReader(source):
            rows.append(row)
    return rows


def number_names(discounts, column):
    """Give each new name in one column the next ID number, in the order it first appears."""
    ids = {}
    for row in discounts:
        name = row[column]
        if name not in ids:
            ids[name] = len(ids) + 1
    return ids


def write_csv(filename, columns, rows):
    """Write a list of dicts to db/data/<filename> with the given column order."""
    # newline="" prevents blank lines between rows on Windows.
    with (DATA_FOLDER / filename).open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=columns)
        writer.writeheader()
        writer.writerows(rows)
    print(f"{filename}: {len(rows)} rows")


def make_catalog_tables():
    """Write categories.csv, brands.csv and offers.csv from discounts.csv."""
    discounts = read_discounts()
    category_ids = number_names(discounts, "category")
    brand_ids = number_names(discounts, "company")

    category_rows = []
    for name, category_id in category_ids.items():
        category_rows.append({"category_id": category_id, "name": name})
    brand_rows = []
    for name, brand_id in brand_ids.items():
        brand_rows.append({"brand_id": brand_id, "name": name})

    offer_rows = []
    for row in discounts:
        offer_rows.append({
            "offer_id": len(offer_rows) + 1,
            "brand_id": brand_ids[row["company"]],
            "category_id": category_ids[row["category"]],
            "description": row["offer"],
            "eligibility": row["eligibility"],
            "verification": row["verification"],
            "source_url": row["source_url"],
            "checked_on": row["checked_on"],
        })

    write_csv("categories.csv", ["category_id", "name"], category_rows)
    write_csv("brands.csv", ["brand_id", "name"], brand_rows)
    write_csv("offers.csv", ["offer_id", "brand_id", "category_id", "description",
                             "eligibility", "verification", "source_url", "checked_on"], offer_rows)
    print(f"Read {len(discounts)} reviewed offers; skipped 0.")


if __name__ == "__main__":
    make_catalog_tables()
