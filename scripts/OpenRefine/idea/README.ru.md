🌍 [English](README.md) | **Русский** | [Українська](README.uk.md)

# Сценарии OpenRefine

Файлы JSON в этой папке — истории операций OpenRefine для дополнения таксономических данных через GBIF API. Их можно применить к открытому проекту через **Undo / Redo → Apply**: вставить содержимое нужного файла и подтвердить применение. Перед запуском проверьте, что в таблице есть указанные ниже столбцы.

| Файл | Что делает | Необходимые столбцы |
| --- | --- | --- |
| `GBIFAPI_metching.json` | Для строк с пустым `scientificNameID` ищет `scientificName` через `/v1/species/match`. Заполняет пустые `acceptedScientificName`, `taxonRank`, `kingdom`, `phylum`, `class`, `order`, `family`, `genus`, `specificEpithet` и `scientificNameID` (`usageKey`). | `scientificName`, `scientificNameID` и все перечисленные целевые столбцы |
| `GBIFAPI_add_key.json` | Для строк с пустым `taxonKey` сопоставляет `scientificName` через `/v2/species/match` с таксономией COL XR (`checklistKey=7ddf754f-d193-4cc9-b351-99906754a03b`). Записывает ключ принятого таксона, если он указан в ответе, иначе ключ найденного таксона. | `scientificName`, `taxonKey` |
| `GBIFAPI_add_acceptedScientificName_by_taxonID.json` | Для строк с заполненным `taxonID` и пустым `acceptedScientificName` запрашивает таксон COL XR через `/v2/taxon/<checklistKey>/<taxonID>`. Записывает `acceptedNameUsage` либо научное название с авторством из ответа. | `taxonID`, `acceptedScientificName` |

Сценарии обрабатывают только строки, удовлетворяющие условиям в таблице; уже заполненные целевые значения не заменяются. Каждый создаёт временный столбец с ответом API и удаляет его в последней операции. Для запросов задана задержка 200 мс и включено кеширование ответов. Ошибки загрузки сохраняются OpenRefine как ошибки ячеек (`store-error`), поэтому после применения проверьте результат и счётчик ошибок.

Сценарии используют разные конечные точки и таксономии GBIF. Выбирайте сценарий по нужному выходному столбцу; запуск всех трёх подряд не обязателен.
