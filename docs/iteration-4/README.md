# Итерация 4. Углубляем проектирование

Проект: «Оптимизация продуктовой корзины под бюджет и диету». Авторы: Дмитрий Подборнов, Антон Сосин, 2/233. Модель v1.1.

Объём: UC-03 и UC-06 (2 из 10, 20%). Термин MVC в задании трактуется как ядро продукта; MVC как архитектурный подход рассматривается отдельно. Проектная реализация, не работающая программа.

## План
1. Ревизия v1.0. 2. Дополнение обоих сценариев. 3. Декомпозиция по ответственности. 4. Интерфейсы и проверка согласованности. 5. Версионируемые материалы.

## Изменения
| ID | Замечание | Решение | Эффект |
| --- | --- | --- | --- |
| F-01 | BasketController возвращал BasketResult, хотя по HTTP передавался DTO. | Разделены BasketResult и HttpBasketResponse; BasketApiClient и toHttp. | UC-03/06: интерфейс не получает доменный объект. |
| F-02 | loadOwned: null не отличал отсутствие от сбоя хранилища. | ReadResult<T>: FOUND \| NOT_FOUND \| STORAGE_ERROR. | 404 только при отсутствии/чужом объекте; 503 при сбое. |
| F-03 | Сервис зависел от конкретных шлюзов и репозиториев. | Пять интерфейсов, реализации внедряются при старте. | Адаптеры заменяемы; домен не зависит от инфраструктуры. |
| F-04 | Проверка срока и версий была описана отдельно от точной границы записи. | Повторный контроль под блокировкой/условной записью; единая транзакция. | Отказ не меняет ни позиции, ни версию. |
| F-05 | Некоторые альтернативы были только в таблицах. | Добавлены break-условия в трассах и общий alt ответа. | Нет вызовов следующих операций после отказа. |

## Компоненты
| Компонент | Классы | Требует | Ответственность |
| --- | --- | --- | --- |
| Web UI | BasketView, BasketApiClient | HTTP contract | Отображение; DTO; без расчёта доверенной цены. |
| HTTP API | BasketController | IBasketUseCases | Аутентификация, проверка DTO, отображение ошибок. |
| Application | BasketService | IPlanReader, ICatalogGateway, IBasketOptimizer, IBasketRepository; Domain | Координация UC-03 и UC-06. |
| Domain | Buyer, Plan, Restriction, Need, Basket, Position, CatalogSnapshot, Offer, Product, Store, BasketRules | Нет инфраструктурных зависимостей | Правила и инварианты; вычисляемые значения. |
| Catalog adapter | CatalogGateway | Каталоги цен и состава | Нормализация и снимок; не сохраняет корзину. |
| Optimizer adapter | BasketOptimizer | Python solver | Подбор допустимого оптимального набора. |
| Persistence | PlanRepository, BasketRepository | PostgreSQL | Чтение владельца; атомарная запись. |

![Компоненты](diagrams/components.png)

![Пакеты](diagrams/packages.png)

## Спецификации
[UC-03 и UC-06, контракты и контрольные случаи](specifications.md)

## Проверка
`python docs/iteration-04/verify_model.py` — PASS: scope 2/10; 5 interface realizations; 24 declared call targets; no cycle in declared dependency graph. Это проверка артефактов, не тестирование приложения.

## Публикация
Скопировать `docs/iteration-04` в репозиторий проекта; выполнить `git add docs/iteration-04`, `git commit -m "docs: iteration 4 architecture and use-case realizations"`, `git push`. Не перезаписывать итерации 1–3.

## Источники
- Итерации 1–3 проекта.
- Задание итерации 4.
- https://www.uml-diagrams.org/component-diagrams-reference.html
- https://www.uml-diagrams.org/interface.html
- https://www.uml-diagrams.org/component.html
- Пример kinokassa по ссылке преподавателя недоступен при проверке; не использован.
