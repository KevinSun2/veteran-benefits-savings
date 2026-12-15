"""Download GeoNames' US postal codes and save the ZIP-to-state table my app uses.

Run from the repository root:  uv run python db/fetch_zip_codes.py
Then rebuild the database:     uv run python db/build.py

Source: https://www.geonames.org/export/zip/ (CC BY 3.0)
This script is the only place the real ZIP data comes from. Nothing is typed by hand.
"""

import csv
import io
import json
import zipfile
from datetime import date
from pathlib import Path
from urllib.request import Request, urlopen

SOURCE_PAGE = "https://www.geonames.org/export/zip/"
DOWNLOAD_URL = "https://download.geonames.org/export/zip/US.zip"
LICENSE_URL = "https://creativecommons.org/licenses/by/3.0/"

# __file__ is this script, so the output folder does not depend on where it runs.
DATA_FOLDER = Path(__file__).resolve().parent / "data"
OUTPUT_FILE = DATA_FOLDER / "zip_codes.csv"
SOURCE_FILE = DATA_FOLDER / "zip_codes_source.json"
STATE_RULES_FILE = DATA_FOLDER / "state-tax-rules-2026.json"

# ZIPs that the GeoNames file lists in the wrong state: (ZIP, state GeoNames gives, correct state).
# 89109 is the Las Vegas Strip in Clark County, Nevada. GeoNames' December 14, 2026 file
# lists it under HI; my December 3 copy and published ZIP directories list it under NV.
CORRECTIONS = [
    ("89109", "HI", "NV"),
]


def download_geonames_text():
    """Download GeoNames' published US.zip and return the text of the US.txt file inside it."""
    request = Request(DOWNLOAD_URL, headers={"User-Agent": "veteran-benefits-savings class project"})
    with urlopen(request, timeout=120) as response:
        archive_bytes = response.read()
    # BytesIO lets zipfile read the download from memory instead of a saved file.
    with zipfile.ZipFile(io.BytesIO(archive_bytes)) as archive:
        return archive.read("US.txt").decode("utf-8")


def modeled_states():
    """The app models the 50 states and DC: the 51 codes in the state tax reference file."""
    rules = json.loads(STATE_RULES_FILE.read_text(encoding="utf-8"))
    return set(rules["states"])


def zip_state_pairs(geonames_text, states):
    """Keep only the two columns the app uses: the five-digit ZIP and its state code.

    Each GeoNames line has 12 tab-separated fields. Field 2 is the postal code and
    field 5 is the state code. Rows for territories and military mail (for example
    PR, GU, AA, AE, AP) are skipped because the tax calculator does not model them.
    A row listed in CORRECTIONS gets its correct state.
    """
    pairs = set()
    skipped = 0
    duplicates = 0
    corrected = 0
    lines = geonames_text.splitlines()
    for line in lines:
        fields = line.split("\t")
        zip_code = fields[1]
        state_code = fields[4]
        for wrong_zip, wrong_state, right_state in CORRECTIONS:
            if zip_code == wrong_zip and state_code == wrong_state:
                state_code = right_state
                corrected += 1
        if state_code not in states or len(zip_code) != 5 or not zip_code.isdigit():
            skipped += 1
        elif (zip_code, state_code) in pairs:
            duplicates += 1
        else:
            pairs.add((zip_code, state_code))
    # sorted orders the pairs by ZIP, then by state, so the saved file is stable.
    return sorted(pairs), len(lines), skipped, duplicates, corrected


def save_zip_codes(pairs):
    """Write the pairs to db/data/zip_codes.csv. ZIPs stay text, so 02457 keeps its zero."""
    with OUTPUT_FILE.open("w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow(["zip", "state_code"])
        for zip_code, state_code in pairs:
            writer.writerow([zip_code, state_code])


def save_source_note(pairs, source_rows, skipped, duplicates, corrected):
    """Record where the data came from, when it was downloaded, and how many rows were kept."""
    distinct_zips = set()
    for zip_code, state_code in pairs:
        distinct_zips.add(zip_code)
    note = {
        "source": SOURCE_PAGE,
        "download": DOWNLOAD_URL,
        "license": LICENSE_URL,
        "attribution": "GeoNames postal codes, CC BY 3.0. Adapted to a ZIP-to-state table for the 50 states and DC.",
        "retrieved_on": date.today().isoformat(),
        "source_rows": source_rows,
        "rows_skipped_outside_50_states_and_dc": skipped,
        "duplicate_rows_dropped": duplicates,
        "rows_corrected": corrected,
        "corrections": "89109: GeoNames lists HI; corrected to NV (Las Vegas, Clark County, Nevada).",
        "rows_saved": len(pairs),
        "zip_codes": len(distinct_zips),
        "note": "The retrieval date is not the age of the postal data. Some new ZIPs may be absent. ZIP codes do not determine local income-tax districts.",
    }
    SOURCE_FILE.write_text(json.dumps(note, indent=2) + "\n", encoding="utf-8")
    return note


def main():
    text = download_geonames_text()
    pairs, source_rows, skipped, duplicates, corrected = zip_state_pairs(text, modeled_states())
    save_zip_codes(pairs)
    note = save_source_note(pairs, source_rows, skipped, duplicates, corrected)
    print(f"Downloaded {source_rows:,} GeoNames rows from {DOWNLOAD_URL}")
    print(f"Skipped {skipped:,} rows outside the 50 states and DC; dropped {duplicates:,} duplicate rows.")
    print(f"Corrected {corrected} row(s) that GeoNames lists in the wrong state (see CORRECTIONS).")
    print(f"Saved {note['rows_saved']:,} rows ({note['zip_codes']:,} ZIP codes) to db/data/zip_codes.csv")


if __name__ == "__main__":
    main()
