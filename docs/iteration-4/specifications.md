# Спецификации реализации v1.1

## Обязательные правила
- Владелец берётся из доверенной сессии, не из тела запроса.
- Plan — неизменяемая версия; Basket — агрегат. Цены и состав фиксируются в CatalogSnapshot, Offer, Product.
- Потребности по категориям положительны; целые упаковки, копейки, граммы. Минимизируется стоимость, при равенстве — мягкие ограничения, затем стабильный порядок идентификаторов.
- Непроверенные товары исключаются. NO_SOLUTION возможен только при доказанной несовместимости в полном проверенном снимке.
- Срок предложения: min(checkedAt + 24 ч, supplierUntil, promoUntil), без null; актуальность всех сохраняемых позиций проверяется после расчёта и перед фиксацией.
- Успешная запись UC-03 создаёт v1. UC-06 сохраняет тот же id, увеличивает версию на 1. При отказе прежние данные не меняются.
- ReadResult<T> = FOUND(value: T) | NOT_FOUND | STORAGE_ERROR. Check = OK | Failure(code, details). WriteResult = SAVED | CONFLICT | STALE | STORAGE_ERROR.
- BasketResult = Success(Basket) | Failure(code, details). HttpBasketResponse = {status, body: BasketDto | ErrorDto}; успешный BasketDto: id, version, status, positions, totalKop, validUntil. ErrorDto: code, details.
- POST /baskets: planId; PATCH /baskets/{basketId}/positions/{positionId}: expectedVersion, offerId, packs. Неизвестные поля запрещены. Неаутентифицированный запрос: 401. Вызовы клиента возвращают HTTP-результат асинхронно; UML указывает логический тип результата.
- create: в одной транзакции сохранить снимок, неизменяемые версии, позиции и корзину; конфликт id — STORAGE_ERROR. replace: заблокировать строку или условно обновить по id, owner, DRAFT, expectedVersion; проверить актуальность по времени БД после ожидания блокировки и непосредственно перед завершением записи; обновить позиции и итог в той же транзакции. При ошибке rollback. Физическая точность до момента commit не гарантируется, применяется согласованное окно проверки.
- UC-05 выдаёт кандидаты из сохранённого снимка; пригодность замены устанавливается только UC-06. UC-01/02/07 должны предоставить сохранённую версию плана. Это границы входов, а не новые завершённые реализации.

## UC-03 — Сформировать корзину
Предусловия: аутентификация, planId сохранённой версии. Постусловие: новый допустимый непустой черновик v1. Минимальная гарантия: нет нового черновика и нет изменения прежних.

| Шаг | Действие | Операции | Результат | Альтернативы |
| --- | --- | --- | --- | --- |
| 1–4 | Запрос и доверенная идентификация | BasketView → BasketApiClient → BasketController → IBasketUseCases | planId; ownerId только из сессии | Ввод валиден; иначе 401/422 до сервиса. |
| 5–6 | Чтение плана и проверка | IPlanReader.loadOwned; BasketRules.validatePlan | ReadResult<Plan>; Check | NOT_FOUND / STORAGE_ERROR / INVALID_PLAN; остановка. |
| 7–9 | Получить и нормализовать данные | ICatalogGateway.fetchOffers / fetchFood / buildSnapshot | OfferBatch; FoodBatch; SnapshotResult | Исключить непроверенные; DATA_UNAVAILABLE при недостатке. |
| 10 | Подобрать набор | IBasketOptimizer.solve | SolveResult | INFEASIBLE: NO_SOLUTION только при sourceComplete=true; иначе DATA_UNAVAILABLE. INTERRUPTED: TIMEOUT. |
| 11–12 | Создать и независимо проверить кандидат | Basket.createDraft; BasketRules.validateBasket | Basket; Check | DomainInvariantError / неверный кандидат: INVALID_CANDIDATE; срок: STALE; нет записи. |
| 13–14 | Сохранить и отобразить | IBasketRepository.create; BasketController.toHttp | WriteResult; HttpBasketResponse | 201 только SAVED; STALE/STORAGE_ERROR: отказ. |

![UC-03 A](diagrams/uc03-a.png)

![UC-03 B](diagrams/uc03-b.png)

## UC-06 — Заменить позицию
Предусловия: аутентификация, идентификаторы корзины, позиции, предложения и ожидаемая версия, число упаковок. Успех: тот же id, версия +1, актуальный допустимый результат; отказ: прежнее состояние неизменно.

| Шаг | Действие | Операции | Результат | Альтернативы |
| --- | --- | --- | --- | --- |
| 1–4 | Выбор позиции из UC-05 | BasketView → BasketApiClient → BasketController → IBasketUseCases | ReplaceCommand; ownerId из сессии | 401/422 до сервиса при неверном запросе. |
| 5–6 | Чтение и проверка версии | IBasketRepository.loadOwned; Basket.canEdit | ReadResult<Basket>; Boolean | NOT_FOUND / STORAGE_ERROR / CONFLICT. |
| 7 | Построить отдельный кандидат | Basket.withReplacement | Basket?; version=old+1 | null → INVALID_SELECTION. Исходная корзина неизменна. |
| 8 | Проверка всего результата | BasketRules.validateBasket | Check | STALE / DATA_UNAVAILABLE / RULE_VIOLATION. |
| 9–10 | Условная запись и ответ | IBasketRepository.replace; BasketController.toHttp | WriteResult; HttpBasketResponse | 200 только SAVED; CONFLICT / STALE / STORAGE_ERROR: rollback. |

![UC-06 A](diagrams/uc06-a.png)

![UC-06 B](diagrams/uc06-b.png)

