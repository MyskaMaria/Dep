-- Перевірка якості та цілісності даних

-- 1. Перевірка цілісності бази даних
-- Очікуваний результат: ok

PRAGMA integrity_check;


-- 2. Перевірка зовнішніх ключів
-- Очікуваний результат: 0 рядків

PRAGMA foreign_key_check;


-- 3. Перевірка коректності відстаней
-- Очікуваний результат: 0 рядків

SELECT *
FROM routes
WHERE typeof(distance_km) NOT IN ('integer', 'real')
   OR distance_km <= 0;


-- 4. Перевірка кількості та ціни пального
-- Очікуваний результат: 0 рядків

SELECT *
FROM trips
WHERE typeof(fuel_liters) NOT IN ('integer', 'real')
   OR typeof(price_per_liter) NOT IN ('integer', 'real')
   OR fuel_liters <= 0
   OR price_per_liter <= 0;


-- 5. Пошук можливих дублікатів поїздок
-- Очікуваний результат: 0 рядків

SELECT date, route_id, fuel_liters, price_per_liter,
       COUNT(*) AS duplicate_count
FROM trips
GROUP BY date, route_id, fuel_liters, price_per_liter
HAVING COUNT(*) > 1;


-- 6. Перевірка порожніх назв маршрутів
-- Очікуваний результат: 0 рядків

SELECT *
FROM routes
WHERE name IS NULL OR TRIM(name) = '';