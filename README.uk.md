🌍 [English](README.md) | **Українська** | [Русский](README.ru.md)

# Чеклісти GBIF

У цьому репозиторії зібрано чеклісти, підготовлені й опубліковані [Українською природоохоронною групою (УПГ / UNCG)](https://uncg.org.ua/). Опубліковані набори даних представлені на [сторінці організації в GBIF](https://www.gbif.org/uk/publisher/ca2fd897-6108-4361-91f8-b39dc8d12d13).

Реєстр `data/checklist_dataset_registry.csv` містить 42 чеклісти та пов’язує кожен `dataset_key` із папкою `checklists_folder`. У ньому також зазначено назви, DOI, ліцензії та режими виведення. Попри розширення `.csv`, роздільник у файлі — табуляція.

## Структура репозиторію

| Шлях | Вміст |
| --- | --- |
| `data/checklist_dataset_registry.csv` | Реєстр наборів даних і відповідність папкам. |
| `data/<checklists_folder>/raw/` | JSON із метаданими GBIF, архів Darwin Core у ZIP і розпаковані файли. |
| `data/<checklists_folder>/processed/` | Папка для опрацьованих даних кожного чекліста. |
| `data/all_species_by_checklists.csv` | Записи видів, об’єднані з архівів чеклістів. |
| `data/all_species_by_checklists_vernacular_normalized.csv` | Зведені записи чеклістів із нормалізованими народними назвами. |
| `data/normalized_vernacular_names.csv` | Вихідна й нормалізована народна назва, `dwca_id` та ознака зміни для кожного запису. |
| `data/unique_list_of_species.csv` | Унікальні наукові назви, належність до чеклістів і результати зіставлення з COL XR через GBIF API. |
| [`scripts/Python/`](scripts/Python/README.uk.md) | Python-скрипти завантаження й обробки; етапи та команди наведено в їхньому README. |
| [`scripts/OpenRefine/`](scripts/OpenRefine/readme.md) | Сценарії OpenRefine для зіставлення з COL XR і керування стовпцями. Попередні експерименти описано в [`idea/`](scripts/OpenRefine/idea/README.uk.md). |

Запускайте Python-скрипти послідовно з кореня репозиторію, починаючи з `python3 scripts/Python/01_download_checklists.py`. Залежності, вхідні та вихідні файли й додаткові параметри наведено в [README для Python-скриптів](scripts/Python/README.uk.md).

[Модель даних](docs/data-model.uk.md) описує реєстр, папки чеклістів і стовпці зіставлення з GBIF/COL XR.

## Ліцензії

Кореневий [LICENSE](LICENSE) репозиторію — **CC0 1.0 Universal**. Для скриптів у `scripts/` діє окрема [MIT License](scripts/MIT%20License). Кожен чекліст має власний файл `data/<checklists_folder>/LICENSE`: перед використанням конкретного набору даних перевіряйте його та поле `license` у реєстрі. Ліцензії чеклістів можуть відрізнятися одна від одної й від ліцензії репозиторію.
