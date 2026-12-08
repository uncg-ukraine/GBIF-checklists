#!/usr/bin/env python3
"""Add COL XR species-match fields to data/unique_list_of_species.csv.

Run after script 04 from the project root:
python3 scripts/Python/05_match_species_with_gbif_v2.py
Use --delay-seconds N to change the pause between API requests (default: 0.1).
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import random
import re
import sys
import time
from pathlib import Path
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen


SCRIPT_PATH = Path(__file__).resolve()
ROOT = SCRIPT_PATH.parents[2]
CSV_PATH = ROOT / "data" / "unique_list_of_species.csv"
MATCH_URL = "https://api.gbif.org/v2/species/match"
COL_CHECKLIST_KEY = "7ddf754f-d193-4cc9-b351-99906754a03b"
TIMEOUT_SECONDS = 30
MAX_ATTEMPTS = 3

# Permanent columns from add_COL_fields.json, in the same order.
COL_FIELDS = (
    "colKey",
    "colMatchType",
    "colMatchConfidence",
    "colMatchTimeTaken",
    "colUsageKey",
    "colMatchedName",
    "colMatchedCanonicalName",
    "colMatchedAuthorship",
    "colMatchedRank",
    "colMatchedStatus",
    "colMatchedGenericName",
    "colMatchedSpecificEpithet",
    "colAcceptedUsageKey",
    "colAcceptedName",
    "colAcceptedCanonicalName",
    "colAcceptedAuthorship",
    "colAcceptedRank",
    "colAcceptedGenericName",
    "colAcceptedSpecificEpithet",
    "colKingdom",
    "colPhylum",
    "colClass",
    "colOrder",
    "colFamily",
)

MATCH_PATHS = {
    "colMatchType": ("diagnostics", "matchType"),
    "colMatchConfidence": ("diagnostics", "confidence"),
    "colMatchTimeTaken": ("diagnostics", "timeTaken"),
    "colUsageKey": ("usage", "key"),
    "colMatchedName": ("usage", "name"),
    "colMatchedCanonicalName": ("usage", "canonicalName"),
    "colMatchedAuthorship": ("usage", "authorship"),
    "colMatchedRank": ("usage", "rank"),
    "colMatchedStatus": ("usage", "status"),
    "colMatchedGenericName": ("usage", "genericName"),
    "colMatchedSpecificEpithet": ("usage", "specificEpithet"),
    "colAcceptedUsageKey": ("acceptedUsage", "key"),
    "colAcceptedName": ("acceptedUsage", "name"),
    "colAcceptedCanonicalName": ("acceptedUsage", "canonicalName"),
    "colAcceptedAuthorship": ("acceptedUsage", "authorship"),
    "colAcceptedRank": ("acceptedUsage", "rank"),
    "colAcceptedGenericName": ("acceptedUsage", "genericName"),
    "colAcceptedSpecificEpithet": ("acceptedUsage", "specificEpithet"),
}
CLASSIFICATION_RANKS = {
    "colKingdom": "KINGDOM",
    "colPhylum": "PHYLUM",
    "colClass": "CLASS",
    "colOrder": "ORDER",
    "colFamily": "FAMILY",
}


def parse_arguments() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--delay-seconds",
        type=float,
        default=0.1,
        help="Minimum pause between GBIF API calls (default: 0.1).",
    )
    arguments = parser.parse_args()
    if arguments.delay_seconds < 0:
        parser.error("--delay-seconds must be zero or greater")
    return arguments


def env_value(name: str) -> str | None:
    """Read one variable from the environment, then from the repository .env file."""
    if value := os.environ.get(name):
        return value

    env_path = ROOT / ".env"
    if not env_path.is_file():
        return None

    pattern = re.compile(rf"^\s*(?:export\s+)?{re.escape(name)}\s*=\s*(.*?)\s*$")
    for line in env_path.read_text(encoding="utf-8").splitlines():
        match = pattern.match(line)
        if match:
            return match.group(1).strip().strip("'\"") or None
    return None


def user_agent() -> str:
    addresses = env_value("GBIF_NOTIFICATION_EMAILS") or ""
    contact = next((item.strip() for item in re.split(r"[;,]", addresses) if item.strip()), "not-provided")
    return f"GBIF-checklists/species-match (contact: {contact})"


def retry_delay(error: HTTPError | URLError | TimeoutError, attempt: int) -> float:
    if isinstance(error, HTTPError) and error.code == 429:
        retry_after = error.headers.get("Retry-After")
        if retry_after and retry_after.isdigit():
            return min(float(retry_after), 120.0)
    return min(2**attempt + random.random(), 30.0)


def text_value(value: Any) -> str:
    """Normalize an optional scalar from GBIF JSON for CSV output."""
    return str(value) if isinstance(value, (str, int, float)) and not isinstance(value, bool) else ""


def nested_value(payload: dict[str, Any], section: str, key: str) -> str:
    part = payload.get(section)
    return text_value(part.get(key)) if isinstance(part, dict) else ""


def fields_from_match(payload: dict[str, Any]) -> dict[str, str]:
    """Extract the columns filled by update_COL_key.json."""
    fields = {name: nested_value(payload, *path) for name, path in MATCH_PATHS.items()}
    classification = payload.get("classification")
    for column, rank in CLASSIFICATION_RANKS.items():
        fields[column] = ""
        if isinstance(classification, list):
            for taxon in classification:
                if isinstance(taxon, dict) and taxon.get("rank") == rank:
                    fields[column] = text_value(taxon.get("name"))
                    break
    for column in ("colMatchedRank", "colAcceptedRank"):
        fields[column] = fields[column].lower()
    fields["colKey"] = fields["colAcceptedUsageKey"] or fields["colUsageKey"]
    return fields


def gbif_match(scientific_name: str) -> dict[str, str]:
    """Return COL XR match fields for one scientific name."""
    query = urlencode({"scientificName": scientific_name, "checklistKey": COL_CHECKLIST_KEY})
    request = Request(
        f"{MATCH_URL}?{query}",
        headers={"Accept": "application/json", "User-Agent": user_agent()},
    )
    for attempt in range(MAX_ATTEMPTS):
        try:
            with urlopen(request, timeout=TIMEOUT_SECONDS) as response:
                payload = json.loads(response.read().decode("utf-8"))
            if not isinstance(payload, dict):
                raise RuntimeError("GBIF returned species-match data in an unexpected format")
            return fields_from_match(payload)
        except HTTPError as error:
            if error.code in {400, 404}:
                return {field: "" for field in COL_FIELDS}
            retryable = error.code == 429 or 500 <= error.code < 600
            if not retryable or attempt == MAX_ATTEMPTS - 1:
                raise RuntimeError(f"GBIF species match failed with HTTP {error.code} for {scientific_name!r}") from error
            time.sleep(retry_delay(error, attempt))
        except (URLError, TimeoutError) as error:
            if attempt == MAX_ATTEMPTS - 1:
                raise RuntimeError(f"GBIF species match failed after network retries for {scientific_name!r}") from error
            time.sleep(retry_delay(error, attempt))
        except (UnicodeDecodeError, json.JSONDecodeError) as error:
            raise RuntimeError(f"GBIF returned invalid JSON for {scientific_name!r}") from error
    raise RuntimeError("GBIF species match retry loop ended unexpectedly")


def write_csv(fieldnames: list[str], rows: list[dict[str, str]]) -> None:
    """Atomically persist completed matches so the next run can resume."""
    temporary_path = CSV_PATH.with_suffix(".csv.part")
    try:
        with temporary_path.open("w", encoding="utf-8-sig", newline="") as output_file:
            writer = csv.DictWriter(output_file, fieldnames=fieldnames, extrasaction="raise")
            writer.writeheader()
            writer.writerows(rows)
        temporary_path.replace(CSV_PATH)
    except Exception:
        temporary_path.unlink(missing_ok=True)
        raise


def main() -> None:
    arguments = parse_arguments()
    if not CSV_PATH.is_file():
        raise FileNotFoundError(f"Unique species CSV is missing: {CSV_PATH}")

    with CSV_PATH.open(encoding="utf-8-sig", newline="") as source_file:
        reader = csv.DictReader(source_file)
        if not reader.fieldnames or "scientificName" not in reader.fieldnames:
            raise ValueError(f"CSV must contain a scientificName column: {CSV_PATH}")
        fieldnames = list(reader.fieldnames)
        rows = list(reader)

    fieldnames.extend(field for field in COL_FIELDS if field not in fieldnames)
    total = len(rows)
    matched_now = 0
    skipped = 0
    failed = 0
    for index, row in enumerate(rows, start=1):
        # Match the OpenRefine update scenario: fetch only if colKey is blank.
        if row.get("colKey", "").strip():
            skipped += 1
        else:
            scientific_name = row.get("scientificName", "").strip()
            if scientific_name:
                try:
                    match = gbif_match(scientific_name)
                except RuntimeError as error:
                    failed += 1
                    print(f"Warning: {error}", file=sys.stderr)
                else:
                    row.update(match)
                    matched_now += 1
                if arguments.delay_seconds:
                    time.sleep(arguments.delay_seconds)

        if index % 100 == 0 or index == total:
            write_csv(fieldnames, rows)
            print(
                f"Processed {index}/{total} species "
                f"(new: {matched_now}, skipped: {skipped}, failed: {failed})",
                flush=True,
            )

    if not total:
        write_csv(fieldnames, rows)
    print(
        f"Updated {CSV_PATH} with COL XR species-match fields "
        f"(new: {matched_now}, skipped: {skipped}, failed: {failed})"
    )


if __name__ == "__main__":
    main()
