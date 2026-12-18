# Итерация 8 — трассировка сценариев

Основано на точной трассировке итерации 6; добавлены экраны 7 и узлы размещения 8. Префикс всех путей /api/v1. Узлы — проект, не развёрнутый стенд.

| Шаг сценария | Экран | API | Класс и метод | Таблицы | Узел размещения |
| --- | --- | --- | --- | --- | --- |
| UC-03 1–4 | Э1 | POST /baskets | BasketView.requestGeneration; BasketApiClient.generate; BasketController.generate; AuthGuard.authenticate; BasketService.generate | Нет: проверка JWT, ownerId из sub; запись отсутствует | Node.js |
| UC-03 5–6 | Э2 | POST /baskets | IPlanReader.loadOwned / PlanRepository; BasketRules.validatePlan | plans, plan_stores, plan_preferences, restrictions, needs | Node.js / PostgreSQL |
| UC-03 7–9 | Э2 | POST /baskets | ICatalogGateway.fetchOffers, fetchFood, buildSnapshot / CatalogGateway | Внешние каталоги; снимок в памяти, ещё нет записи | Node.js / внешние источники |
| UC-03 10 | Э2 | POST /baskets | IBasketOptimizer.solve / BasketOptimizer | Нет: Python получает DTO снимка | Node.js / Python |
| UC-03 11–12 | Э2 | POST /baskets | Basket.createDraft; BasketRules.validateBasket | Нет: кандидат в памяти | Node.js |
| UC-03 13–14 | Э3 | POST /baskets | IBasketRepository.create / BasketRepository; BasketController.toHttp | stores, products, product_ingredients, offers, catalog_snapshots, snapshot_offers, baskets, positions; v_basket_totals | Node.js / PostgreSQL |
| UC-06 1–4 | Э5 | PATCH /baskets/{basketId}/positions/{positionId} | BasketView.requestReplacement; BasketApiClient.replace; BasketController.replace; AuthGuard.authenticate; BasketService.replace | Нет: проверка JWT, ownerId из sub; запись отсутствует | Node.js |
| UC-06 5–6 | Э5 | PATCH (тот же путь) | IBasketRepository.loadOwned / BasketRepository; Basket.canEdit | baskets, plans, plan_stores, plan_preferences, positions, catalog_snapshots, snapshot_offers, offers, products, product_ingredients, stores, restrictions, needs | Node.js / PostgreSQL |
| UC-06 7–8 | Э5 | PATCH (тот же путь) | Basket.withReplacement; BasketRules.validateBasket | Нет: кандидат в памяти, данные загружены на предыдущем шаге | Node.js |
| UC-06 9–10 | Э5 → Э3/Э6 | PATCH (тот же путь) | IBasketRepository.replace / BasketRepository; BasketController.toHttp | baskets, positions (запись); plans, offers, products, product_ingredients, snapshot_offers, restrictions, needs (контроль); v_basket_totals | Node.js / PostgreSQL |
| UC-04* чтение | Э3 | GET /baskets/{basketId} | BasketController.get; BasketService.get; IBasketRepository.loadOwned | baskets, plans, positions, offers, products, stores; v_basket_totals | Node.js / PostgreSQL |
| UC-05* кандидаты | Э4 | GET /baskets/{basketId}/positions/{positionId}/alternatives | BasketController.listAlternatives; BasketService.listAlternatives; IBasketRepository.loadOwned; Basket.listCandidates | baskets, plans, plan_stores, plan_preferences, positions, catalog_snapshots, snapshot_offers, offers, products, product_ingredients, stores, restrictions, needs | Node.js / PostgreSQL |
