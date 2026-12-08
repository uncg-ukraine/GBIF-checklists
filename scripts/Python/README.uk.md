🌍 [English](README.md) | **Українська** | [Русский](README.ru.md)

# Скрипти обробки чеклістів

Запускайте скрипти послідовно з кореня репозиторію за допомогою Python 3. Для скрипту 02 потрібен пакет `defusedxml`. Реєстр `data/checklist_dataset_registry.csv` містить поля `dataset_key` і `checklists_folder`, які визначають розташування кожного набору даних.

| Етап | Скрипт | Призначення |
| --- | --- | --- |
| 01 | `01_download_checklists.py` | Завантажує метадані кожного набору з GBIF у JSON та архів Darwin Core у ZIP. Зберігає їх у `data/<checklists_folder>/raw/` і розпаковує архів там само. Наявні файли зберігаються, якщо не вказано `--force`. |
| 02 | `02_get_list_of_species.py` | Читає ZIP-архіви та об’єднує дані Taxon, VernacularName і, за наявності, Distribution у `data/all_species_by_checklists.csv`. З Distribution береться `threatStatus`. |
| 03 | `03_normalize_vernacular_names.py` | Зберігає вихідний `data/all_species_by_checklists.csv`, відновлює українські назви з помилково прочитаним кодуванням Windows-1251 і перетворює першу літеру кожного `vernacularName` на велику в `data/all_species_by_checklists_vernacular_normalized.csv`. У `data/normalized_vernacular_names.csv` записує вихідну та нормалізовану назву, `dwca_id` і ознаку `is_normalized` для кожного запису. |
| 04 | `04_create_unique_list_of_species.py` | Читає нормалізований CSV і створює `data/unique_list_of_species.csv`: один рядок на наукову назву, стовпці належності до чеклістів названі за `checklists_folder`. Поле реєстру `output_mode` визначає, чи містить стовпець категорію, чи ознаку присутності. |
| 05 | `05_match_species_with_gbif.py` | Зіставляє наукові назви з COL XR через GBIF API v2 і записує 24 поля `col*` до підсумкового CSV. Опрацьовує рядки з науковою назвою та порожнім `colKey`. |

```bash
python3 -m pip install defusedxml
python3 scripts/Python/01_download_checklists.py
python3 scripts/Python/02_get_list_of_species.py
python3 scripts/Python/03_normalize_vernacular_names.py
python3 scripts/Python/04_create_unique_list_of_species.py
python3 scripts/Python/05_match_species_with_gbif.py
```

Параметр `--force` на етапі 01 повторно завантажує та розпаковує архіви. На етапі 01 для завантаження архіву використовується `curl`, якщо перша спроба повернула файл іншого формату.

У таблиці відповідностей на етапі 03 поле `is_normalized` дорівнює `true`, якщо підсумкова назва відрізняється від вихідної, та `false` в інших випадках.

На етапі 05 стандартна пауза між запитами становить 0,1 секунди; її можна змінити через `--delay-seconds N`. Кожні 100 рядків результати записуються до CSV, щоб після переривання можна було продовжити роботу. Етап 04 заново створює підсумковий CSV. Щоб продовжити зіставлення і зберегти вже записані результати COL XR, запускайте етап 05 окремо.
