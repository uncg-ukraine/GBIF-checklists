#!/usr/bin/env python3
"""Write a normalized copy of the combined CSV and a per-record name mapping.

Run after script 02 from the project root:
python3 scripts/Python/03_normalize_vernacular_names.py
"""

from __future__ import annotations

import csv
import re
from pathlib import Path


SCRIPT_PATH = Path(__file__).resolve()
ROOT = SCRIPT_PATH.parents[2]
DATA_DIR = ROOT / "data"
CSV_PATH = DATA_DIR / "all_species_by_checklists.csv"
NORMALIZED_PATH = DATA_DIR / "all_species_by_checklists_vernacular_normalized.csv"
NAMES_PATH = CSV_PATH.with_name("normalized_vernacular_names.csv")
CYRILLIC = re.compile(r"[А-Яа-яІіЇїЄєҐґ]")


def restore_vernacular_name(value: str, language: str) -> str:
    """Repair Windows-1251 text that was mistakenly decoded as Latin-1."""
    if language.lower() != "uk" or CYRILLIC.search(value):
        return value
    try:
        restored = value.encode("latin-1").decode("cp1251")
    except UnicodeError:
        return value
    return restored if CYRILLIC.search(restored) else value


def capitalize_first_letter(value: str) -> str:
    """Uppercase the first alphabetic character, without modifying the remaining text."""
    for index, character in enumerate(value):
        if character.isalpha():
            return value[:index] + character.upper() + value[index + 1 :]
    return value


def main() -> None:
    if not CSV_PATH.is_file():
        raise FileNotFoundError(f"Combined checklist CSV is missing: {CSV_PATH}")

    temporary_path = NORMALIZED_PATH.with_suffix(".csv.part")
    temporary_names_path = NAMES_PATH.with_suffix(".csv.part")
    changed_rows = 0
    restored_rows = 0
    name_rows = 0
    try:
        with (
            CSV_PATH.open(encoding="utf-8-sig", newline="") as input_file,
            temporary_path.open("w", encoding="utf-8-sig", newline="") as output_file,
            temporary_names_path.open("w", encoding="utf-8-sig", newline="") as names_file,
        ):
            reader = csv.DictReader(input_file)
            required_fields = {"vernacularName", "dwca_id"}
            missing_fields = required_fields - set(reader.fieldnames or [])
            if missing_fields:
                raise ValueError(f"CSV is missing columns {sorted(missing_fields)}: {CSV_PATH}")

            writer = csv.DictWriter(output_file, fieldnames=reader.fieldnames, extrasaction="raise")
            names_writer = csv.writer(names_file)
            writer.writeheader()
            names_writer.writerow(["original_vernacularName", "normalized_vernacularName", "dwca_id", "is_normalized"])
            for row in reader:
                original_name = row["vernacularName"]
                restored_name = restore_vernacular_name(original_name, row.get("language", ""))
                if restored_name != original_name:
                    restored_rows += 1
                normalized_name = capitalize_first_letter(restored_name)
                is_normalized = normalized_name != original_name
                if is_normalized:
                    row["vernacularName"] = normalized_name
                    changed_rows += 1
                writer.writerow(row)
                names_writer.writerow([original_name, normalized_name, row["dwca_id"], str(is_normalized).lower()])
                name_rows += 1

        temporary_names_path.replace(NAMES_PATH)
        temporary_path.replace(NORMALIZED_PATH)
    except Exception:
        temporary_path.unlink(missing_ok=True)
        temporary_names_path.unlink(missing_ok=True)
        raise

    print(
        f"Restored encoding in {restored_rows} rows and normalized "
        f"{changed_rows} vernacularName values in {NORMALIZED_PATH}"
    )
    print(f"Wrote {name_rows} name mappings to {NAMES_PATH}")


if __name__ == "__main__":
    main()
