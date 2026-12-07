🌍 **English** | [Українська](README.uk.md) | [Русский](README.ru.md)

# Checklist processing scripts

Run these scripts in order from the repository root with Python 3. Script 02 requires the `defusedxml` package. The registry is `data/checklist_dataset_registry.csv`; its `dataset_key` and `checklists_folder` columns determine where each dataset is stored.

| Step | Script | Purpose |
| --- | --- | --- |
| 01 | `01_download_checklists.py` | Downloads each dataset's GBIF metadata as JSON and its Darwin Core Archive as ZIP. Stores both under `data/<checklists_folder>/raw/` and extracts the archive there. Existing files are kept unless `--force` is used. |
| 02 | `02_get_list_of_species.py` | Reads the ZIP archives and combines Taxon, VernacularName, and available Distribution data in `data/all_species_by_checklists.csv`. The Distribution data provides `threatStatus`. |
| 03 | `03_normalize_vernacular_names.py` | Capitalizes the first letter of each `vernacularName` in the combined CSV. Updates the file in place. |
| 04 | `04_create_unique_list_of_species.py` | Creates `data/unique_list_of_species.csv`: one row per scientific name, with membership columns named from `checklists_folder`. The registry's `output_mode` determines whether a column holds a category value or a presence flag. |
| 05 | `05_match_species_with_gbif.py` | Queries GBIF's v2 species matching API and adds `taxonKey`, `matchType`, `confidence`, and `timeTaken` to the unique species CSV. Skips rows where both `matchType` and `confidence` are already filled. |

```bash
python3 -m pip install defusedxml
python3 scripts/Python/01_download_checklists.py
python3 scripts/Python/02_get_list_of_species.py
python3 scripts/Python/03_normalize_vernacular_names.py
python3 scripts/Python/04_create_unique_list_of_species.py
python3 scripts/Python/05_match_species_with_gbif.py
```

Use `--force` with step 01 to download and extract again. Step 05 pauses 0.1 seconds between requests by default; change this with `--delay-seconds N`. It writes progress to the CSV every 100 rows so an interrupted run can resume.
