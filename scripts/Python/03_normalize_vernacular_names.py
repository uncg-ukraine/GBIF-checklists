#!/usr/bin/env python3
"""Capitalize vernacular names in data/all_species_by_checklists.csv.

Run after script 02 from the project root:
python3 scripts/Python/03_normalize_vernacular_names.py
"""

from __future__ import annotations

import csv
from pathlib import Path


SCRIPT_PATH = Path(__file__).resolve()
ROOT = SCRIPT_PATH.parents[2]
DATA_DIR = ROOT / "data"
CSV_PATH = DATA_DIR / "all_species_by_checklists.csv"


def capitalize_first_letter(value: str) -> str:
    """Uppercase the first alphabetic character, without modifying the remaining text."""
    for index, character in enumerate(value):
        if character.isalpha():
            return value[:index] + character.upper() + value[index + 1 :]
    return value


def main() -> None:
    if not CSV_PATH.is_file():
        raise FileNotFoundError(f"Combined checklist CSV is missing: {CSV_PATH}")

    temporary_path = CSV_PATH.with_suffix(".csv.part")
    changed_rows = 0
    try:
        with (
            CSV_PATH.open(encoding="utf-8-sig", newline="") as input_file,
            temporary_path.open("w", encoding="utf-8-sig", newline="") as output_file,
        ):
            reader = csv.DictReader(input_file)
            if not reader.fieldnames or "vernacularName" not in reader.fieldnames:
                raise ValueError(f"CSV has no vernacularName column: {CSV_PATH}")

            writer = csv.DictWriter(output_file, fieldnames=reader.fieldnames, extrasaction="raise")
            writer.writeheader()
            for row in reader:
                original_name = row["vernacularName"]
                normalized_name = capitalize_first_letter(original_name)
                if normalized_name != original_name:
                    row["vernacularName"] = normalized_name
                    changed_rows += 1
                writer.writerow(row)

        temporary_path.replace(CSV_PATH)
    except Exception:
        temporary_path.unlink(missing_ok=True)
        raise

    print(f"Normalized {changed_rows} vernacularName values in {CSV_PATH}")


if __name__ == "__main__":
    main()
