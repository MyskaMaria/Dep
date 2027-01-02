from pathlib import Path
import logging
import pandas as pd
from database import save_to_database


BASE_DIR = Path(__file__).resolve().parent
CSV_PATH = BASE_DIR / "salaries.csv"
LOG_PATH = BASE_DIR / "app.log"

logging.basicConfig(
    filename=LOG_PATH,
    encoding="utf-8",
    level=logging.INFO,
    format="%(asctime)s | %(name)s | %(levelname)s | %(message)s"
)

log = logging.getLogger("prepare")


def prepare_data():
    """Завантажує та очищує початковий датасет."""

    if not CSV_PATH.is_file():
        raise FileNotFoundError(
            "Файл salaries.csv не знайдено. Завантажте його з Kaggle."
        )

    df = pd.read_csv(
        CSV_PATH,
        keep_default_na=False,
        na_values=[""]
    )

    log.info("Завантажено записів: %s", len(df))

    # 1. Стандартизація назв колонок
    df.columns = (
        df.columns
        .str.strip()
        .str.lower()
        .str.replace(" ", "_")
    )

    numeric_columns = [
        "work_year",
        "salary",
        "salary_in_usd",
        "remote_ratio"
    ]

    text_columns = [
        "experience_level",
        "employment_type",
        "job_title",
        "salary_currency",
        "employee_residence",
        "company_location",
        "company_size"
    ]

    required_columns = numeric_columns + text_columns

    missing_columns = set(required_columns) - set(df.columns)

    if missing_columns:
        raise ValueError(
            f"Відсутні колонки: {sorted(missing_columns)}"
        )

    df = df[required_columns].copy()

    # 2. Перевірка типів даних
    for column in numeric_columns:
        df[column] = pd.to_numeric(
            df[column], errors="coerce"
        )

    for column in text_columns:
        df[column] = (
            df[column]
            .astype("string")
            .str.strip()
            .replace("", pd.NA)
        )

    log.info("Типи даних перевірено")

    # 3. Обробка пропущених значень
    before = len(df)
    df = df.dropna().copy()

    log.info(
        "Видалено рядків із пропусками: %s",
        before - len(df)
    )

    # 4. Перевірка допустимих значень
    before = len(df)

    df = df[
        df["work_year"].between(2020, 2025)
        & (df["salary"] > 0)
        & (df["salary_in_usd"] > 0)
        & df["remote_ratio"].isin([0, 50, 100])
        & df["experience_level"].isin(["EN", "MI", "SE", "EX"])
        & df["employment_type"].isin(["FT", "PT", "CT", "FL"])
        & df["company_size"].isin(["S", "M", "L"])
    ].copy()

    log.info(
        "Видалено некоректних записів: %s",
        before - len(df)
    )

    # 5. Об'єднання однакових рядків
    before = len(df)

    df = (
        df.groupby(required_columns, sort=False)
        .size()
        .reset_index(name="source_count")
    )

    log.info(
        "Об'єднано повторних рядків: %s",
        before - len(df)
    )

    # 6. Створення нових колонок
    df["work_mode"] = df["remote_ratio"].map({
        0: "On-site",
        50: "Hybrid",
        100: "Remote"
    })

    df["monthly_salary_usd"] = (
        df["salary_in_usd"] / 12
    ).round(2)

    df.insert(0, "id", range(1, len(df) + 1))

    log.info("Створено нові аналітичні колонки")
    log.info("Підготовлено унікальних записів: %s", len(df))

    return df


if __name__ == "__main__":
    try:
        cleaned_df = prepare_data()
        save_to_database(cleaned_df)

        print("Очищення даних успішно завершено!")
        print("Кількість записів:", len(cleaned_df))
        print("Початкових спостережень:",
              cleaned_df["source_count"].sum())

        print(cleaned_df.head())

    except Exception as error:
        log.exception("Помилка підготовки даних")
        print(f"Помилка: {error}")