from pathlib import Path
from typing import Literal
from contextlib import closing
from datetime import date
from pydantic import BaseModel, Field, field_validator
from database import DB_PATH
from model import get_model_info, predict_salary
import logging
import sqlite3
import csv
import io
from fastapi.responses import Response

from fastapi import FastAPI, HTTPException, Query, Depends, Request
from fastapi.responses import JSONResponse

from analytics import run_query, build_filters, get_analytics


BASE_DIR = Path(__file__).resolve().parent

log = logging.getLogger("api")
log.setLevel(logging.INFO)

if not log.handlers:
    handler = logging.FileHandler(
        BASE_DIR / "app.log",
        encoding="utf-8"
    )

    handler.setFormatter(logging.Formatter(
        "%(asctime)s | %(name)s | %(levelname)s | %(message)s"
    ))

    log.addHandler(handler)


app = FastAPI(
    title="AI Career Navigator",
    description="API для аналізу зарплат у сфері AI, ML та Data Science",
    version="1.0.0"
)


# Логування HTTP-запитів
@app.middleware("http")
async def log_requests(request: Request, call_next):
    response = await call_next(request)

    level = (
        logging.WARNING
        if response.status_code >= 400
        else logging.INFO
    )

    log.log(
        level,
        "%s %s | status=%s",
        request.method,
        request.url.path,
        response.status_code
    )

    return response


# Обробка відсутньої бази
@app.exception_handler(FileNotFoundError)
async def missing_database(request: Request, error: FileNotFoundError):
    log.error("Базу даних не знайдено")

    return JSONResponse(
        status_code=503,
        content={
            "detail": "Базу не знайдено. Запустіть prepare.py."
        }
    )


# Обробка помилок SQLite
@app.exception_handler(sqlite3.DatabaseError)
async def database_error(request: Request, error: sqlite3.DatabaseError):
    log.error("Помилка SQLite: %s", error)

    return JSONResponse(
        status_code=500,
        content={"detail": "Помилка бази даних"}
    )


# Спільні параметри фільтрації
def get_filters(
    work_year: int | None = Query(None, ge=2020, le=2100),
    experience_level: Literal["EN", "MI", "SE", "EX"] | None = None,
    company_location: str | None = Query(None, min_length=2, max_length=2),
    work_mode: Literal["On-site", "Hybrid", "Remote"] | None = None,
    job_title: str | None = Query(None, max_length=200),
    source: Literal["kaggle", "user"] | None = None
):
    return {
        "work_year": work_year,
        "experience_level": experience_level,
        "company_location": (
            company_location.upper()
            if company_location else None
        ),
        "work_mode": work_mode,
        "job_title": job_title,
        "source": source
    }


@app.get("/")
def home():
    return {
        "project": "AI Career Navigator",
        "status": "running",
        "documentation": "/docs"
    }


@app.get("/api/records")
def get_records(
    filters: dict = Depends(get_filters),
    limit: int = Query(100, ge=1, le=1000),
    offset: int = Query(0, ge=0)
):
    where, params = build_filters(filters)

    records = run_query(f"""
        SELECT s.*, e.label AS experience_name
        FROM salary_records s
        JOIN experience_levels e
            ON s.experience_level = e.code
        {where}
        ORDER BY s.id
        LIMIT ? OFFSET ?
    """, params + [limit, offset])

    total = run_query(f"""
        SELECT COUNT(*) AS total
        FROM salary_records s
        {where}
    """, params)[0]["total"]

    if total == 0:
        log.warning("За фільтрами нічого не знайдено")

    return {
        "total": total,
        "items": records
    }


@app.get("/api/records/{record_id}")
def get_record(record_id: int):
    records = run_query("""
        SELECT s.*, e.label AS experience_name
        FROM salary_records s
        JOIN experience_levels e
            ON s.experience_level = e.code
        WHERE s.id = ?
    """, [record_id])

    if not records:
        log.warning("Запис %s не знайдено", record_id)

        raise HTTPException(
            status_code=404,
            detail="Запис не знайдено"
        )

    return records[0]


@app.get("/api/analytics")
def analytics(filters: dict = Depends(get_filters)):
    return get_analytics(filters)


@app.get("/api/options")
def options():
    columns = [
        "work_year",
        "experience_level",
        "company_location",
        "work_mode",
        "job_title"
    ]

    return {
        column: [
            row[column]
            for row in run_query(f"""
                SELECT DISTINCT {column}
                FROM salary_records
                ORDER BY {column}
            """)
        ]
        for column in columns
    }


# Модель для перевірки введених даних
class SalaryInput(BaseModel):
    work_year: int = Field(ge=2020, le=date.today().year)
    experience_level: Literal["EN", "MI", "SE", "EX"]
    employment_type: Literal["FT", "PT", "CT", "FL"]
    job_title: str = Field(min_length=2, max_length=200)
    salary_in_usd: int = Field(gt=0, le=10000000)
    employee_residence: str = Field(pattern=r"^[A-Z]{2}$")
    company_location: str = Field(pattern=r"^[A-Z]{2}$")
    remote_ratio: Literal[0, 50, 100]
    company_size: Literal["S", "M", "L"]

    @field_validator("job_title", mode="before")
    @classmethod
    def clean_title(cls, value):
        return value.strip() if isinstance(value, str) else value

    @field_validator(
        "employee_residence",
        "company_location",
        mode="before"
    )
    @classmethod
    def clean_country(cls, value):
        return value.strip().upper() if isinstance(value, str) else value


