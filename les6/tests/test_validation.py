import pytest

from app.services import calculate_trip_cost, calculate_statistics
from app.data_loader import parse_row
from app.exceptions import InvalidTripError


# Тест 1. Розрахунок вартості поїздки
def test_calculate_trip_cost():
    trip = {
        "fuel_liters": 10,
        "price_per_liter": 6.50
    }

    assert calculate_trip_cost(trip) == 65.0


# Тест 2. Розрахунок загальної статистики
def test_calculate_statistics():
    trips = [
        {
            "route": "Katowice-Krakow",
            "distance_km": 100,
            "fuel_liters": 8,
            "price_per_liter": 6.50
        },
        {
            "route": "Katowice-Gliwice",
            "distance_km": 50,
            "fuel_liters": 4,
            "price_per_liter": 6.50
        }
    ]

    result = calculate_statistics(trips)

    assert result["trip_count"] == 2
    assert result["total_distance"] == 150
    assert result["total_fuel"] == 12
    assert result["total_cost"] == 78
    assert result["average_consumption"] == 8
    assert result["cost_per_km"] == pytest.approx(0.52)


# Тест 3. Перевірка коректного рядка
def test_valid_row():
    row = {
        "date": "2026-11-01",
        "route": "Katowice-Krakow",
        "distance_km": "100",
        "fuel_liters": "8",
        "price_per_liter": "6.50"
    }

    result = parse_row(row)

    assert result["distance_km"] == 100.0
    assert result["fuel_liters"] == 8.0
    assert result["price_per_liter"] == 6.50


# Тест 4. Перевірка від'ємної відстані
def test_negative_distance():
    row = {
        "date": "2026-11-01",
        "route": "Katowice-Krakow",
        "distance_km": "-100",
        "fuel_liters": "8",
        "price_per_liter": "6.50"
    }

    with pytest.raises(InvalidTripError):
        parse_row(row)


# Тест 5. Перевірка порожнього списку
def test_empty_trips():
    with pytest.raises(ValueError):
        calculate_statistics([])