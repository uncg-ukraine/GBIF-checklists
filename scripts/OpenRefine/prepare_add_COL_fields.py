"""Prepare add_COL_fields.json for an OpenRefine CSV with existing columns.

Usage: python3 scripts/OpenRefine/prepare_add_COL_fields.py table.csv > missing_COL_fields.json
Apply the generated JSON in OpenRefine's Undo/Redo > Apply dialog.
"""

import argparse
import csv
import json
import sys
from pathlib import Path


TEMPLATE = Path(__file__).with_name("add_COL_fields.json")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv_file", type=Path, help="CSV export of the OpenRefine project")
    args = parser.parse_args()

    with args.csv_file.open(encoding="utf-8-sig", newline="") as source:
        existing = set(csv.DictReader(source).fieldnames or [])
    if "scientificName" not in existing:
        parser.error("CSV must contain scientificName, the base column for this recipe")

    template = json.loads(TEMPLATE.read_text(encoding="utf-8"))
    additions = [operation for operation in template if operation["op"] == "core/column-addition"]
    missing = [operation for operation in additions if operation["newColumnName"] not in existing]
    for operation in missing:
        operation["columnInsertIndex"] = len(existing) + missing.index(operation)

    # Recalculate colKey only when it was missing in the source table.
    operations = missing
    if "colKey" not in existing:
        operations.append(template[-1])
    json.dump(operations, sys.stdout, ensure_ascii=False, indent=2)
    sys.stdout.write("\n")


if __name__ == "__main__":
    main()
