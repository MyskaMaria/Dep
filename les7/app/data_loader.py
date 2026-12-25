import sqlite3
from pathlib import Path

from app.config import BASE_DIR
from app.exceptions import InvalidTripError


def parse_row(row: dict) -> dict:
    """Перевіряє один запис із бази даних та перетворює дані."""

    try:
        date = row["date"]
        route = row["route"]
        distance = float(row["distance_km"])
        fuel = float(row["fuel_liters"])
        price = float(row["price_per_liter"])

    except KeyError as error:
        raise InvalidTripError(
            f"Відсутній стовпець: {error}"
        ) from error

    except (ValueError, TypeError) as error:
        raise InvalidTripError(
            "Некоректне або порожнє числове значення"
        ) from error

    if distance <= 0:
        raise InvalidTripError(
            "Відстань має бути більшою за нуль"
        )

    if fuel <= 0:
        raise InvalidTripError(
            "Кількість пального має бути більшою за нуль"
        )

    if price <= 0:
        raise InvalidTripError(
            "Ціна пального має бути більшою за нуль"
        )

    return {
        "date": date,
        "route": route,
        "distance_km": distance,
        "fuel_liters": fuel,
        "price_per_liter": price
    }


def load_trips(path: Path) -> tuple[list[dict], list[str]]:
    """Завантажує поїздки з бази SQLite та перевіряє дані."""

    # Параметр path залишено для сумісності з main.py
    db_file = BASE_DIR / "my_app.db"

    if not db_file.is_file():
        raise FileNotFoundError(
            f"Базу не знайдено: {db_file}"
        )

    trips = []
    warnings = []

    query = """
    SELECT t.id, t.date, r.name AS route, r.distance_km,
           t.fuel_liters, t.price_per_liter
    FROM trips AS t
    INNER JOIN routes AS r ON t.route_id = r.id
    ORDER BY t.id
    """

    conn = sqlite3.connect(db_file)

    try:
        conn.row_factory = sqlite3.Row

        for row in conn.execute(query):
            try:
                trips.append(parse_row(dict(row)))

            except InvalidTripError as error:
                warnings.append(
                    f"Поїздка {row['id']}: {error}. Пропущено."
                )

    finally:
        conn.close()

    return trips, warnings