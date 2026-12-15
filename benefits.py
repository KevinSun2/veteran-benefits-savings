"""Small, read-only database and calculations for the veterans class project."""

import subprocess
import sys
import threading
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path

import duckdb

DB_FOLDER = Path(__file__).resolve().parent / "db"
DATABASE = DB_FOLDER / "database.duckdb"
BUILD_SCRIPT = DB_FOLDER / "build.py"
# A lock makes two sessions that start at the same moment wait for one build.
BUILD_LOCK = threading.Lock()
VA_SOURCE = "https://www.va.gov/disability/compensation-rates/veteran-rates/"
GI_BILL_TOOL = "https://www.va.gov/education/gi-bill-comparison-tool/"
RATE_LABEL = "2027 basic rates, effective December 1, 2026"


def to_cents(value):
    """Keep money in whole cents so adding amounts does not lose pennies."""
    amount = Decimal(str(value))
    if not amount.is_finite() or amount < 0:
        raise ValueError("Enter a finite, nonnegative amount.")
    return int((amount * 100).quantize(Decimal("1"), rounding=ROUND_HALF_UP))


def dollars(cents):
    return f"${Decimal(cents) / 100:,.2f}"


def dollars_md(cents):
    """Dollar text for mo.md. Without the backslash, two $ signs in one line display as a math formula."""
    return dollars(cents).replace("$", "\\$")


def open_database():
    """Open db/database.duckdb read-only. db/build.py makes it; build it first if it is missing."""
    with BUILD_LOCK:
        if not DATABASE.is_file():
            # Runs the same command as `uv run python db/build.py`, in a separate process.
            subprocess.run([sys.executable, str(BUILD_SCRIPT)], check=True)
    return duckdb.connect(str(DATABASE), read_only=True)


def fetch_dicts(connection, sql, parameters=()):
    """Run a query with ? placeholders and return each row as a dict of column name to value."""
    result = connection.execute(sql, list(parameters))
    names = []
    for column in result.description:
        names.append(column[0])
    rows = []
    for values in result.fetchall():
        rows.append(dict(zip(names, values)))
    return rows


def compensation_cents(connection, rating, spouse=False, parents=0, children=0):
    """Estimate ordinary basic compensation; children here means under 18."""
    if rating not in range(0, 101, 10):
        raise ValueError("Choose a combined rating in steps of 10, from 0 to 100.")
    if parents not in (0, 1, 2) or not isinstance(children, int) or children < 0:
        raise ValueError("Choose 0 to 2 dependent parents and a whole number of children.")
    if rating < 30:
        spouse, parents, children = False, 0, 0
    row = connection.execute("""
        SELECT monthly_cents FROM compensation_rates
        WHERE rating = ? AND spouse = ? AND parents = ? AND has_child = ?
    """, [rating, int(spouse), parents, int(children > 0)]).fetchone()
    if row is None:
        raise ValueError("No published basic rate is loaded for this combination.")
    total = row[0]
    if children > 1:
        extra = connection.execute("SELECT monthly_cents FROM child_additions WHERE rating = ?", [rating]).fetchone()[0]
        total += (children - 1) * extra
    return total


def budget_totals(va_amount, housing_amount, other_income, expenses):
    income = to_cents(va_amount) + to_cents(housing_amount) + to_cents(other_income)
    expense_total = 0
    for amount in expenses.values():
        expense_total += to_cents(amount)
    return {"income_cents": income, "expense_cents": expense_total,
            "remaining_cents": income - expense_total}


def search_offers(connection, search="", category="All categories", verification="All methods"):
    # Parameters keep user input separate from SQL. instr treats % and _ literally.
    return fetch_dicts(connection, """
        SELECT b.name AS Company, c.name AS Category, o.description AS Offer,
               o.eligibility AS Eligibility, o.verification AS Verification,
               o.source_url AS Source, o.checked_on AS Checked
        FROM offers AS o
        JOIN brands AS b ON b.brand_id = o.brand_id
        JOIN categories AS c ON c.category_id = o.category_id
        WHERE (? = 'All categories' OR c.name = ?)
          AND (? = 'All methods' OR o.verification = ?)
          AND (? = '' OR instr(lower(b.name || ' ' || o.description || ' ' || o.eligibility), lower(?)) > 0)
        ORDER BY b.name
    """, [category, category, verification, verification, search.strip(), search.strip()])


def reference_counts(connection):
    counts = {}
    for table in ("compensation_rates", "child_additions", "categories", "brands", "offers", "zip_codes"):
        counts[table] = connection.execute(f"SELECT count(*) FROM {table}").fetchone()[0]
    return counts
