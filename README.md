# pgvector-filter-recall-demo

[![Check](https://github.com/sproshchaev/pgvector-filter-recall-demo/actions/workflows/check.yml/badge.svg)](https://github.com/sproshchaev/pgvector-filter-recall-demo/actions/workflows/check.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

**Сергей Прощаев**

[![Website](https://img.shields.io/badge/prosoft.pages.dev-blue?logo=googlechrome&logoColor=white)](https://prosoft.pages.dev)
[![LinkedIn](https://img.shields.io/badge/LinkedIn-sproshchaev-0A66C2)](https://www.linkedin.com/in/sproshchaev/)
[![Habr](https://img.shields.io/badge/Habr-sproshchaev-65A3BE?logo=habr&logoColor=white)](https://habr.com/ru/users/sproshchaev/)

---

## 1. Что это

Стенд сравнивает точный векторный поиск и HNSW с фильтрами разной селективности в pgvector. Эксперимент для [статьи на Хабре](https://habr.com/ru/companies/otus/articles/1114344/).

## 2. Что внутри

- `schema.sql` создает синтетический набор документов и индекс HNSW.
- `experiment.py` выполняет запросы и сохраняет результаты с планами.
- `verify.py` проверяет расчет метрик и контрольные сценарии.

## 3. Требования

Docker с запущенным движком и Python 3.10+. Стенд использует PostgreSQL 17 и pgvector 0.8.7 из образа `pgvector/pgvector:0.8.7-pg17-bookworm`.

## 4. Быстрый старт

```bash
./run.sh
```

Скрипт запускает отдельный контейнер без опубликованных портов и останавливает его при выходе. Он печатает сводку и записывает планы и ID документов в `results/measurements.json`. GitHub Actions сохраняет этот файл как артефакт `measurements`.

## 5. Использование

Сначала сравните строки `rare,exact` и `rare,hnsw`. Столбец `returned` показывает размер выдачи, а `exact_hits` считает ID из точной десятки. Recall@10 равен `exact_hits / 10`. Затем сравните `strict` и `strict_limited`. В последнем режиме `max_scan_tuples` установлен в 50. Это приблизительный порог посещений, который проверяется при продолжении обхода.

Отдельно смотрите планы. Для режима `exact` проверяется отсутствие HNSW, для остальных режимов проверяется использование HNSW. На стенде режимы исполнения заданы намеренно, чтобы сравнить одинаковые условия поиска.

В [прогоне для коммита e3652e2](https://github.com/sproshchaev/pgvector-filter-recall-demo/actions/runs/46842756863) использовались PostgreSQL 17.12 и pgvector 0.8.7. В ячейках число возвращенных строк и recall@10:

| Коллекция | Подходит строк | Точный поиск | HNSW, off | HNSW, strict_order | HNSW, strict_order, max_scan_tuples = 50 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Без фильтра | 12 000 | 10 / 1,00 | 10 / 1,00 | 10 / 1,00 | 10 / 1,00 |
| common | 10 800 | 10 / 1,00 | 10 / 1,00 | 10 / 1,00 | 10 / 1,00 |
| regular | 1 080 | 10 / 1,00 | 4 / 0,40 | 10 / 1,00 | 5 / 0,50 |
| rare | 120 | 10 / 1,00 | 0 / 0,00 | 10 / 1,00 | 0 / 0,00 |

[Повторный прогон коммита 6c491b6](https://github.com/sproshchaev/pgvector-filter-recall-demo/actions/runs/46849283471/job/143349482724) воспроизвел таблицу. [Зафиксированный отчет по rare](evidence/rare-6c491b6.json) содержит фактические параметры сеансов, планы и ID. Для всех режимов `work_mem = 4MB` и `hnsw.scan_mem_multiplier = 1`. Параметры индекса заданы в `schema.sql`.

## 6. Ограничения

Синтетические векторы упорядочены по расстоянию от запроса. Коллекции размечены по ID, размеры и состав известны заранее. Стенд рассчитан на четыре фиксированных сценария, в каждом есть полная десятка точных соседей. Производительность и recall для рабочих эмбеддингов требуют замеров на собственном корпусе.

## 7. Лицензия

[MIT](LICENSE).

## 8. Полезные ссылки

- [Статья на Хабре](https://habr.com/ru/companies/otus/articles/1114344/)
- [Фильтрация в pgvector](https://github.com/pgvector/pgvector#filtering)
