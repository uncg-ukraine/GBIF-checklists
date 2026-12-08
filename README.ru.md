🌍 [English](README.md) | [Українська](README.uk.md) | **Русский**

# Чеклисты GBIF

В этом репозитории собраны чеклисты, подготовленные и опубликованные [Украинской природоохранной группой (UNCG)](https://uncg.org.ua/). Опубликованные наборы данных представлены на [странице организации в GBIF](https://www.gbif.org/uk/publisher/ca2fd897-6108-4361-91f8-b39dc8d12d13).

Реестр `data/checklist_dataset_registry.csv` содержит 42 чеклиста и связывает каждый `dataset_key` с папкой `checklists_folder`. В нём также указаны названия, DOI, лицензии и режимы вывода. Несмотря на расширение `.csv`, разделитель в файле — табуляция.

## Структура репозитория

| Путь | Содержимое |
| --- | --- |
| `data/checklist_dataset_registry.csv` | Реестр наборов данных и соответствие папкам. |
| `data/<checklists_folder>/raw/` | JSON с метаданными GBIF, архив Darwin Core в ZIP и распакованные файлы. |
| `data/<checklists_folder>/processed/` | Папка для обработанных данных каждого чеклиста. |
| `data/all_species_by_checklists.csv` | Записи видов, объединённые из архивов чеклистов. |
| `data/all_species_by_checklists_vernacular_normalized.csv` | Сводные записи чеклистов с нормализованными народными названиями. |
| `data/normalized_vernacular_names.csv` | Исходное и нормализованное народное название, `dwca_id` и признак изменения для каждой записи. |
| `data/unique_list_of_species.csv` | Уникальные научные названия, принадлежность чеклистам и результаты сопоставления с COL XR через GBIF API. |
| [`scripts/Python/`](scripts/Python/README.ru.md) | Python-скрипты загрузки и обработки; этапы и команды описаны в их README. |
| [`scripts/OpenRefine/`](scripts/OpenRefine/readme.md) | Сценарии OpenRefine для сопоставления с COL XR и управления столбцами. Старые эксперименты описаны в [`idea/`](scripts/OpenRefine/idea/README.ru.md). |

Запускайте Python-скрипты по порядку из корня репозитория, начиная с `python3 scripts/Python/01_download_checklists.py`. Зависимости, входные и выходные файлы и дополнительные параметры приведены в [README для Python-скриптов](scripts/Python/README.ru.md).

[Модель данных](docs/data-model.ru.md) описывает реестр, папки чеклистов и столбцы сопоставления с GBIF/COL XR.

## Лицензии

Корневой [LICENSE](LICENSE) репозитория — **CC0 1.0 Universal**. Для скриптов в `scripts/` действует отдельная [MIT License](scripts/MIT%20License). У каждого чеклиста есть собственный файл `data/<checklists_folder>/LICENSE`: перед использованием конкретного набора данных сверяйтесь с ним и полем `license` в реестре. Лицензии чеклистов могут отличаться друг от друга и от лицензии репозитория.
