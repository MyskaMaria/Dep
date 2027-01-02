from contextlib import closing
import sqlite3

from database import DB_PATH


MIN_RECORDS = 30


def build_filters(filters=None):
    """Формує умови фільтрації та параметри SQL."""

    filters = filters or {}

    allowed_columns = {
        "work_year": "s.work_year",
        "experience_level": "s.experience_level",
        "company_location": "s.company_location",
        "work_mode": "s.work_mode",
        "job_title": "s.job_title",
        "source": "s.source"
    }

    conditions = []
    params = []

    for key, column in allowed_columns.items():
        value = filters.get(key)

        if value is not None and value != "":
            conditions.append(f"{column} = ?")
            params.append(value)

    where = ""

    if conditions:
        where = " WHERE " + " AND ".join(conditions)

    return where, params


def run_query(sql, params=()):
    """Виконує SQL-запит і повертає список словників."""

    if not DB_PATH.exists():
        raise FileNotFoundError(
            "Базу не знайдено. Запустіть prepare.py."
        )

    with closing(
        sqlite3.connect(
            DB_PATH.as_uri() + "?mode=ro",
            uri=True
        )
    ) as conn:

        conn.row_factory = sqlite3.Row

        rows = conn.execute(sql, params).fetchall()

        return [dict(row) for row in rows]


def get_analytics(filters=None):
    """Розраховує показники та відповіді на п'ять запитань."""

    where, params = build_filters(filters)

    avg_salary = """
        ROUND(
            SUM(s.salary_in_usd * 1.0 * s.source_count)
            / SUM(s.source_count), 2
        )
    """

    # Основні показники
    summary = run_query(f"""
        SELECT
            COUNT(*) AS records,
            COALESCE(SUM(s.source_count), 0) AS observations,
            COUNT(DISTINCT s.job_title) AS professions,
            COUNT(DISTINCT s.company_location) AS countries,
            {avg_salary} AS avg_salary_usd,
            ROUND(
                100.0 * SUM(
                    CASE WHEN s.remote_ratio = 100
                         THEN s.source_count ELSE 0 END
                ) / SUM(s.source_count), 2
            ) AS remote_percent
        FROM salary_records s
        {where}
    """, params)[0]

    # 1. Зарплати за рівнем досвіду
    experience = run_query(f"""
        SELECT
            e.label AS experience,
            COUNT(*) AS records,
            SUM(s.source_count) AS observations,
            {avg_salary} AS avg_salary_usd
        FROM salary_records s
        JOIN experience_levels e
            ON s.experience_level = e.code
        {where}
        GROUP BY e.code, e.label, e.sort_order
        ORDER BY e.sort_order
    """, params)

    # 2. Топ-10 професій за зарплатою
    top_jobs = run_query(f"""
        SELECT
            s.job_title,
            COUNT(*) AS records,
            SUM(s.source_count) AS observations,
            {avg_salary} AS avg_salary_usd
        FROM salary_records s
        {where}
        GROUP BY s.job_title
        HAVING COUNT(*) >= ?
        ORDER BY avg_salary_usd DESC, s.job_title
        LIMIT 10
    """, params + [MIN_RECORDS])

    # 3. Формати роботи та зарплати
    work_modes = run_query(f"""
        SELECT
            s.work_mode,
            COUNT(*) AS records,
            SUM(s.source_count) AS observations,
            {avg_salary} AS avg_salary_usd
        FROM salary_records s
        {where}
        GROUP BY s.work_mode
        ORDER BY observations DESC
    """, params)

    # 4. Країни з найбільшою часткою віддаленої роботи
    remote_countries = run_query(f"""
        SELECT
            s.company_location AS country,
            COUNT(*) AS records,
            SUM(s.source_count) AS observations,
            ROUND(
                100.0 * SUM(
                    CASE WHEN s.remote_ratio = 100
                         THEN s.source_count ELSE 0 END
                ) / SUM(s.source_count), 2
            ) AS remote_percent
        FROM salary_records s
        {where}
        GROUP BY s.company_location
        HAVING COUNT(*) >= ?
        ORDER BY remote_percent DESC, country
        LIMIT 10
    """, params + [MIN_RECORDS])

    # 5. Динаміка зарплат за роками
    years = run_query(f"""
        SELECT
            s.work_year,
            COUNT(*) AS records,
            SUM(s.source_count) AS observations,
            {avg_salary} AS avg_salary_usd
        FROM salary_records s
        {where}
        GROUP BY s.work_year
        ORDER BY s.work_year
    """, params)

    return {
        "summary": summary,
        "experience": experience,
        "top_jobs": top_jobs,
        "work_modes": work_modes,
        "remote_countries": remote_countries,
        "years": years
    }


if __name__ == "__main__":
    try:
        results = get_analytics()

        for name, result in results.items():
            print(f"\n--- {name.upper()} ---")
            print(result)

    except Exception as error:
        print(f"Помилка аналітики: {error}")