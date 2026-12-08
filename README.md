🌍 **English** | [Українська](README.uk.md) | [Русский](README.ru.md)

# GBIF checklists

This repository contains checklist datasets prepared and published by the [Ukrainian Nature Conservation Group (UNCG)](https://uncg.org.ua/). See [UNCG's publisher page on GBIF](https://www.gbif.org/uk/publisher/ca2fd897-6108-4361-91f8-b39dc8d12d13) for published datasets.

The registry, `data/checklist_dataset_registry.csv`, lists 42 checklists and maps each `dataset_key` to a `checklists_folder`. It also records titles, DOIs, licences, and output modes. The file is tab-delimited despite its `.csv` extension.

## Repository layout

| Path | Contents |
| --- | --- |
| `data/checklist_dataset_registry.csv` | Dataset registry and folder mapping. |
| `data/<checklists_folder>/raw/` | Downloaded GBIF metadata JSON, Darwin Core Archive ZIP, and extracted archive files. |
| `data/<checklists_folder>/processed/` | Space for processed data for each checklist. |
| `data/all_species_by_checklists.csv` | Species records combined from the checklist archives. |
| `data/all_species_by_checklists_vernacular_normalized.csv` | Normalized copy of the combined checklist records. |
| `data/normalized_vernacular_names.csv` | Original and normalized vernacular names, `dwca_id`, and the change flag for each record. |
| `data/unique_list_of_species.csv` | Unique scientific names, checklist membership, and COL XR matching results from the GBIF API. |
| [`scripts/Python/`](scripts/Python/README.md) | Python download and processing pipeline; see its README for steps and commands. |
| [`scripts/OpenRefine/`](scripts/OpenRefine/readme.md) | OpenRefine recipes for COL XR matching and column management. Older experiments are documented in [`idea/`](scripts/OpenRefine/idea/README.md). |

Run the Python scripts in numerical order from the repository root, starting with `python3 scripts/Python/01_download_checklists.py`. The [Python README](scripts/Python/README.md) describes the dependencies, inputs, outputs, and optional arguments.

The [data model](docs/data-model.md) explains the registry, checklist directories, and GBIF/COL XR matching columns.

## Licences

The repository's root [LICENSE](LICENSE) is **CC0 1.0 Universal**. Scripts under `scripts/` have a separate [MIT License](scripts/MIT%20License). Each checklist has its own `data/<checklists_folder>/LICENSE`; consult that file and the registry's `license` field before reusing a particular dataset. These dataset licences may differ from one another or from the repository licence.
