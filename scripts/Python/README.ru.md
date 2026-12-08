🌍 [English](README.md) | [Українська](README.uk.md) | **Русский**

# Скрипты обработки чеклистов

Запускайте скрипты по порядку из корня репозитория с Python 3. Для скрипта 02 требуется пакет `defusedxml`. Реестр `data/checklist_dataset_registry.csv` содержит поля `dataset_key` и `checklists_folder`, определяющие расположение каждого набора данных.

| Этап | Скрипт | Назначение |
| --- | --- | --- |
| 01 | `01_download_checklists.py` | Скачивает метаданные каждого набора из GBIF в JSON и архив Darwin Core в ZIP. Сохраняет их в `data/<checklists_folder>/raw/` и распаковывает архив там же. Существующие файлы сохраняются, если не указан `--force`. |
| 02 | `02_get_list_of_species.py` | Читает ZIP-архивы и объединяет данные Taxon, VernacularName и, при наличии, Distribution в `data/all_species_by_checklists.csv`. Из Distribution берётся `threatStatus`. |
| 03 | `03_normalize_vernacular_names.py` | Сохраняет исходный `data/all_species_by_checklists.csv`, восстанавливает украинские названия с ошибочно прочитанной кодировкой Windows-1251 и переводит первую букву каждого `vernacularName` в верхний регистр в `data/all_species_by_checklists_vernacular_normalized.csv`. В `data/normalized_vernacular_names.csv` записывает исходное и нормализованное имя, `dwca_id` и признак `is_normalized` для каждой записи. |
| 04 | `04_create_unique_list_of_species.py` | Читает нормализованный CSV и создаёт `data/unique_list_of_species.csv`: одна строка на научное название, столбцы принадлежности чеклистам названы по `checklists_folder`. Поле реестра `output_mode` определяет, будет ли в столбце категория или признак присутствия. |
| 05 | `05_match_species_with_gbif.py` | Сопоставляет научные названия с COL XR через GBIF API v2 и записывает 24 поля `col*` в итоговый CSV. Обрабатывает строки с научным названием и пустым `colKey`. |

```bash
python3 -m pip install defusedxml
python3 scripts/Python/01_download_checklists.py
python3 scripts/Python/02_get_list_of_species.py
python3 scripts/Python/03_normalize_vernacular_names.py
python3 scripts/Python/04_create_unique_list_of_species.py
python3 scripts/Python/05_match_species_with_gbif.py
```

Параметр `--force` на этапе 01 повторно скачивает и распаковывает архивы. На этапе 01 для скачивания архива используется `curl`, если первая попытка вернула файл другого формата.

В таблице соответствий на этапе 03 поле `is_normalized` равно `true`, если итоговое название отличается от исходного, и `false` в остальных случаях.

На этапе 05 по умолчанию между запросами выдерживается пауза 0,1 секунды; изменить её можно через `--delay-seconds N`. Каждые 100 строк результаты записываются в CSV, чтобы после прерывания можно было продолжить работу. Этап 04 пересоздаёт итоговый CSV. Чтобы продолжить сопоставление и сохранить уже записанные результаты COL XR, запускайте этап 05 отдельно.
