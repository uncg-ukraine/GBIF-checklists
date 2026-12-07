#!/usr/bin/env python3
"""Combine Taxon, VernacularName, and Distribution data from registry archives.

Reads data/<checklists_folder>/raw/<dataset_key>.zip and writes
data/all_species_by_checklists.csv.
Run from the project root: python3 scripts/Python/02_get_list_of_species.py
"""

from __future__ import annotations

import csv
import io
import uuid
import zipfile
from collections import defaultdict
from pathlib import Path, PurePosixPath
from typing import Any, Iterator

SCRIPT_PATH = Path(__file__).resolve()
ROOT = SCRIPT_PATH.parents[2]
DATA_DIR = ROOT / "data"
REGISTRY = DATA_DIR / "checklist_dataset_registry.csv"
OUTPUT_PATH = DATA_DIR / "all_species_by_checklists.csv"
DATASET_KEY_FIELD = "dataset_key"
CHECKLISTS_FOLDER_FIELD = "checklists_folder"

OUTPUT_FIELDS = [
    "title",
    "dataset_key",
    "doi",
    "dwca_id",
    "dwca_taxonID",
    "scientificName",
    "kingdom",
    "phylum",
    "class",
    "order",
    "family",
    "taxonRank",
    "threatStatus",
    "vernacularName",
    "source",
    "language",
    "countryCode",
]
CORE_FIELD_MAPPING = {
    "dwca_id": "id",
    "dwca_taxonID": "taxonID",
    "scientificName": "scientificName",
    "kingdom": "kingdom",
    "phylum": "phylum",
    "class": "class",
    "order": "order",
    "family": "family",
    "taxonRank": "taxonRank",
}
VERNACULAR_FIELDS = ["vernacularName", "source", "language", "countryCode"]


from defusedxml import ElementTree


def local_name(value: str) -> str:
    """Return the local component of an XML tag or Darwin Core term URI."""
    return value.rsplit("}", 1)[-1].rsplit("/", 1)[-1]


def decode_separator(value: str | None, default: str) -> str:
    """Decode the escaped separator notation used by DwC-A meta.xml."""
    if not value:
        return default
    escaped = {"\\t": "\t", "\\n": "\n", "\\r": "\r"}
    return escaped.get(value, value)


def safe_member_name(name: str) -> str:
    """Reject archive member paths that are absolute or traverse directories."""
    path = PurePosixPath(name)
    if path.is_absolute() or ".." in path.parts or "\\" in name:
        raise ValueError(f"Unsafe archive member path: {name!r}")
    return name


def member_locations(element: Any) -> list[str]:
    locations = []
    for node in element.iter():
        if local_name(node.tag) == "location" and node.text:
            locations.append(safe_member_name(node.text.strip()))
    if not locations:
        raise ValueError("DwC-A core or extension has no file location in meta.xml")
    return locations


def field_indexes(element: Any, identifier_name: str) -> dict[str, int]:
    """Map requested DwC term names to their CSV column positions."""
    indexes: dict[str, int] = {}
    for node in element:
        node_name = local_name(node.tag)
        if node_name == identifier_name:
            term_name = identifier_name
        elif node_name == "field":
            term = node.attrib.get("term")
            if not term:
                continue
            term_name = local_name(term)
        else:
            continue

        index = node.attrib.get("index")
        if index is None:
            continue
        try:
            indexes[term_name] = int(index)
        except ValueError as error:
            raise ValueError(f"Invalid column index {index!r} in meta.xml") from error
    return indexes


def archive_table_definitions(
    archive: zipfile.ZipFile,
) -> tuple[dict[str, Any], dict[str, Any], dict[str, Any] | None]:
    """Read Taxon, VernacularName, and optional Distribution definitions from meta.xml."""
    meta_names = [name for name in archive.namelist() if name.lower().endswith("meta.xml")]
    if len(meta_names) != 1:
        raise ValueError(f"Expected exactly one meta.xml, found {meta_names}")

    root = ElementTree.fromstring(archive.read(safe_member_name(meta_names[0])))
    core_definition: dict[str, Any] | None = None
    vernacular_definition: dict[str, Any] | None = None
    distribution_definition: dict[str, Any] | None = None
    for element in root:
        element_name = local_name(element.tag)
        row_type = element.attrib.get("rowType", "")
        if element_name == "core" and local_name(row_type) == "Taxon":
            core_definition = {
                "locations": member_locations(element),
                "indexes": field_indexes(element, "id"),
                "delimiter": decode_separator(element.attrib.get("fieldsTerminatedBy"), "\t"),
                "quotechar": decode_separator(element.attrib.get("fieldsEnclosedBy"), ""),
                "skip_rows": int(element.attrib.get("ignoreHeaderLines", "0")),
            }
        elif element_name == "extension" and local_name(row_type) == "VernacularName":
            vernacular_definition = {
                "locations": member_locations(element),
                "indexes": field_indexes(element, "coreid"),
                "delimiter": decode_separator(element.attrib.get("fieldsTerminatedBy"), "\t"),
                "quotechar": decode_separator(element.attrib.get("fieldsEnclosedBy"), ""),
                "skip_rows": int(element.attrib.get("ignoreHeaderLines", "0")),
            }
        elif element_name == "extension" and local_name(row_type) == "Distribution":
            distribution_definition = {
                "locations": member_locations(element),
                "indexes": field_indexes(element, "coreid"),
                "delimiter": decode_separator(element.attrib.get("fieldsTerminatedBy"), "\t"),
                "quotechar": decode_separator(element.attrib.get("fieldsEnclosedBy"), ""),
                "skip_rows": int(element.attrib.get("ignoreHeaderLines", "0")),
            }

    if core_definition is None:
        raise ValueError("DwC-A meta.xml has no Taxon core")
    if vernacular_definition is None:
        raise ValueError("DwC-A meta.xml has no VernacularName extension")
    if "id" not in core_definition["indexes"]:
        raise ValueError("Taxon core has no id column")
    if "coreid" not in vernacular_definition["indexes"]:
        raise ValueError("VernacularName extension has no coreid column")
    if distribution_definition is not None and "coreid" not in distribution_definition["indexes"]:
        raise ValueError("Distribution extension has no coreid column")
    return core_definition, vernacular_definition, distribution_definition


