🌍 **English** | [Українська](README.uk.md) | [Русский](README.ru.md)

# OpenRefine recipes

The JSON files in this directory are OpenRefine operation histories that enrich taxonomic data through the GBIF API. To apply one, open **Undo / Redo → Apply** in an OpenRefine project, paste the file contents, and confirm. Check that the required columns are present first.

| File | What it does | Required columns |
| --- | --- | --- |
| `GBIFAPI_metching.json` | For rows with an empty `scientificNameID`, matches `scientificName` through `/v1/species/match`. Fills empty `acceptedScientificName`, `taxonRank`, `kingdom`, `phylum`, `class`, `order`, `family`, `genus`, `specificEpithet`, and `scientificNameID` (from `usageKey`). | `scientificName`, `scientificNameID`, and all listed output columns |
| `GBIFAPI_add_key.json` | For rows with an empty `taxonKey`, matches `scientificName` through `/v2/species/match` against COL XR (`checklistKey=7ddf754f-d193-4cc9-b351-99906754a03b`). Writes the accepted usage key when available; otherwise, the matched usage key. | `scientificName`, `taxonKey` |
| `GBIFAPI_add_acceptedScientificName_by_taxonID.json` | For rows with a nonempty `taxonID` and an empty `acceptedScientificName`, fetches the COL XR taxon through `/v2/taxon/<checklistKey>/<taxonID>`. Writes `acceptedNameUsage` or the scientific name with authorship from the response. | `taxonID`, `acceptedScientificName` |

The recipes target only rows that meet their conditions and preserve already populated output values. Each creates a temporary API response column and removes it in its final operation. Requests use a 200 ms delay and response caching. Fetch errors are stored as OpenRefine cell errors (`store-error`), so review the results and error count after applying a recipe.

The recipes use different GBIF endpoints and taxonomies. Choose the recipe for the output column you need; you do not have to run all three.
