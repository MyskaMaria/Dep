def format_report(statistics: dict, warnings: list[str]) -> str:
    """Формує текстовий звіт про витрати на пальне."""

    lines = []

    lines.append("=" * 50)
    lines.append("АНАЛІЗ ВИТРАТ НА ПАЛЬНЕ")
    lines.append("=" * 50)

    if warnings:
        lines.append("")
        lines.append("ПОПЕРЕДЖЕННЯ:")

        for warning in warnings:
            lines.append(f"- {warning}")

    lines.append("")
    lines.append("ЗАГАЛЬНА СТАТИСТИКА")
    lines.append("-" * 50)

    total_records = statistics["trip_count"] + len(warnings)

    lines.append(f"Усього записів: {total_records}")
    lines.append(f"Коректних поїздок: {statistics['trip_count']}")
    lines.append(f"Пропущено записів: {len(warnings)}")

    lines.append("")
    lines.append("ВИТРАТИ НА ПАЛЬНЕ")
    lines.append("-" * 50)

    lines.append(f"Загальна відстань: {statistics['total_distance']:.2f} км")
    lines.append(f"Витрачено пального: {statistics['total_fuel']:.2f} л")
    lines.append(f"Загальна вартість: {statistics['total_cost']:.2f} zł")
    lines.append(f"Середня витрата: {statistics['average_consumption']:.2f} л/100 км")
    lines.append(f"Вартість 1 км: {statistics['cost_per_km']:.2f} zł")

    lines.append("")
    lines.append("НАЙДОРОЖЧА ПОЇЗДКА")
    lines.append("-" * 50)

    lines.append(f"Маршрут: {statistics['most_expensive_route']}")
    lines.append(f"Вартість: {statistics['most_expensive_cost']:.2f} zł")

    lines.append("=" * 50)

    return "\n".join(lines)