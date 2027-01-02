from pathlib import Path
from contextlib import closing
import sqlite3
import logging


BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "careers.db"

log = logging.getLogger("database")


def save_to_database(df):
    """Створює базу та зберігає очищені дані."""

    with closing(sqlite3.connect(DB_PATH)) as conn:
        with conn:
            conn.execute("PRAGMA foreign_keys = ON")
            conn.execute("BEGIN")

            # Довідник рівнів досвіду
            conn.execute("""
                CREATE TABLE IF NOT EXISTS experience_levels (
                    code TEXT PRIMARY KEY,
                    label TEXT NOT NULL,
                    sort_order INTEGER NOT NULL
                )
            """)

            conn.executemany("""
                INSERT OR IGNORE INTO experience_levels
                (code, label, sort_order)
                VALUES (?, ?, ?)
            """, [
                ("EN", "Junior", 1),
                ("MI", "Middle", 2),
                ("SE", "Senior", 3),
                ("EX", "Executive", 4)
            ])

            # Основна таблиця
            conn.execute("""
                CREATE TABLE IF NOT EXISTS salary_records (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    work_year INTEGER NOT NULL,
                    experience_level TEXT NOT NULL,
                    employment_type TEXT NOT NULL,
                    job_title TEXT NOT NULL,
                    salary INTEGER NOT NULL CHECK (salary > 0),
                    salary_currency TEXT NOT NULL,
                    salary_in_usd INTEGER NOT NULL
                        CHECK (salary_in_usd > 0),
                    employee_residence TEXT NOT NULL,
                    remote_ratio INTEGER NOT NULL
                        CHECK (remote_ratio IN (0, 50, 100)),
                    company_location TEXT NOT NULL,
                    company_size TEXT NOT NULL,
                    source_count INTEGER NOT NULL DEFAULT 1
                        CHECK (source_count > 0),
                    work_mode TEXT NOT NULL,
                    monthly_salary_usd REAL NOT NULL,
                    source TEXT NOT NULL DEFAULT 'kaggle',
                    FOREIGN KEY (experience_level)
                        REFERENCES experience_levels(code)
                )
            """)

            existing = conn.execute(
                "SELECT COUNT(*) FROM salary_records"
            ).fetchone()[0]

            if existing > 0:
                log.info("База вже містить %s записів", existing)
                print("База вже заповнена. Дані не перезаписано.")
                return

            columns = [
                "id",
                "work_year",
                "experience_level",
                "employment_type",
                "job_title",
                "salary",
                "salary_currency",
                "salary_in_usd",
                "employee_residence",
                "remote_ratio",
                "company_location",
                "company_size",
                "source_count",
                "work_mode",
                "monthly_salary_usd"
            ]

            conn.executemany("""
                INSERT INTO salary_records (
                    id, work_year, experience_level,
                    employment_type, job_title, salary,
                    salary_currency, salary_in_usd,
                    employee_residence, remote_ratio,
                    company_location, company_size,
                    source_count, work_mode,
                    monthly_salary_usd
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, df[columns].itertuples(index=False, name=None))

            log.info("Збережено в SQLite: %s записів", len(df))

    print(f"Базу даних збережено: {DB_PATH.name}")