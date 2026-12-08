#!/usr/bin/env python3
"""Create data/unique_list_of_species.csv with checklist membership columns.

Reads the normalized CSV from script 03 and column settings from the registry.
Run from the project root: python3 scripts/Python/04_create_unique_list_of_species.py
"""

from __future__ import annotations

import csv
from pathlib import Path
from typing import Any


SCRIPT_PATH = Path(__file__).resolve()
ROOT = SCRIPT_PATH.parents[2]
DATA_DIR = ROOT / "data"
REGISTRY = DATA_DIR / "checklist_dataset_registry.csv"
SOURCE_CSV_PATH = DATA_DIR / "all_species_by_checklists_vernacular_normalized.csv"
OUTPUT_CSV_PATH = DATA_DIR / "unique_list_of_species.csv"
DATASET_KEY_FIELD = "dataset_key"
CHECKLISTS_FOLDER_FIELD = "checklists_folder"
BASE_FIELDS = ["id", "scientificName", "kingdom", "phylum", "class", "order", "family", "taxonRank", "vernacularName"]
SOURCE_BASE_FIELDS = BASE_FIELDS[1:]
OUTPUT_MODE_FIELD = "output_mode"


def load_checklist_short_names() -> tuple[dict[str, str], set[str]]:
    """Return dataset folders and category-valued columns in registry order."""
    with REGISTRY.open(encoding="utf-8-sig", newline="") as file:
        checklists = list(csv.DictReader(file, delimiter="\t"))
    mappings: dict[str, str] = {}
    category_folders: set[str] = set()
    for checklist in checklists:
        dataset_key = checklist[DATASET_KEY_FIELD].strip()
        short_name = checklist[CHECKLISTS_FOLDER_FIELD].strip()
        if not dataset_key or not short_name or not short_name.replace("_", "").isalnum():
            raise ValueError(f"Invalid registry entry: {checklist!r}")
        if dataset_key in mappings or short_name in mappings.values():
            raise ValueError(f"Duplicate dataset key or folder: {checklist!r}")
        mappings[dataset_key] = short_name
        mode = checklist[OUTPUT_MODE_FIELD].strip()
        if mode == "category_value":
            category_folders.add(short_name)
        elif mode != "boolean_presence":
            raise ValueError(f"Unknown output mode {mode!r} for {short_name}")
    return mappings, category_folders


def add_distinct_value(existing: str, value: str) -> str:
    """Append one non-empty value to a semicolon-delimited text field only once."""
    if not value:
        return existing
    values = existing.split("; ") if existing else []
    return existing if value in values else "; ".join([*values, value])


def main() -> None:
    if not SOURCE_CSV_PATH.is_file():
        raise FileNotFoundError(f"Combined checklist CSV is missing: {SOURCE_CSV_PATH}")

    dataset_short_names, category_folders = load_checklist_short_names()
    short_names = list(dataset_short_names.values())
    output_fields = [*BASE_FIELDS, *short_names]
    unique_species: dict[str, dict[str, str]] = {}

    with SOURCE_CSV_PATH.open(encoding="utf-8-sig", newline="") as source_file:
        reader = csv.DictReader(source_file)
        required_fields = {"dataset_key", "threatStatus", *SOURCE_BASE_FIELDS}
        if not reader.fieldnames or not required_fields.issubset(reader.fieldnames):
            missing_fields = sorted(required_fields - set(reader.fieldnames or []))
            raise ValueError(f"Source CSV is missing columns: {missing_fields}")

        for row in reader:
            scientific_name = row["scientificName"]
            if not scientific_name:
                continue
            short_name = dataset_short_names.get(row["dataset_key"])
            if short_name is None:
                raise ValueError(f"dataset_key is absent from {REGISTRY}: {row['dataset_key']!r}")

            species = unique_species.get(scientific_name)
            if species is None:
                species = {field: "" for field in output_fields}
                species["id"] = str(len(unique_species) + 1)
                species["scientificName"] = scientific_name
                unique_species[scientific_name] = species
            for field in SOURCE_BASE_FIELDS[1:-1]:
                if not species[field] and row[field]:
                    species[field] = row[field]
            species["vernacularName"] = add_distinct_value(
                species["vernacularName"],
                row["vernacularName"],
            )

            if short_name in category_folders:
                species[short_name] = add_distinct_value(species[short_name], row["threatStatus"])
            else:
                species[short_name] = "true"

    temporary_path = OUTPUT_CSV_PATH.with_suffix(".csv.part")
    try:
        with temporary_path.open("w", encoding="utf-8-sig", newline="") as output_file:
            writer = csv.DictWriter(output_file, fieldnames=output_fields, extrasaction="raise")
            writer.writeheader()
            writer.writerows(unique_species.values())
        temporary_path.replace(OUTPUT_CSV_PATH)
    except Exception:
        temporary_path.unlink(missing_ok=True)
        raise

    print(f"Wrote {len(unique_species)} unique species to {OUTPUT_CSV_PATH}")


if __name__ == "__main__":
    main()
