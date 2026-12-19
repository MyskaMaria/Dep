import csv
from pathlib import Path

from app.exceptions import InvalidTripError


def parse_row(row: dict) -> dict:
    """Перевіряє один рядок CSV та перетворює дані."""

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
    """Завантажує поїздки та збирає попередження про помилки."""

    trips = []
    warnings = []

    try:
        with path.open(encoding="utf-8-sig", newline="") as file:
            reader = csv.DictReader(file)

            for line_number, row in enumerate(reader, start=2):
                try:
                    trip = parse_row(row)
                    trips.append(trip)

                except InvalidTripError as error:
                    warnings.append(
                        f"Рядок {line_number}: {error}. Пропущено."
                    )

    except FileNotFoundError as error:
        raise FileNotFoundError(
            f"Файл даних не знайдено: {path.name}"
        ) from error

    return trips, warnings