🌍 [English](README.md) | [Русский](README.ru.md) | **Українська**

# Сценарії OpenRefine

JSON-файли в цій папці — це історії операцій OpenRefine для доповнення таксономічних даних через GBIF API. Щоб застосувати сценарій, відкрийте **Undo / Redo → Apply** у проєкті OpenRefine, вставте вміст файла та підтвердьте застосування. Спочатку перевірте наявність потрібних стовпців.

| Файл | Що робить | Потрібні стовпці |
| --- | --- | --- |
| `GBIFAPI_metching.json` | Для рядків із порожнім `scientificNameID` зіставляє `scientificName` через `/v1/species/match`. Заповнює порожні `acceptedScientificName`, `taxonRank`, `kingdom`, `phylum`, `class`, `order`, `family`, `genus`, `specificEpithet` і `scientificNameID` (із `usageKey`). | `scientificName`, `scientificNameID` та всі перелічені цільові стовпці |
| `GBIFAPI_add_key.json` | Для рядків із порожнім `taxonKey` зіставляє `scientificName` через `/v2/species/match` із таксономією COL XR (`checklistKey=7ddf754f-d193-4cc9-b351-99906754a03b`). Записує ключ прийнятого таксона, якщо він є у відповіді; інакше — ключ знайденого таксона. | `scientificName`, `taxonKey` |
| `GBIFAPI_add_acceptedScientificName_by_taxonID.json` | Для рядків із заповненим `taxonID` і порожнім `acceptedScientificName` отримує таксон COL XR через `/v2/taxon/<checklistKey>/<taxonID>`. Записує `acceptedNameUsage` або наукову назву з авторством із відповіді. | `taxonID`, `acceptedScientificName` |

Сценарії обробляють лише рядки, що відповідають їхнім умовам, і не замінюють уже заповнені цільові значення. Кожен створює тимчасовий стовпець із відповіддю API та видаляє його останньою операцією. Для запитів задано затримку 200 мс і ввімкнено кешування відповідей. Помилки завантаження OpenRefine зберігає як помилки комірок (`store-error`), тому після застосування перевірте результати та кількість помилок.

Сценарії використовують різні кінцеві точки й таксономії GBIF. Обирайте сценарій за потрібним вихідним стовпцем; запускати всі три не обов’язково.
