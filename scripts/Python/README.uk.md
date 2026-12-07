🌍 [English](README.md) | [Русский](README.ru.md) | **Українська**

# Скрипти обробки чеклістів

Запускайте скрипти послідовно з кореня репозиторію за допомогою Python 3. Для скрипту 02 потрібен пакет `defusedxml`. Реєстр `data/checklist_dataset_registry.csv` містить поля `dataset_key` і `checklists_folder`, які визначають розташування кожного набору даних.

| Етап | Скрипт | Призначення |
| --- | --- | --- |
| 01 | `01_download_checklists.py` | Завантажує метадані кожного набору з GBIF у JSON та архів Darwin Core у ZIP. Зберігає їх у `data/<checklists_folder>/raw/` і розпаковує архів там само. Наявні файли зберігаються, якщо не вказано `--force`. |
| 02 | `02_get_list_of_species.py` | Читає ZIP-архіви та об’єднує дані Taxon, VernacularName і, за наявності, Distribution у `data/all_species_by_checklists.csv`. З Distribution береться `threatStatus`. |
| 03 | `03_normalize_vernacular_names.py` | Перетворює першу літеру кожного `vernacularName` на велику в об’єднаному CSV. Оновлює файл на місці. |
| 04 | `04_create_unique_list_of_species.py` | Створює `data/unique_list_of_species.csv`: один рядок на наукову назву, стовпці належності до чеклістів названі за `checklists_folder`. Поле реєстру `output_mode` визначає, чи містить стовпець категорію, чи ознаку присутності. |
| 05 | `05_match_species_with_gbif.py` | Звертається до GBIF API v2 для зіставлення видів і додає до підсумкового CSV `taxonKey`, `matchType`, `confidence` та `timeTaken`. Пропускає рядки, де вже заповнені `matchType` і `confidence`. |

```bash
python3 -m pip install defusedxml
python3 scripts/Python/01_download_checklists.py
python3 scripts/Python/02_get_list_of_species.py
python3 scripts/Python/03_normalize_vernacular_names.py
python3 scripts/Python/04_create_unique_list_of_species.py
python3 scripts/Python/05_match_species_with_gbif.py
```

Параметр `--force` на етапі 01 повторно завантажує та розпаковує архіви. На етапі 05 стандартна пауза між запитами становить 0,1 секунди; її можна змінити через `--delay-seconds N`. Кожні 100 рядків результати записуються до CSV, щоб після переривання можна було продовжити роботу.
