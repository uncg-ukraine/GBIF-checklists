# Сопоставление названий с COL XR в OpenRefine

Сценарии в этой папке добавляют к таблице результаты сопоставления научных названий с Catalogue of Life Extended Release (COL XR) через GBIF API. Для работы в таблице нужен столбец `scientificName`. JSON-файлы применяются в OpenRefine через **Undo/Redo → Apply**.

| Файл | Назначение и применение |
| --- | --- |
| `add_COL_fields.json` | Добавляет 24 пустых поля `col*`, включая `colKey`, поля найденного и принятого названий, классификацию и диагностику сопоставления. Применяйте до `update_COL_key.json`, если этих полей ещё нет. |
| `update_COL_key.json` | Для строк с пустым `colKey` и заполненным `scientificName` запрашивает `/v2/species/match` с `checklistKey=7ddf754f-d193-4cc9-b351-99906754a03b`. Заполняет поля `col*`, переводит `colMatchedRank` и `colAcceptedRank` в нижний регистр. В `colKey` записывает `colAcceptedUsageKey`, если он есть, иначе `colUsageKey`. Временное поле `callAPIgbif` удаляется в конце. Строки с заполненным `colKey` не запрашиваются и не изменяются. Между запросами задана задержка 200 мс. |
| `remove_COL_fields.json` | Удаляет все 24 поля, добавляемые `add_COL_fields.json`. Применяйте, когда все эти поля присутствуют в таблице. |
| `prepare_add_COL_fields.py` | Создаёт JSON-сценарий добавления только тех полей `col*`, которых нет в экспортированном CSV. Новые поля размещаются после существующих. |
| `prepare_remove_COL_fields.py` | Создаёт JSON-сценарий удаления только тех полей `col*`, которые есть в экспортированном CSV. |

## Порядок работы

1. Если в таблице нет полей `col*`, примените `add_COL_fields.json`. Если часть полей уже есть, сначала создайте сокращённый сценарий с помощью `prepare_add_COL_fields.py`.
2. Примените `update_COL_key.json`, чтобы получить и записать результаты COL XR.
3. При необходимости удалите поля с помощью `remove_COL_fields.json`. Для таблицы с неполным набором полей используйте `prepare_remove_COL_fields.py`.

## Сценарий для таблицы с уже существующими полями

Экспортируйте текущий проект OpenRefine в CSV. Из корня репозитория выполните нужную команду:

```bash
python3 scripts/OpenRefine/prepare_add_COL_fields.py table.csv > missing_COL_fields.json
python3 scripts/OpenRefine/prepare_remove_COL_fields.py table.csv > remove_existing_COL_fields.json
```

Вместо `table.csv` укажите путь к экспортированному файлу. Полученный JSON загрузите в **Undo/Redo → Apply**. Python-скрипты читают только заголовки CSV, не меняют исходный файл и не обращаются к GBIF API. Если список операций удаления пуст (`[]`), удалять нечего.
