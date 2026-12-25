# Домашнє завдання 7
# Аналіз витрат на пальне
# Читання даних із бази SQLite

import sqlite3
from pathlib import Path

import pandas as pd

# Шлях до бази даних
DB_FILE = Path(__file__).resolve().parent / "my_app.db"

# Перевірка наявності бази даних
if not DB_FILE.is_file():
    raise SystemExit(
        f"Помилка: файл бази даних {DB_FILE.name} не знайдено."
    )

# Підключення до бази даних
conn = None

try:
    conn = sqlite3.connect(DB_FILE)

    # Запит 1. Поїздки з витратою пального понад задану кількість літрів

    min_liters = 20

    query_1 = """
    SELECT date, fuel_liters
    FROM trips
    WHERE fuel_liters > ?
    ORDER BY fuel_liters DESC;
    """

    result_1 = pd.read_sql_query(
        query_1, conn, params=(min_liters,)
    )

    print(f"Поїздки з витратою понад {min_liters} літрів:")
    print(result_1)
    print()

    # Запит 2. Маршрути з кількістю поїздок понад задане значення

    min_trips = 1

    query_2 = """
    SELECT r.name, COUNT(*) AS trip_count
    FROM trips AS t
    INNER JOIN routes AS r
        ON t.route_id = r.id
    GROUP BY r.name
    HAVING COUNT(*) > ?
    ORDER BY trip_count DESC;
    """

    result_2 = pd.read_sql_query(
        query_2, conn, params=(min_trips,)
    )

    print(f"Маршрути з кількістю поїздок понад {min_trips}:")
    print(result_2)

except (sqlite3.Error, pd.errors.DatabaseError) as error:
    raise SystemExit(
        "Помилка читання бази даних. "
        "Перевірте цілісність файлу та структуру таблиць.\n"
        f"Деталі: {error}"
    )

finally:
    # Закриваємо з'єднання навіть у разі помилки
    if conn is not None:
        conn.close()