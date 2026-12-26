def calculate_trip_cost(trip: dict) -> float:
    """Розраховує вартість пального для однієї поїздки."""

    return trip["fuel_liters"] * trip["price_per_liter"]


def calculate_statistics(trips: list[dict]) -> dict:
    """Розраховує загальну статистику поїздок."""

    if not trips:
        raise ValueError("Немає коректних даних для розрахунків")

    total_distance = sum(trip["distance_km"] for trip in trips)

    total_fuel = sum(trip["fuel_liters"] for trip in trips)

    total_cost = sum(calculate_trip_cost(trip) for trip in trips)

    average_consumption = total_fuel / total_distance * 100

    cost_per_km = total_cost / total_distance

    most_expensive_trip = max(trips, key=calculate_trip_cost)

    return {
        "trip_count": len(trips),
        "total_distance": total_distance,
        "total_fuel": total_fuel,
        "total_cost": total_cost,
        "average_consumption": average_consumption,
        "cost_per_km": cost_per_km,
        "most_expensive_route": most_expensive_trip["route"],
        "most_expensive_cost": calculate_trip_cost(most_expensive_trip)
    }