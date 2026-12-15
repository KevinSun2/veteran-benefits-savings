"""Build my DuckDB database, db/database.duckdb, from the files in db/data/.

Run from the repository root:  uv run python db/build.py

The database file is deleted and rebuilt every time, and it is never committed
(.gitignore excludes *.duckdb). To change the data, change the files in db/data/
or the scripts that write them (fetch_zip_codes.py and make_data.py).

Tables:
  compensation_rates  VA basic monthly rates, from VA's published 2027 rate table
  child_additions     VA's added amount for each extra child under 18
  categories          spending categories in my discount directory
  brands              companies in my discount directory
  offers              23 reviewed military discount offers, linked to a brand and a category
  zip_codes           real data: GeoNames ZIP codes and their states, saved by fetch_zip_codes.py
"""

import csv
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path

import duckdb
import polars as pl

DB_FOLDER = Path(__file__).resolve().parent
DATA_FOLDER = DB_FOLDER / "data"
DATABASE = DB_FOLDER / "database.duckdb"


def dollars_to_cents(text):
    """Turn a dollar amount such as "186.92" into 18692 cents without rounding errors."""
    cents = (Decimal(text) * 100).quantize(Decimal("1"), rounding=ROUND_HALF_UP)
    return int(cents)


def read_csv_rows(filename):
    """Read one CSV file from db/data/ as a list of dicts."""
    rows = []
    with (DATA_FOLDER / filename).open(newline="", encoding="utf-8") as source:
        for row in csv.DictReader(source):
            rows.append(row)
    return rows


def create_tables(con):
    """Create the six empty tables. PRIMARY KEY, REFERENCES and CHECK reject bad rows."""
    con.execute("""
        CREATE TABLE compensation_rates (
            rating INTEGER NOT NULL CHECK (rating BETWEEN 0 AND 100),
            spouse INTEGER NOT NULL CHECK (spouse IN (0, 1)),
            parents INTEGER NOT NULL CHECK (parents IN (0, 1, 2)),
            has_child INTEGER NOT NULL CHECK (has_child IN (0, 1)),
            monthly_cents INTEGER NOT NULL CHECK (monthly_cents >= 0),
            PRIMARY KEY (rating, spouse, parents, has_child)
        )
    """)
    con.execute("""
        CREATE TABLE child_additions (
            rating INTEGER PRIMARY KEY,
            monthly_cents INTEGER NOT NULL CHECK (monthly_cents >= 0)
        )
    """)
    con.execute("""
        CREATE TABLE categories (
            category_id INTEGER PRIMARY KEY,
            name VARCHAR NOT NULL UNIQUE
        )
    """)
    con.execute("""
        CREATE TABLE brands (
            brand_id INTEGER PRIMARY KEY,
            name VARCHAR NOT NULL UNIQUE
        )
    """)
    con.execute("""
        CREATE TABLE offers (
            offer_id INTEGER PRIMARY KEY,
            brand_id INTEGER NOT NULL REFERENCES brands (brand_id),
            category_id INTEGER NOT NULL REFERENCES categories (category_id),
            description VARCHAR NOT NULL,
            eligibility VARCHAR NOT NULL,
            verification VARCHAR NOT NULL,
            source_url VARCHAR NOT NULL CHECK (source_url LIKE 'https://%'),
            checked_on VARCHAR NOT NULL
        )
    """)
    con.execute("""
        CREATE TABLE zip_codes (
            zip VARCHAR NOT NULL CHECK (length(zip) = 5),
            state_code VARCHAR NOT NULL CHECK (length(state_code) = 2),
            PRIMARY KEY (zip, state_code)
        )
    """)


def load_compensation_rates(con):
    """Load VA's basic monthly rates, converting each dollar amount to whole cents."""
    rows = read_csv_rows("compensation_rates.csv")
    for row in rows:
        # Each ? is filled from the list in order, so values never become part of the SQL text.
        con.execute("INSERT INTO compensation_rates VALUES (?, ?, ?, ?, ?)", [
            int(row["rating"]), int(row["spouse"]), int(row["parents"]),
            int(row["has_child"]), dollars_to_cents(row["monthly_amount"]),
        ])
    return len(rows)


