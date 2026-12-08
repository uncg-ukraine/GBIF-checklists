🌍 [English](data-model.md) | **Українська** | [Русский](data-model.ru.md)

# Модель даних

## Реєстр

Файл [`data/checklist_dataset_registry.csv`](../data/checklist_dataset_registry.csv) укладено автором репозиторію вручну на основі [вивантаження з GBIF із фільтрами за чеклістами UNCG і ліцензією CC0](https://www.gbif.org/uk/dataset/search?publishingOrg=ca2fd897-6108-4361-91f8-b39dc8d12d13&type=CHECKLIST&license=CC0_1_0). Попри розширення `.csv`, роздільник у файлі — **табуляція**. Кожен рядок описує один чекліст.

| Поле | Значення |
| --- | --- |
| `id` | Локальний ідентифікатор рядка реєстру. |
| `dataset_key` | UUID набору даних у GBIF; використовується в запиті до API та назвах вихідних файлів. |
| `title` | Назва набору даних. |
| `doi` | DOI набору даних. |
| `license` | Код ліцензії набору; перед використанням також перевірте `LICENSE` у папці чекліста. |
| `url_dataset` | Сторінка набору даних у GBIF. |
| `scope_note` | Примітка про охоплення або тлумачення чекліста. |
| `checklists_folder` | Назва папки чекліста в `data/` та стовпця належності до нього в зведеній таблиці унікальних видів. |
| `output_mode` | `boolean_presence` — ознака присутності; `category_value` — значення з `threatStatus`. |
| `publishing_organization_key` | UUID організації-видавця в GBIF. |
| `publishing_organization_title` | Назва видавця. |
| `publishing_country` | Код країни видавця. |

## Файли та етапи обробки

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

У `raw/` містяться відповідь GBIF із метаданими, завантажений архів Darwin Core та розпаковані файли. Склад файлів архіву залежить від набору даних; їхню структуру описує `meta.xml`. Папка `processed/` призначена для оброблених даних окремого чекліста й наразі містить файл-заповнювач `.gitkeep`. Скрипти зберігають підсумкові й проміжні CSV безпосередньо в `data/`.

Python-скрипт 02 створює `all_species_by_checklists.csv` із записів Taxon і VernacularName, а за наявності Distribution додає значення `threatStatus`. Він зберігає `dataset_key`, `dwca_id` (ID основного запису архіву) та `dwca_taxonID` (вихідний ID таксона).

Скрипт 03 нормалізує народні назви в окремій копії `all_species_by_checklists_vernacular_normalized.csv`. Для кожного вихідного рядка він записує `original_vernacularName`, `normalized_vernacularName`, `dwca_id` та `is_normalized` у `normalized_vernacular_names.csv`. Ознака має значення `true`, якщо назва змінилася, та `false` в інших випадках.

Скрипт 04 читає нормалізовану копію та групує рядки за `scientificName` у `unique_list_of_species.csv`, об’єднує різні народні назви та створює стовпець для кожного `checklists_folder` із реєстру. Стовпці категорій містять унікальні значення `threatStatus`; стовпці присутності містять `true`, якщо назва є в чеклісті.

## Поля зіставлення

Python-скрипт 05 та сценарій OpenRefine `update_COL_key.json` запитують COL XR через `/v2/species/match` із параметром `checklistKey=7ddf754f-d193-4cc9-b351-99906754a03b`. Python-скрипт додає або заповнює наведені нижче поля `col*` у `unique_list_of_species.csv` та пропускає рядки із заповненим `colKey`.

| Стовпці | Джерело та значення |
| --- | --- |
| `colUsageKey`, `colMatchedName`, `colMatchedCanonicalName`, `colMatchedAuthorship`, `colMatchedRank`, `colMatchedStatus`, `colMatchedGenericName`, `colMatchedSpecificEpithet` | Поля `usage` — знайденого використання назви в COL XR. |
| `colAcceptedUsageKey`, `colAcceptedName`, `colAcceptedCanonicalName`, `colAcceptedAuthorship`, `colAcceptedRank`, `colAcceptedGenericName`, `colAcceptedSpecificEpithet` | Поля `acceptedUsage` — прийнятого використання, якщо воно окремо присутнє у відповіді. |
| `colKingdom`, `colPhylum`, `colClass`, `colOrder`, `colFamily` | Назви відповідних рангів із масиву `classification`. |
| `colMatchType`, `colMatchConfidence`, `colMatchTimeTaken` | Технічні показники зіставлення з `diagnostics`; вони не описують таксономічний статус запису чекліста. |
| `colKey` | Переважний ключ COL XR: `colAcceptedUsageKey`, якщо він є, інакше `colUsageKey`. |

В обох випадках `colMatchedRank` і `colAcceptedRank` переводяться в нижній регістр. Ключ COL XR — зовнішній результат зіставлення; він не стає автоматично полем `taxonID`, `scientificNameID`, `acceptedNameUsageID` чи `originalNameUsageID` вихідного чекліста.
