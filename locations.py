"""Resolve ZIPs with the local zip_codes table; no financial or location input leaves the app."""

import json
import re
from pathlib import Path

from benefits import open_database

DATA = Path(__file__).parent / "db" / "data"
ZIP_SOURCE = json.loads((DATA / "zip_codes_source.json").read_text(encoding="utf-8"))
STATE_DATA = json.loads((DATA / "state-tax-rules-2026.json").read_text(encoding="utf-8"))
STATES = STATE_DATA["states"]
STATE_OPTIONS = {"Use ZIP result": ""}
STATE_OPTIONS.update({rules["name"]: code for code, rules in sorted(STATES.items(), key=lambda pair: pair[1]["name"])})


def zip_states(zipcode):
    """Return the state code(s) GeoNames lists for one ZIP. The typed ZIP goes in as ? ."""
    with open_database() as connection:
        rows = connection.execute(
            "SELECT state_code FROM zip_codes WHERE zip = ? ORDER BY state_code", [zipcode]
        ).fetchall()
    states = []
    for row in rows:
        states.append(row[0])
    return states


def zip_code_count():
    """Count the distinct ZIP codes in the zip_codes table."""
    with open_database() as connection:
        return connection.execute("SELECT count(DISTINCT zip) FROM zip_codes").fetchone()[0]


def state_for_zip(zipcode, override=""):
    """An explicit state selection also handles missing/new/military ZIPs."""
    if override:
        if override not in STATES:
            raise ValueError("Choose a state or the District of Columbia.")
        return override
    zipcode = str(zipcode).strip()
    if not re.fullmatch(r"[0-9]{5}", zipcode):
        raise ValueError("Enter a five-digit home/work ZIP, including any leading zero, or select a state override.")
    matches = zip_states(zipcode)
    if not matches:
        raise ValueError("This ZIP is not in the local reference. Check it or select your state in the override field.")
    if len(matches) != 1:
        raise ValueError("This ZIP matches more than one state. Select the correct state in the override field.")
    return matches[0]