def rows_from_definition(
    archive: zipfile.ZipFile,
    definition: dict[str, Any],
) -> Iterator[dict[str, str]]:
    """Stream selected fields from one or more files defined in meta.xml."""
    indexes: dict[str, int] = definition["indexes"]
    quotechar: str = definition["quotechar"]
    csv_options: dict[str, Any] = {"delimiter": definition["delimiter"]}
    if quotechar:
        csv_options["quotechar"] = quotechar
    else:
        csv_options["quoting"] = csv.QUOTE_NONE

    for location in definition["locations"]:
        with archive.open(location) as binary_file:
            with io.TextIOWrapper(binary_file, encoding="utf-8-sig", newline="") as text_file:
                reader = csv.reader(text_file, **csv_options)
                for _ in range(definition["skip_rows"]):
                    next(reader, None)
                for values in reader:
                    yield {
                        field: values[index] if index < len(values) else ""
                        for field, index in indexes.items()
                    }


def load_checklists() -> list[dict[str, Any]]:
    with REGISTRY.open(encoding="utf-8-sig", newline="") as file:
        return list(csv.DictReader(file, delimiter="\t"))


def write_checklist_rows(
    writer: csv.DictWriter,
    checklist: dict[str, Any],
) -> int:
    raw_dataset_key = checklist.get(DATASET_KEY_FIELD)
    if not isinstance(raw_dataset_key, str):
        raise ValueError(f"Missing dataset_key: {checklist!r}")
    dataset_key = str(uuid.UUID(raw_dataset_key))
    folder = checklist.get(CHECKLISTS_FOLDER_FIELD, "").strip()
    if not folder or folder in {".", ".."} or "/" in folder or "\\" in folder:
        raise ValueError(f"Invalid {CHECKLISTS_FOLDER_FIELD}: {folder!r}")
    archive_path = DATA_DIR / folder / "raw" / f"{dataset_key}.zip"
    if not archive_path.is_file():
        raise FileNotFoundError(f"Checklist archive is missing: {archive_path}")

    with zipfile.ZipFile(archive_path) as archive:
        core_definition, vernacular_definition, distribution_definition = archive_table_definitions(archive)
        vernacular_by_core_id: dict[str, list[dict[str, str]]] = defaultdict(list)
        for row in rows_from_definition(archive, vernacular_definition):
            core_id = row.get("coreid", "")
            if core_id:
                vernacular_by_core_id[core_id].append(row)

        threat_status_by_core_id: dict[str, list[str]] = defaultdict(list)
        if distribution_definition is not None:
            for row in rows_from_definition(archive, distribution_definition):
                core_id = row.get("coreid", "")
                threat_status = row.get("threatStatus", "")
                if core_id and threat_status and threat_status not in threat_status_by_core_id[core_id]:
                    threat_status_by_core_id[core_id].append(threat_status)

        row_count = 0
        for core_row in rows_from_definition(archive, core_definition):
            output_row = {
                "title": checklist.get("title", ""),
                "dataset_key": dataset_key,
                "doi": checklist.get("doi", ""),
                **{
                    output_field: core_row.get(source_field, "")
                    for output_field, source_field in CORE_FIELD_MAPPING.items()
                },
                "threatStatus": "; ".join(threat_status_by_core_id.get(core_row["id"], [])),
            }
            vernacular_rows = vernacular_by_core_id.get(core_row["id"], [{}])
            for vernacular_row in vernacular_rows:
                writer.writerow(
                    {
                        **output_row,
                        **{field: vernacular_row.get(field, "") for field in VERNACULAR_FIELDS},
                    }
                )
                row_count += 1
    return row_count


def main() -> None:
    temporary_output = OUTPUT_PATH.with_suffix(".csv.part")
    total_rows = 0
    try:
        with temporary_output.open("w", encoding="utf-8-sig", newline="") as output_file:
            writer = csv.DictWriter(output_file, fieldnames=OUTPUT_FIELDS, extrasaction="raise")
            writer.writeheader()
            for checklist in load_checklists():
                dataset_key = checklist.get(DATASET_KEY_FIELD, "<missing dataset_key>")
                print(f"Reading {dataset_key}")
                total_rows += write_checklist_rows(writer, checklist)
        temporary_output.replace(OUTPUT_PATH)
    except Exception:
        temporary_output.unlink(missing_ok=True)
        raise

    print(f"Wrote {total_rows} rows to {OUTPUT_PATH}")


if __name__ == "__main__":
    main()
