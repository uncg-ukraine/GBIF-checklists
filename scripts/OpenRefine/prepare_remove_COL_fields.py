"""Create an OpenRefine removal recipe for COL columns present in a CSV.

Usage: python3 scripts/OpenRefine/prepare_remove_COL_fields.py table.csv > remove_existing_COL_fields.json
Apply the generated JSON in OpenRefine's Undo/Redo > Apply dialog.
"""

import argparse
import csv
import json
import sys
from pathlib import Path


TEMPLATE = Path(__file__).with_name("remove_COL_fields.json")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv_file", type=Path, help="CSV export of the OpenRefine project")
    args = parser.parse_args()

    with args.csv_file.open(encoding="utf-8-sig", newline="") as source:
        existing = set(next(csv.reader(source), []))

    template = json.loads(TEMPLATE.read_text(encoding="utf-8"))
    operations = [operation for operation in template if operation["columnName"] in existing]
    json.dump(operations, sys.stdout, ensure_ascii=False, indent=2)
    sys.stdout.write("\n")


if __name__ == "__main__":
    main()