def load_child_additions(con):
    """Load VA's added monthly amount for each additional child under 18."""
    rows = read_csv_rows("child_additions.csv")
    for row in rows:
        con.execute("INSERT INTO child_additions VALUES (?, ?)",
                    [int(row["rating"]), dollars_to_cents(row["monthly_amount"])])
    return len(rows)


def load_discount_catalog(con):
    """Load categories and brands first, so every offer's brand_id and category_id already exists."""
    category_rows = read_csv_rows("categories.csv")
    brand_rows = read_csv_rows("brands.csv")
    offer_rows = read_csv_rows("offers.csv")
    for row in category_rows:
        con.execute("INSERT INTO categories VALUES (?, ?)", [int(row["category_id"]), row["name"]])
    for row in brand_rows:
        con.execute("INSERT INTO brands VALUES (?, ?)", [int(row["brand_id"]), row["name"]])
    for row in offer_rows:
        con.execute("INSERT INTO offers VALUES (?, ?, ?, ?, ?, ?, ?, ?)", [
            int(row["offer_id"]), int(row["brand_id"]), int(row["category_id"]),
            row["description"], row["eligibility"], row["verification"],
            row["source_url"], row["checked_on"],
        ])
    return {"categories": len(category_rows), "brands": len(brand_rows), "offers": len(offer_rows)}


def load_zip_codes(con):
    """Load the real GeoNames ZIP table that fetch_zip_codes.py saved."""
    # pl.String keeps ZIPs as text, so a ZIP such as 02457 keeps its leading zero.
    zip_rows = pl.read_csv(DATA_FOLDER / "zip_codes.csv",
                           schema_overrides={"zip": pl.String, "state_code": pl.String})
    # register lets DuckDB read the Polars table by name; one INSERT copies all rows at once.
    con.register("zip_rows", zip_rows)
    con.execute("INSERT INTO zip_codes SELECT zip, state_code FROM zip_rows")
    con.unregister("zip_rows")
    return zip_rows.height


def check_counts(con, expected):
    """Stop the build if any table holds a different number of rows than its source file."""
    for table, source_rows in expected.items():
        # Table names come from the fixed list in build_database, never from a user.
        actual = con.execute(f"SELECT count(*) FROM {table}").fetchone()[0]
        if actual != source_rows:
            raise ValueError(f"{table}: file has {source_rows} rows but the table has {actual}")
        print(f"{table}: {actual:,} rows (file: {source_rows:,}; skipped: 0)")


def check_discount_join(con):
    """Count offers before and after joining brands and categories; the numbers must match."""
    before = con.execute("SELECT count(*) FROM offers").fetchone()[0]
    after = con.execute("""
        SELECT count(*)
        FROM offers AS o
        JOIN brands AS b ON b.brand_id = o.brand_id
        JOIN categories AS c ON c.category_id = o.category_id
    """).fetchone()[0]
    if before != after:
        raise ValueError(f"The discount join changed the row count from {before} to {after}")
    print(f"Discount join: {before} offers before, {after} rows after joining brands and categories.")


def build_database():
    """Delete the old database file, then create, load and check every table."""
    # missing_ok allows the very first build, when there is no file to delete yet.
    DATABASE.unlink(missing_ok=True)
    # with closes the connection at the end, so the app can open the file afterward.
    with duckdb.connect(str(DATABASE)) as con:
        create_tables(con)
        expected = {
            "compensation_rates": load_compensation_rates(con),
            "child_additions": load_child_additions(con),
        }
        expected.update(load_discount_catalog(con))
        expected["zip_codes"] = load_zip_codes(con)
        check_counts(con, expected)
        check_discount_join(con)
    print(f"Built {DATABASE.relative_to(DB_FOLDER.parent)}")


if __name__ == "__main__":
    build_database()
