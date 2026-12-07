#!/usr/bin/env python3
"""Add GBIF v2 species-match results to data/unique_list_of_species.csv.

Run after script 04 from the project root:
python3 scripts/Python/05_match_species_with_gbif.py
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
DATA_DIR = ROOT / "data"
CSV_PATH = DATA_DIR / "unique_list_of_species.csv"
MATCH_URL = "https://api.gbif.org/v2/species/match"
TIMEOUT_SECONDS = 30
MAX_ATTEMPTS = 3
MATCH_FIELDS = ("taxonKey", "matchType", "confidence", "timeTaken")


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


def gbif_match(scientific_name: str) -> dict[str, str]:
    """Return fields required by the output table for one scientific name."""
    query = urlencode({"scientificName": scientific_name})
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
            usage = payload.get("usage")
            diagnostics = payload.get("diagnostics")
            return {
                "taxonKey": text_value(usage.get("key")) if isinstance(usage, dict) else "",
                "matchType": text_value(diagnostics.get("matchType")) if isinstance(diagnostics, dict) else "",
                "confidence": text_value(diagnostics.get("confidence")) if isinstance(diagnostics, dict) else "",
                "timeTaken": text_value(diagnostics.get("timeTaken")) if isinstance(diagnostics, dict) else "",
            }
        except HTTPError as error:
            if error.code in {400, 404}:
                return {field: "" for field in MATCH_FIELDS}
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
    """Atomically persist completed GBIF matches so the next run can resume."""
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
        fieldnames = [field for field in reader.fieldnames if field not in MATCH_FIELDS]
        rows = list(reader)

    fieldnames.extend(MATCH_FIELDS)
    total = len(rows)
    matched_now = 0
    skipped = 0
    failed = 0
    for index, row in enumerate(rows, start=1):
        if row.get("matchType") and row.get("confidence"):
            skipped += 1
        else:
            scientific_name = row.get("scientificName", "").strip()
            try:
                match = gbif_match(scientific_name) if scientific_name else {field: "" for field in MATCH_FIELDS}
            except RuntimeError as error:
                failed += 1
                match = {field: "" for field in MATCH_FIELDS}
                print(f"Warning: {error}", file=sys.stderr)
            else:
                matched_now += 1
            row.update(match)
            if arguments.delay_seconds:
                time.sleep(arguments.delay_seconds)

        if index % 100 == 0 or index == total:
            write_csv(fieldnames, rows)
            print(
                f"Processed {index}/{total} species "
                f"(new: {matched_now}, skipped: {skipped}, failed: {failed})",
                flush=True,
            )

    print(
        f"Updated {CSV_PATH} with GBIF species-match fields "
        f"(new: {matched_now}, skipped: {skipped}, failed: {failed})"
    )


if __name__ == "__main__":
    main()
