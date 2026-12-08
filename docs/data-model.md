🌍 **English** | [Українська](data-model.uk.md) | [Русский](data-model.ru.md)

# Data model

## Registry

[`data/checklist_dataset_registry.csv`](../data/checklist_dataset_registry.csv) was compiled manually by the repository maintainer from a [GBIF search export filtered to UNCG checklist datasets with a CC0 licence](https://www.gbif.org/uk/dataset/search?publishingOrg=ca2fd897-6108-4361-91f8-b39dc8d12d13&type=CHECKLIST&license=CC0_1_0). The file uses **tabs** as separators despite its `.csv` extension. Each row represents one checklist.

| Field | Meaning |
| --- | --- |
| `id` | Local registry row identifier. |
| `dataset_key` | GBIF dataset UUID; used for the API request and raw file names. |
| `title` | Dataset title. |
| `doi` | Dataset DOI. |
| `license` | Licence code reported for the dataset; check the checklist's own `LICENSE` file before reuse. |
| `url_dataset` | Dataset page on GBIF. |
| `scope_note` | Note on the checklist's scope or interpretation. |
| `checklists_folder` | Name of the checklist's directory under `data/` and of its membership column in the generated unique-species table. |
| `output_mode` | `boolean_presence` for a presence flag, or `category_value` for values taken from `threatStatus`. |
| `publishing_organization_key` | GBIF UUID of the publishing organization. |
| `publishing_organization_title` | Publisher's name. |
| `publishing_country` | Publisher's country code. |

## Files and processing stages

```text
data/
  checklist_dataset_registry.csv
  <checklists_folder>/
    LICENSE
    raw/
      <dataset_key>.json
      <dataset_key>.zip
      <dataset_key>/
        meta.xml
        taxon.txt
        ...
    processed/
      .gitkeep
  all_species_by_checklists.csv
  all_species_by_checklists_vernacular_normalized.csv
  normalized_vernacular_names.csv
  unique_list_of_species.csv
```

`raw/` holds the GBIF dataset metadata response, its downloaded Darwin Core Archive, and the extracted files. Additional files inside an archive depend on the dataset; `meta.xml` describes their layout. `processed/` is reserved for processed files per checklist and currently contains a `.gitkeep` placeholder. The pipeline writes its CSV files directly under `data/`.

Python script 02 builds `all_species_by_checklists.csv` from Taxon and VernacularName records and optional Distribution `threatStatus` values. It retains `dataset_key`, `dwca_id` (archive core ID), and `dwca_taxonID` (source taxon ID).

Script 03 normalizes names in a separate copy, `all_species_by_checklists_vernacular_normalized.csv`. It also writes `normalized_vernacular_names.csv` with `original_vernacularName`, `normalized_vernacularName`, `dwca_id`, and `is_normalized` for each input row. The flag is `true` when the name changes and `false` otherwise.

Script 04 reads the normalized copy and groups rows by `scientificName` into `unique_list_of_species.csv`, combines distinct vernacular names, and creates one column per registry `checklists_folder`. Category columns collect distinct `threatStatus` values; presence columns contain `true` when the name occurs in that checklist.

## Matching fields

Python script 05 and the OpenRefine recipe `update_COL_key.json` both request COL XR from `/v2/species/match` with `checklistKey=7ddf754f-d193-4cc9-b351-99906754a03b`. The Python script adds or fills the following `col*` fields in `unique_list_of_species.csv` and skips rows with a populated `colKey`.

| Columns | Source and meaning |
| --- | --- |
| `colUsageKey`, `colMatchedName`, `colMatchedCanonicalName`, `colMatchedAuthorship`, `colMatchedRank`, `colMatchedStatus`, `colMatchedGenericName`, `colMatchedSpecificEpithet` | Fields of `usage`, the matched COL XR name usage. |
| `colAcceptedUsageKey`, `colAcceptedName`, `colAcceptedCanonicalName`, `colAcceptedAuthorship`, `colAcceptedRank`, `colAcceptedGenericName`, `colAcceptedSpecificEpithet` | Fields of `acceptedUsage`, when the response provides a separate accepted usage. |
| `colKingdom`, `colPhylum`, `colClass`, `colOrder`, `colFamily` | Names selected by rank from the response's `classification` array. |
| `colMatchType`, `colMatchConfidence`, `colMatchTimeTaken` | Technical matching diagnostics from `diagnostics`; they describe the match, not a checklist's taxonomic status. |
| `colKey` | Preferred COL XR key: `colAcceptedUsageKey` when present, otherwise `colUsageKey`. |

Both workflows lowercase `colMatchedRank` and `colAcceptedRank`. A COL XR key is an external matching result; it is not automatically the `taxonID`, `scientificNameID`, `acceptedNameUsageID`, or `originalNameUsageID` of a source checklist.
