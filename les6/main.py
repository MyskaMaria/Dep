from app.config import DATA_FILE
from app.data_loader import load_trips
from app.services import calculate_statistics
from app.report import format_report


def main() -> None:
    """Запускає програму аналізу витрат на пальне."""

    try:
        # Завантаження та перевірка даних
        trips, warnings = load_trips(DATA_FILE)

        # Розрахунок статистики
        statistics = calculate_statistics(trips)

        # Формування та виведення звіту
        report = format_report(statistics, warnings)
        print(report)

    except FileNotFoundError as error:
        print(f"Помилка: {error}")

    except ValueError as error:
        print(f"Помилка розрахунків: {error}")


if __name__ == "__main__":
    main()