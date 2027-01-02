from functools import lru_cache

import numpy as np
import pandas as pd

from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.pipeline import Pipeline
from sklearn.linear_model import Ridge
from sklearn.model_selection import train_test_split
from sklearn.metrics import mean_absolute_error, r2_score

from analytics import run_query


CATEGORICAL_FEATURES = [
    "job_title",
    "experience_level",
    "employment_type",
    "employee_residence",
    "company_location",
    "company_size",
    "remote_ratio"
]

NUMERIC_FEATURES = ["work_year"]

FEATURES = CATEGORICAL_FEATURES + NUMERIC_FEATURES

TARGET = "salary_in_usd"


@lru_cache(maxsize=1)
def train_model():
    """Навчає модель на очищених даних Kaggle із SQLite."""

    rows = run_query("""
        SELECT
            job_title,
            experience_level,
            employment_type,
            employee_residence,
            company_location,
            company_size,
            remote_ratio,
            work_year,
            salary_in_usd
        FROM salary_records
        WHERE source = ?
    """, ["kaggle"])

    df = pd.DataFrame(rows)

    if len(df) < 100:
        raise ValueError(
            "Недостатньо даних для навчання моделі"
        )

    X = df[FEATURES]
    y = df[TARGET]

    # 80% — навчання, 20% — тестування
    X_train, X_test, y_train, y_test = train_test_split(
        X,
        y,
        test_size=0.2,
        random_state=42
    )

    # Підготовка числових і категоріальних ознак
    preprocessor = ColumnTransformer(
        transformers=[
            (
                "categories",
                OneHotEncoder(handle_unknown="ignore"),
                CATEGORICAL_FEATURES
            ),
            (
                "numbers",
                StandardScaler(),
                NUMERIC_FEATURES
            )
        ]
    )

    model = Pipeline([
        ("preprocessor", preprocessor),
        ("regression", Ridge(alpha=10.0, solver="lsqr"))
    ])

    model.fit(X_train, y_train)

    predictions = np.maximum(0, model.predict(X_test))

    # Базова модель для порівняння
    baseline_predictions = np.full(
        len(y_test),
        float(y_train.median())
    )

    metrics = {
        "model": "Ridge Regression",
        "train_records": len(X_train),
        "test_records": len(X_test),
        "mae": round(
            mean_absolute_error(y_test, predictions), 2
        ),
        "r2": round(
            r2_score(y_test, predictions), 4
        ),
        "baseline_mae": round(
            mean_absolute_error(
                y_test, baseline_predictions
            ), 2
        )
    }

    options = {
        column: sorted(df[column].unique().tolist())
        for column in FEATURES
    }

    return model, metrics, options


def get_model_info():
    _, metrics, options = train_model()

    return {
        "metrics": metrics,
        "options": options
    }


def predict_salary(features):
    """Прогнозує річну та місячну зарплату в USD."""

    model, metrics, options = train_model()

    for name in FEATURES:
        if features.get(name) not in options[name]:
            raise ValueError(
                f"Невідоме значення параметра: {name}"
            )

    input_data = pd.DataFrame(
        [features],
        columns=FEATURES
    )

    predicted_salary = max(
        0.0,
        float(model.predict(input_data)[0])
    )

    return {
        "annual_salary_usd": round(predicted_salary, 2),
        "monthly_salary_usd": round(predicted_salary / 12, 2),
        "metrics": metrics
    }


if __name__ == "__main__":
    try:
        info = get_model_info()

        print("Модель успішно навчено!")

        for name, value in info["metrics"].items():
            print(f"{name}: {value}")

        example = {
            "job_title": "Data Analyst",
            "experience_level": "MI",
            "employment_type": "FT",
            "employee_residence": "PL",
            "company_location": "PL",
            "company_size": "M",
            "remote_ratio": 100,
            "work_year": 2025
        }

        print("\nПриклад прогнозу:")
        print(predict_salary(example))

    except Exception as error:
        print(f"Помилка моделі: {error}")