![Общий ответ](diagrams/result-alt.png)

## Контракты
### BasketView
- `requestGeneration(planId: UUID): void`
- `requestReplacement(cmd: ReplaceCommand): void`

### BasketApiClient
- `generate(planId: UUID): HttpBasketResponse`
- `replace(cmd: ReplaceCommand): HttpBasketResponse`

### BasketController
- `generate(planId: UUID): HttpBasketResponse`
- `replace(cmd: ReplaceCommand): HttpBasketResponse`
- `toHttp(result: BasketResult, successStatus: Int32): HttpBasketResponse`

### IBasketUseCases
- `generate(ownerId: UUID, planId: UUID): BasketResult`
- `replace(ownerId: UUID, cmd: ReplaceCommand): BasketResult`

### IPlanReader
- `loadOwned(ownerId: UUID, planId: UUID): ReadResult<Plan>`

### ICatalogGateway
- `fetchOffers(plan: Plan): OfferBatch`
- `fetchFood(batch: OfferBatch): FoodBatch`
- `buildSnapshot(plan: Plan, offers: OfferBatch, food: FoodBatch, now: Instant): SnapshotResult`

### IBasketOptimizer
- `solve(plan: Plan, snapshot: CatalogSnapshot): SolveResult`

### IBasketRepository
- `loadOwned(ownerId: UUID, basketId: UUID): ReadResult<Basket>`
- `create(candidate: Basket): WriteResult`
- `replace(candidate: Basket, expectedVersion: Int32, ownerId: UUID): WriteResult`

### BasketRules
- `validatePlan(plan: Plan): Check`
- `validateBasket(basket: Basket, now: Instant): Check`

### Basket
- `createDraft(plan: Plan, snapshot: CatalogSnapshot, selection: Selection, now: Instant): Basket`
- `canEdit(expectedVersion: Int32): Boolean`
- `withReplacement(positionId: UUID, offerId: UUID, packs: Int32): Basket?`

### BasketService
- `generate(ownerId: UUID, planId: UUID): BasketResult`
- `replace(ownerId: UUID, cmd: ReplaceCommand): BasketResult`

### PlanRepository
- `loadOwned(ownerId: UUID, planId: UUID): ReadResult<Plan>`

### CatalogGateway
- `fetchOffers(plan: Plan): OfferBatch`
- `fetchFood(batch: OfferBatch): FoodBatch`
- `buildSnapshot(plan: Plan, offers: OfferBatch, food: FoodBatch, now: Instant): SnapshotResult`

### BasketOptimizer
- `solve(plan: Plan, snapshot: CatalogSnapshot): SolveResult`

### BasketRepository
- `loadOwned(ownerId: UUID, basketId: UUID): ReadResult<Basket>`
- `create(candidate: Basket): WriteResult`
- `replace(candidate: Basket, expectedVersion: Int32, ownerId: UUID): WriteResult`

## Ошибки
| Код | HTTP | Смысл |
| --- | --- | --- |
| INVALID_INPUT | 422 | Некорректный формат/количество. |
| NOT_FOUND | 404 | Отсутствует или не принадлежит пользователю. |
| INVALID_PLAN | 422 | Нарушен инвариант плана. |
| DATA_UNAVAILABLE | 503 | Недостаточно проверенных данных / неполный поиск. |
| NO_SOLUTION | 422 | Доказана несовместимость в полном проверенном снимке. |
| TIMEOUT | 503 | Решатель не доказал оптимальность. |
| INVALID_CANDIDATE | 500 | Внутренний дефект кандидата/решателя. |
| INVALID_SELECTION | 422 | Нет позиции/предложения в снимке. |
| RULE_VIOLATION | 422 | Бюджет, потребность или запрет нарушены. |
| CONFLICT | 409 | Статус/версия не совпадают. |
| STALE | 409 | Цена потеряла актуальность; требуется перерасчёт. |
| STORAGE_ERROR | 503 | Сбой хранения; не выдавать успешный результат. |

## Контрольные случаи (ожидаемые результаты, не фактические тесты)
| ID | Условия | Ожидается |
| --- | --- | --- |
| T01 | Бюджет 10000 коп.; потребность 1000 г; 2×500 г по 4000 коп. | UC-03: 201, итог 8000, v1. |
| T02 | Та же потребность; замена на 1×500 г при прочих равных. | UC-06: 422 RULE_VIOLATION; прежняя версия. |
| T03 | Два запроса замены версии 1, оба прочитали её. | Один 200/v2, второй 409 CONFLICT. |
| T04 | Одна из остающихся цен истекла после проверки сервиса. | 409 STALE при записи; rollback. |
| T05 | Сбой чтения плана/корзины. | 503 STORAGE_ERROR, не 404. |
| T06 | INFEASIBLE при sourceComplete=false. | 503 DATA_UNAVAILABLE, не NO_SOLUTION. |
| T07 | Решатель прерван без доказательства оптимальности. | 503 TIMEOUT; новый черновик не создан. |
| T08 | Выбор чужой корзины. | 404 NOT_FOUND, данные не раскрываются. |
| T09 | Ошибка вставки позиции после условного обновления версии. | 503 STORAGE_ERROR; откат всей транзакции. |
| T10 | Клиент присылает итоговую цену или ownerId. | 422 неизвестные поля; сервер не принимает их. |
| T11 | Источник возвращает товар с неизвестным составом. | Исключён; если данных недостаточно, DATA_UNAVAILABLE. |
| T12 | Заменён только просроченный товар, остальные актуальны и правила соблюдены. | UC-06: 200; проверяется только результирующий набор. |