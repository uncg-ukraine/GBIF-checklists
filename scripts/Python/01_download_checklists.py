"""Download checklist metadata and Darwin Core Archives from the registry.

Run from any directory: python scripts/Python/01_download_checklists.py
Use --force to replace archives and extracted files already present.
"""

import argparse
import csv
import json
import re
import shutil
import subprocess
import tempfile
import urllib.parse
import urllib.request
import zipfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = ROOT / "data"
REGISTRY = DATA_DIR / "checklist_dataset_registry.csv"
DATASET_KEY_FIELD = "dataset_key"
CHECKLISTS_FOLDER_FIELD = "checklists_folder"
RAW_FOLDER_NAME = "raw"
API = "https://api.gbif.org/v1/dataset/"
HEADERS = {"User-Agent": "GBIF-checklists-downloader/1.0"}


def get_json(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers=HEADERS), timeout=60) as response:
        return json.load(response)


def archive_url(dataset, dataset_key):
    endpoints = dataset.get("endpoints", [])
    for endpoint in endpoints:
        if endpoint.get("type") == "DWC_ARCHIVE" and endpoint.get("url"):
            return endpoint["url"]
    raise ValueError(f"GBIF dataset {dataset_key} has no DWC_ARCHIVE endpoint")


def save_json(dataset, destination):
    with tempfile.NamedTemporaryFile(
        mode="w", encoding="utf-8", dir=destination.parent, suffix=".json", delete=False
    ) as tmp:
        temporary = Path(tmp.name)
        try:
            json.dump(dataset, tmp, ensure_ascii=False, indent=2)
            tmp.write("\n")
            tmp.flush()
            temporary.replace(destination)
        finally:
            temporary.unlink(missing_ok=True)


def archive_name(url, dataset_key):
    name = Path(urllib.parse.unquote(urllib.parse.urlsplit(url).path)).name
    if not name.lower().endswith(".zip") or name in ("", ".zip"):
        return f"{dataset_key}.zip"
    return name


def extracted_name(filename):
    stem = Path(filename).stem
    stem = re.sub(r"^dwca-", "", stem, flags=re.IGNORECASE)
    stem = re.sub(r"-v\d+(?:\.\d+)*$", "", stem, flags=re.IGNORECASE)
    return stem


def download(url, destination):
    with tempfile.NamedTemporaryFile(dir=destination.parent, suffix=".zip", delete=False) as tmp:
        temporary = Path(tmp.name)
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=HEADERS), timeout=120) as response:
                content_type = response.headers.get("Content-Type", "unknown")
                shutil.copyfileobj(response, tmp)
            tmp.flush()
            if not zipfile.is_zipfile(temporary):
                with temporary.open("rb") as response_file:
                    preview = repr(response_file.read(120))
                print(
                    f"Non-ZIP response from {url} "
                    f"(Content-Type: {content_type}, first bytes: {preview}); retrying with curl",
                    flush=True,
                )
                try:
                    result = subprocess.run(
                        [
                            "curl", "--fail", "--location", "--silent", "--show-error",
                            "--max-time", "120", url, "--output", str(temporary),
                        ],
                        capture_output=True,
                        text=True,
                        timeout=130,
                        check=False,
                    )
                except (FileNotFoundError, subprocess.TimeoutExpired) as error:
                    raise ValueError(f"Unable to download ZIP from {url} with curl: {error}") from error
                if result.returncode != 0:
                    raise ValueError(f"Unable to download ZIP from {url} with curl: {result.stderr.strip()}")
                if not zipfile.is_zipfile(temporary):
                    raise ValueError(f"Server returned a non-ZIP file from {url}, including the curl retry")
            with zipfile.ZipFile(temporary) as archive:
                bad_entry = archive.testzip()
                if bad_entry is not None:
                    raise ValueError(f"Corrupt ZIP archive from {url}: {bad_entry}")
            temporary.replace(destination)
        finally:
            temporary.unlink(missing_ok=True)


def unpack(source, destination, force):
    if destination.exists() and not force:
        return False
    with tempfile.TemporaryDirectory(dir=source.parent) as tmp:
        staging = Path(tmp) / "contents"
        staging.mkdir()
        with zipfile.ZipFile(source) as archive:
            for entry in archive.infolist():
                path = Path(entry.filename)
                if path.is_absolute() or ".." in path.parts or entry.is_dir() and entry.filename == "":
                    raise ValueError(f"unsafe archive entry: {entry.filename}")
                if (entry.external_attr >> 16) & 0o170000 == 0o120000:
                    raise ValueError(f"archive symlink: {entry.filename}")
            archive.extractall(staging)
        if destination.exists():
            shutil.rmtree(destination)
        staging.replace(destination)
    return True


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--force", action="store_true", help="download and extract again")
    args = parser.parse_args()

    with REGISTRY.open(newline="", encoding="utf-8-sig") as file:
        rows = list(csv.DictReader(file, delimiter="\t"))

    failures = 0
    for row in rows:
        key = row[DATASET_KEY_FIELD].strip()
        folder = row[CHECKLISTS_FOLDER_FIELD].strip()
        if not key or not folder or folder in (".", "..") or "/" in folder or "\\" in folder:
            print(f"SKIP invalid registry row: {row.get('id', '?')}")
            failures += 1
            continue
        try:
            dataset = get_json(API + urllib.parse.quote(key, safe=""))
            raw = DATA_DIR / folder / RAW_FOLDER_NAME
            raw.mkdir(parents=True, exist_ok=True)
            json_path = raw / f"{key}.json"
            if args.force or not json_path.exists():
                save_json(dataset, json_path)
                print(f"Saved {json_path.relative_to(ROOT)}", flush=True)
            url = archive_url(dataset, key)
            zip_path = raw / archive_name(url, key)
            if args.force or not zip_path.exists():
                download(url, zip_path)
                print(f"Downloaded {zip_path.relative_to(ROOT)}", flush=True)
            else:
                print(f"Existing {zip_path.relative_to(ROOT)}", flush=True)
            target = raw / extracted_name(zip_path.name)
            if unpack(zip_path, target, args.force):
                print(f"Extracted {target.relative_to(ROOT)}", flush=True)
        except (OSError, ValueError, zipfile.BadZipFile, json.JSONDecodeError) as error:
            print(f"FAILED {folder} ({key}): {error}", flush=True)
            failures += 1
    if failures:
        raise SystemExit(f"Failed: {failures} of {len(rows)} checklists")


if __name__ == "__main__":
    main()
