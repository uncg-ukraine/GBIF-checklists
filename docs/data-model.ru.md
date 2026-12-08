🌍 [English](data-model.md) | [Українська](data-model.uk.md) | **Русский**

# Модель данных

## Реестр

Файл [`data/checklist_dataset_registry.csv`](../data/checklist_dataset_registry.csv) составлен автором репозитория вручную на основании [выгрузки из GBIF с фильтрами по чеклистам UNCG и лицензии CC0](https://www.gbif.org/uk/dataset/search?publishingOrg=ca2fd897-6108-4361-91f8-b39dc8d12d13&type=CHECKLIST&license=CC0_1_0). Несмотря на расширение `.csv`, разделитель в файле — **табуляция**. Каждая строка описывает один чеклист.

| Поле | Значение |
| --- | --- |
| `id` | Локальный идентификатор строки реестра. |
| `dataset_key` | UUID набора данных в GBIF; используется в запросе к API и именах исходных файлов. |
| `title` | Название набора данных. |
| `doi` | DOI набора данных. |
| `license` | Код лицензии набора; перед использованием также проверьте `LICENSE` в папке чеклиста. |
| `url_dataset` | Страница набора данных в GBIF. |
| `scope_note` | Примечание об охвате или интерпретации чеклиста. |
| `checklists_folder` | Имя папки чеклиста в `data/` и столбца принадлежности этому чеклисту в сводной таблице уникальных видов. |
| `output_mode` | `boolean_presence` — признак присутствия; `category_value` — значение из `threatStatus`. |
| `publishing_organization_key` | UUID публикующей организации в GBIF. |
| `publishing_organization_title` | Название издателя. |
| `publishing_country` | Код страны издателя. |

## Файлы и этапы обработки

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

В `raw/` находятся ответ GBIF с метаданными, скачанный архив Darwin Core и распакованные файлы. Состав файлов архива зависит от набора данных; их структуру описывает `meta.xml`. Папка `processed/` предназначена для обработанных данных отдельного чеклиста и сейчас содержит файл-заполнитель `.gitkeep`. Скрипты сохраняют итоговые и промежуточные CSV непосредственно в `data/`.

Python-скрипт 02 строит `all_species_by_checklists.csv` из записей Taxon и VernacularName, а при наличии Distribution добавляет значения `threatStatus`. Он сохраняет `dataset_key`, `dwca_id` (ID основной записи архива) и `dwca_taxonID` (исходный ID таксона).

Скрипт 03 нормализует народные названия в отдельной копии `all_species_by_checklists_vernacular_normalized.csv`. Для каждой исходной строки он записывает `original_vernacularName`, `normalized_vernacularName`, `dwca_id` и `is_normalized` в `normalized_vernacular_names.csv`. Значение признака равно `true`, если имя изменилось, и `false` в остальных случаях.

Скрипт 04 читает нормализованную копию и группирует строки по `scientificName` в `unique_list_of_species.csv`, объединяет разные народные названия и создаёт столбец для каждого `checklists_folder` из реестра. Столбцы категорий содержат уникальные значения `threatStatus`; столбцы присутствия содержат `true`, если название есть в чеклисте.

## Поля сопоставления

Python-скрипт 05 и сценарий OpenRefine `update_COL_key.json` запрашивают COL XR через `/v2/species/match` с параметром `checklistKey=7ddf754f-d193-4cc9-b351-99906754a03b`. Python-скрипт добавляет или заполняет следующие поля `col*` в `unique_list_of_species.csv` и пропускает строки с заполненным `colKey`.

| Столбцы | Источник и значение |
| --- | --- |
| `colUsageKey`, `colMatchedName`, `colMatchedCanonicalName`, `colMatchedAuthorship`, `colMatchedRank`, `colMatchedStatus`, `colMatchedGenericName`, `colMatchedSpecificEpithet` | Поля `usage` — найденного употребления названия в COL XR. |
| `colAcceptedUsageKey`, `colAcceptedName`, `colAcceptedCanonicalName`, `colAcceptedAuthorship`, `colAcceptedRank`, `colAcceptedGenericName`, `colAcceptedSpecificEpithet` | Поля `acceptedUsage` — принятого употребления, если оно отдельно присутствует в ответе. |
| `colKingdom`, `colPhylum`, `colClass`, `colOrder`, `colFamily` | Названия соответствующих рангов из массива `classification`. |
| `colMatchType`, `colMatchConfidence`, `colMatchTimeTaken` | Технические показатели сопоставления из `diagnostics`; они не описывают таксономический статус записи чеклиста. |
| `colKey` | Предпочтительный ключ COL XR: `colAcceptedUsageKey`, если он есть, иначе `colUsageKey`. |

В обоих случаях `colMatchedRank` и `colAcceptedRank` переводятся в нижний регистр. Ключ COL XR — внешний результат сопоставления; он не становится автоматически полем `taxonID`, `scientificNameID`, `acceptedNameUsageID` или `originalNameUsageID` исходного чеклиста.
