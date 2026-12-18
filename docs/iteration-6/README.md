# Итерация 6. Архитектура, ADR, интеграции и API

Дмитрий Подборнов и Антон Сосин • группа 2/233. Проект: Оптимизация продуктовой корзины под бюджет и диету.

- `Описание_архитектуры.md` — обновлённый архитектурный документ.
- `adr/` — 5 решений с альтернативами и последствиями.
- `diagrams/` — C4 L1/L2/L3, граф пакетов, последовательность UC-03; SVG и PNG, DOT для C4.
- `openapi.yaml`, `openapi.json` — спецификация 3.0.3, 4 операции, примеры и альтернативные ответы.
- `model-v1.3.json`, `trace-tables.json`, `previous-table-names.json` — трассировка и модель.
- `verify_contract.py`, `validation-result.json` — локальная структурная проверка.
- `integration-contracts.md` — проектные интеграционные контракты.

Проверка: `python -m pip install pyyaml fastapi jsonschema` (в изолированном окружении), затем `python verify_contract.py`. Проверка YAML, модели OpenAPI, ссылок, примеров и зависимостей; не заменяет полную валидацию OAS или тест HTTP. В Swagger Editor открыть https://editor.swagger.io/ → File → Import file → openapi.yaml; проверить панель ошибок. Фактически UI Swagger Editor не запускался, поэтому результат этой проверки не заявлен. Не использовать реальные токены или персональные данные.

Публикация: скопировать `docs/iteration-06` в корень существующего репозитория; `git add docs/iteration-06`; `git commit -m "docs: iteration 6 architecture and OpenAPI"`; `git push`. Загрузка в GitHub не выполнена автоматически.

Предыдущая рабочая SQLite-база относится к итерации 5; PostgreSQL и HTTP API в итерации 6 не запускались. Не выдавать проектные цели качества за фактические показатели.
