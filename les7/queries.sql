-- Домашнє завдання 7
-- Аналіз витрат на пальне
-- База даних: my_app.db

-- Частина 1. Прості SELECT-запити

-- Запит 1. У яких поїздках витрачено понад 20 літрів пального?
-- Результат: знайдено 3 поїздки.
-- Найбільша витрата становила 39 літрів 19.11.2026.

SELECT date, fuel_liters
FROM trips
WHERE fuel_liters > 20
ORDER BY fuel_liters DESC;

-- Запит 2. Які три маршрути є найдовшими?
-- Результат: Katowice-Gdansk — 520 км,
-- Katowice-Poznan — 380 км, Katowice-Warszawa — 300 км.

SELECT name, distance_km
FROM routes
ORDER BY distance_km DESC
LIMIT 3;

-- Запит 3. У яких поїздках витрати на пальне перевищили 100 PLN?
-- Результат: знайдено 5 поїздок.
-- Найдорожча поїздка відбулася 19.11.2026 — 253.50 PLN.

SELECT date,
       ROUND(fuel_liters * price_per_liter, 2) AS cost_pln
FROM trips
WHERE fuel_liters * price_per_liter > 100
ORDER BY cost_pln DESC;

-- Частина 2. Об'єднання таблиць (JOIN)

-- Запит 4. За якими маршрутами витрати на пальне перевищили 100 PLN?
-- Результат: знайдено 5 поїздок.
-- Найдорожча поїздка — Katowice-Gdansk, 253.50 PLN.

SELECT t.date,
       r.name,
       ROUND(t.fuel_liters * t.price_per_liter, 2) AS cost_pln
FROM trips AS t
INNER JOIN routes AS r
    ON t.route_id = r.id
WHERE t.fuel_liters * t.price_per_liter > 100
ORDER BY cost_pln DESC;

-- Запит 5. За якими маршрутами ще не було жодної поїздки?
-- Результат: знайдено 1 маршрут без поїздок.
-- Katowice-Bielsko-Biala — 60 км.

SELECT r.name, r.distance_km
FROM routes AS r
LEFT JOIN trips AS t
    ON r.id = t.route_id
WHERE t.id IS NULL;

-- Частина 3. Агрегатні функції та групування даних

-- Запит 6. Скільки поїздок здійснено кожним використаним
-- маршрутом і скільки пального витрачено загалом?
-- Результат: 12 використаних маршрутів.
-- Katowice-Krakow — 3 поїздки, 19.4 л пального.

SELECT r.name,
       COUNT(*) AS trip_count,
       ROUND(SUM(t.fuel_liters), 2) AS total_liters
FROM trips AS t
INNER JOIN routes AS r
    ON t.route_id = r.id
GROUP BY r.name
ORDER BY total_liters DESC;

-- Запит 7. Якими маршрутами здійснено більше однієї поїздки?
-- Результат: знайдено 2 маршрути.
-- Katowice-Krakow — 3 поїздки, Katowice-Gliwice — 2 поїздки.

SELECT r.name,
       COUNT(*) AS trip_count
FROM trips AS t
INNER JOIN routes AS r
    ON t.route_id = r.id
GROUP BY r.name
HAVING COUNT(*) > 1
ORDER BY trip_count DESC;