def open_write_connection():
    if not DB_PATH.exists():
        raise FileNotFoundError("Базу не знайдено")

    conn = sqlite3.connect(
        DB_PATH.as_uri() + "?mode=rw",
        uri=True
    )

    conn.execute("PRAGMA foreign_keys = ON")

    return conn


def record_values(data: SalaryInput):
    """Формує перевірені значення для запису в SQLite."""

    work_mode = {
        0: "On-site",
        50: "Hybrid",
        100: "Remote"
    }[data.remote_ratio]

    return (
        data.work_year,
        data.experience_level,
        data.employment_type,
        data.job_title,
        data.salary_in_usd,
        "USD",
        data.salary_in_usd,
        data.employee_residence,
        data.remote_ratio,
        data.company_location,
        data.company_size,
        work_mode,
        round(data.salary_in_usd / 12, 2)
    )


def check_editable(conn, record_id):
    row = conn.execute(
        "SELECT source FROM salary_records WHERE id = ?",
        (record_id,)
    ).fetchone()

    if row is None:
        raise HTTPException(
            status_code=404,
            detail="Запис не знайдено"
        )

    if row[0] != "user":
        raise HTTPException(
            status_code=403,
            detail="Оригінальні дані Kaggle захищено від змін"
        )


# Створення запису
@app.post("/api/records", status_code=201)
def create_record(data: SalaryInput):

    with closing(open_write_connection()) as conn:
        with conn:
            cursor = conn.execute("""
                INSERT INTO salary_records (
                    work_year, experience_level,
                    employment_type, job_title,
                    salary, salary_currency,
                    salary_in_usd, employee_residence,
                    remote_ratio, company_location,
                    company_size, work_mode,
                    monthly_salary_usd,
                    source_count, source
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1, 'user')
            """, record_values(data))

            record_id = cursor.lastrowid

    log.info("Створено запис ID=%s", record_id)

    return get_record(record_id)


# Редагування запису
@app.put("/api/records/{record_id}")
def update_record(record_id: int, data: SalaryInput):

    with closing(open_write_connection()) as conn:
        with conn:
            conn.execute("BEGIN IMMEDIATE")
            check_editable(conn, record_id)

            conn.execute("""
                UPDATE salary_records
                SET work_year = ?,
                    experience_level = ?,
                    employment_type = ?,
                    job_title = ?,
                    salary = ?,
                    salary_currency = ?,
                    salary_in_usd = ?,
                    employee_residence = ?,
                    remote_ratio = ?,
                    company_location = ?,
                    company_size = ?,
                    work_mode = ?,
                    monthly_salary_usd = ?
                WHERE id = ?
            """, record_values(data) + (record_id,))

    log.info("Оновлено запис ID=%s", record_id)

    return get_record(record_id)


# Видалення запису
@app.delete("/api/records/{record_id}")
def delete_record(record_id: int):

    with closing(open_write_connection()) as conn:
        with conn:
            conn.execute("BEGIN IMMEDIATE")
            check_editable(conn, record_id)

            conn.execute(
                "DELETE FROM salary_records WHERE id = ?",
                (record_id,)
            )

    log.info("Видалено запис ID=%s", record_id)

    return {
        "message": "Запис успішно видалено",
        "id": record_id
    }


@app.get("/api/export")
def export_csv(filters: dict = Depends(get_filters)):
    where, params = build_filters(filters)

    rows = run_query(f"""
        SELECT s.*, e.label AS experience_name
        FROM salary_records s
        JOIN experience_levels e
            ON s.experience_level = e.code
        {where}
        ORDER BY s.id
    """, params)

    if not rows:
        raise HTTPException(
            status_code=404,
            detail="Немає даних для експорту"
        )

    output = io.StringIO()

    writer = csv.DictWriter(
        output,
        fieldnames=list(rows[0].keys())
    )

    writer.writeheader()

    for row in rows:
        safe_row = {
            key: (
                "'" + value
                if isinstance(value, str)
                and value.lstrip().startswith(("=", "+", "-", "@"))
                else value
            )
            for key, value in row.items()
        }

        writer.writerow(safe_row)

    log.info("Експортовано записів у CSV: %s", len(rows))

    return Response(
        content=output.getvalue().encode("utf-8-sig"),
        media_type="text/csv; charset=utf-8",
        headers={
            "Content-Disposition":
                "attachment; filename=ai_career_data.csv"
        }
    )

class PredictionInput(BaseModel):
    job_title: str = Field(min_length=2, max_length=200)
    experience_level: Literal["EN", "MI", "SE", "EX"]
    employment_type: Literal["FT", "PT", "CT", "FL"]
    employee_residence: str = Field(pattern=r"^[A-Z]{2}$")
    company_location: str = Field(pattern=r"^[A-Z]{2}$")
    company_size: Literal["S", "M", "L"]
    remote_ratio: Literal[0, 50, 100]
    work_year: int = Field(ge=2020, le=2025)


@app.get("/api/model")
def model_info():
    try:
        return get_model_info()

    except ValueError as error:
        log.error("Помилка моделі: %s", error)

        raise HTTPException(
            status_code=503,
            detail=str(error)
        )


@app.post("/api/predict")
def predict(data: PredictionInput):
    try:
        result = predict_salary(data.model_dump())

        log.info(
            "Прогноз зарплати: %s USD",
            result["annual_salary_usd"]
        )

        return result

    except ValueError as error:
        log.warning("Помилка прогнозування: %s", error)

        raise HTTPException(
            status_code=422,
            detail=str(error)
        )