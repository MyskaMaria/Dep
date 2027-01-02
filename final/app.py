from pathlib import Path
from datetime import date
import pycountry
import logging

import altair as alt
import pandas as pd
import requests
import streamlit as st


API_URL = "http://127.0.0.1:8000"
BASE_DIR = Path(__file__).resolve().parent

st.set_page_config(
    page_title="AI Career Navigator",
    page_icon="🚀",
    layout="wide",
    initial_sidebar_state="expanded"
)

log = logging.getLogger("ui")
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


EXPERIENCE = {
    "EN": "Junior",
    "MI": "Middle",
    "SE": "Senior",
    "EX": "Executive"
}

WORK_MODES = {
    "On-site": "Офіс",
    "Hybrid": "Гібрид",
    "Remote": "Віддалено"
}


def api_request(path, method="GET", params=None, payload=None):
    """Безпечне звернення до FastAPI."""

    try:
        response = requests.request(
            method,
            API_URL + path,
            params=params,
            json=payload,
            timeout=30
        )

        if response.status_code >= 400:
            detail = response.json().get("detail", "Помилка API")

            log.warning(
                "%s %s | status=%s",
                method, path, response.status_code
            )

            if isinstance(detail, list):
                for error in detail:
                    field = ".".join(
                        str(item) for item in error.get("loc", [])
                    )
                    st.error(f"{field}: {error.get('msg', '')}")
            else:
                st.error(detail)

            return None

        return response.json()

    except requests.RequestException as error:
        log.error("Помилка API: %s", error)

        st.error(
            "Не вдалося з'єднатися з API. "
            "Запустіть: python -m uvicorn api:app --reload"
        )
        return None

    except ValueError:
        log.error("API повернув некоректний JSON")
        st.error("Некоректна відповідь сервера")
        return None


def money(value):
    return f"${value:,.0f}" if value is not None else "—"


def country_name(code):
    """Перетворює код країни на повну назву."""

    country = pycountry.countries.get(alpha_2=code)

    if country:
        return f"{country.name} ({code})"

    return code


def filter_sidebar(options):
    """Створює інтерактивні фільтри."""

    st.sidebar.header("🔎 Фільтри")

    year = st.sidebar.selectbox(
        "Рік",
        [None] + sorted(options["work_year"], reverse=True),
        format_func=lambda x: "Усі роки" if x is None else str(x)
    )

    experience = st.sidebar.selectbox(
        "Рівень досвіду",
        [None, "EN", "MI", "SE", "EX"],
        format_func=lambda x: (
            "Усі рівні" if x is None else EXPERIENCE[x]
        )
    )

    country = st.sidebar.selectbox(
        "Країна роботодавця",
        [None] + options["company_location"],
        format_func=lambda x: (
            "Усі країни" if x is None else country_name(x)
        )
    )

    work_mode = st.sidebar.selectbox(
        "Формат роботи",
        [None] + options["work_mode"],
        format_func=lambda x: (
            "Усі формати" if x is None else WORK_MODES[x]
        )
    )

    job_title = st.sidebar.selectbox(
        "Професія",
        [None] + options["job_title"],
        format_func=lambda x: "Усі професії" if x is None else x
    )

    source = st.sidebar.selectbox(
        "Джерело даних",
        [None, "kaggle", "user"],
        format_func=lambda x: {
            None: "Усі записи",
            "kaggle": "Kaggle",
            "user": "Записи користувача"
        }[x]
    )

    filters = {
        "work_year": year,
        "experience_level": experience,
        "company_location": country,
        "work_mode": work_mode,
        "job_title": job_title,
        "source": source
    }

    return {
        key: value
        for key, value in filters.items()
        if value is not None
    }


def bar_chart(rows, label, value, title, color="#6366F1",
              horizontal=False):

    if not rows:
        st.info("Недостатньо даних для побудови діаграми.")
        return

    df = pd.DataFrame(rows)

    if horizontal:
        chart = alt.Chart(df).mark_bar(
            color=color,
            cornerRadiusEnd=5
        ).encode(
            x=alt.X(f"{value}:Q", title=title),
            y=alt.Y(
                f"{label}:N",
                sort="-x",
                title=None,
                axis=alt.Axis(
                    labelLimit=300,
                    labelFontSize=12
                )
            ),
            tooltip=list(df.columns)
        ).properties(height=max(200, len(df) * 32))

    else:
        chart = alt.Chart(df).mark_bar(
            color=color,
            cornerRadiusEnd=5
        ).encode(
            x=alt.X(
                f"{label}:N",
                sort=df[label].tolist(),
                title=None,
                axis=alt.Axis(labelAngle=0, labelFontSize=12)
            ),
            y=alt.Y(f"{value}:Q", title=title),
            tooltip=list(df.columns)
        ).properties(height=280)

    st.altair_chart(chart, width="stretch")


def render_dashboard(data):

    summary = data["summary"]

    if summary["records"] == 0:
        log.warning("Порожній результат фільтрації")
        st.warning("За вибраними фільтрами нічого не знайдено.")
        return

    # Основні показники
    col1, col2, col3 = st.columns(3)

    col1.metric("Спостереження", f'{summary["observations"]:,}')
    col2.metric("Середня річна зарплата",
                money(summary["avg_salary_usd"]))
    col3.metric("Віддалена робота",
                f'{summary["remote_percent"]:.2f}%')

    col4, col5, col6 = st.columns(3)

    col4.metric("Згруповані записи", f'{summary["records"]:,}')
    col5.metric("Професії", summary["professions"])
    col6.metric("Країни роботодавців", summary["countries"])

    st.divider()

    # Питання 1
    with st.container(border=True):
        st.subheader("1. Зарплати за рівнем досвіду")

        rows = data["experience"]

        bar_chart(
            rows,
            "experience",
            "avg_salary_usd",
            "Річна зарплата, USD"
        )

        if rows:
            best = max(rows, key=lambda x: x["avg_salary_usd"])

            st.success(
                f'Висновок: найвища середня зарплата '
                f'у вибірці — {best["experience"]}: '
                f'{money(best["avg_salary_usd"])}.'
            )

    # Питання 2
    with st.container(border=True):
        st.subheader("2. ТОП-10 професій за зарплатою")

        rows = data["top_jobs"]

        bar_chart(
            rows,
            "job_title",
            "avg_salary_usd",
            "Річна зарплата, USD",
            color="#0D9488",
            horizontal=True
        )

        st.caption("До рейтингу включено професії від 30 згрупованих записів.")

        if rows:
            st.success(
                f'Висновок: лідер рейтингу — {rows[0]["job_title"]} '
                f'із середньою зарплатою '
                f'{money(rows[0]["avg_salary_usd"])}.'
            )

    # Питання 3
    with st.container(border=True):
        st.subheader("3. Формати роботи та зарплати")

        rows = data["work_modes"]

        left, right = st.columns(2)

        with left:
            bar_chart(
                rows, "work_mode", "observations",
                "Кількість спостережень", "#8B5CF6"
            )

        with right:
            bar_chart(
                rows, "work_mode", "avg_salary_usd",
                "Річна зарплата, USD", "#F59E0B"
            )

        if rows:
            popular = max(rows, key=lambda x: x["observations"])
            best = max(rows, key=lambda x: x["avg_salary_usd"])

            st.success(
                f'Висновок: найпоширеніший формат — '
                f'{popular["work_mode"]}, а найвища середня '
                f'зарплата — {best["work_mode"]}: '
                f'{money(best["avg_salary_usd"])}.'
            )

    # Питання 4
    with st.container(border=True):
        st.subheader("4. Країни за часткою віддаленої роботи")

        rows = [
            {**row, "country": country_name(row["country"])}
            for row in data["remote_countries"]
        ]

        bar_chart(
            rows,
            "country",
            "remote_percent",
            "Частка віддаленої роботи, %",
            color="#0284C7",
            horizontal=True
        )

        st.caption(
            "Рейтинг розраховано в межах вибраних фільтрів "
            "для країн від 30 згрупованих записів."
        )

        if rows:
            st.success(
                f'Висновок: найбільша частка віддаленої роботи '
                f'серед країн рейтингу — {rows[0]["country"]}: '
                f'{rows[0]["remote_percent"]:.2f}%.'
            )

    # Питання 5
    with st.container(border=True):
        st.subheader("5. Динаміка зарплат за роками")

        rows = data["years"]

        if rows:
            df = pd.DataFrame(rows)

            chart = alt.Chart(df).mark_line(
                point=True,
                color="#6366F1",
                strokeWidth=3
            ).encode(
                x=alt.X("work_year:O", title="Рік"),
                y=alt.Y(
                    "avg_salary_usd:Q",
                    title="Річна зарплата, USD"
                ),
                tooltip=[
                    "work_year",
                    "avg_salary_usd",
                    "observations"
                ]
            ).properties(height=300)

            st.altair_chart(chart, width="stretch")

            first = rows[0]
            last = rows[-1]

            if len(rows) > 1:
                change = (
                    last["avg_salary_usd"] /
                    first["avg_salary_usd"] - 1
                ) * 100

                st.success(
                    f'Висновок: зміна середньої зарплати '
                    f'між {first["work_year"]} та '
                    f'{last["work_year"]} роками: {change:+.2f}%.'
                )
            else:
                st.success(
                    f'Середня зарплата за {first["work_year"]} рік: '
                    f'{money(first["avg_salary_usd"])}.'
                )

            st.caption(
                "Порівняння описує вибірки різних років, "
                "а не зміну зарплати тих самих працівників."
            )


def render_records(filters, total):
    """Показує відфільтровані записи з пагінацією."""

    st.subheader("📋 База зарплат")

    if total == 0:
        st.warning("За вибраними фільтрами нічого не знайдено.")
        return

    st.write(f"Знайдено записів: **{total:,}**")

    page_size = st.selectbox(
        "Записів на сторінці",
        [25, 50, 100, 250],
        index=1
    )

    total_pages = max(
        1, (total + page_size - 1) // page_size
    )

    page = st.number_input(
        "Сторінка",
        min_value=1,
        max_value=total_pages,
        value=1,
        step=1,
        key=f"page_{filters}_{page_size}_{total}"
    )

    params = {
        **filters,
        "limit": page_size,
        "offset": (page - 1) * page_size
    }

    result = api_request("/api/records", params=params)

    if result is None:
        return

    df = pd.DataFrame(result["items"])

    if df.empty:
        st.info("Записів не знайдено.")
        return

    columns = {
        "id": "ID",
        "work_year": "Рік",
        "job_title": "Професія",
        "experience_name": "Досвід",
        "company_location": "Країна",
        "work_mode": "Формат роботи",
        "salary_in_usd": "Річна зарплата, USD",
        "monthly_salary_usd": "Місячна зарплата, USD",
        "source_count": "Спостереження",
        "source": "Джерело"
    }

    st.dataframe(
        df[list(columns)].rename(columns=columns),
        hide_index=True,
        width="stretch"
    )

    st.caption(f"Сторінка {page} із {total_pages}")

    export_url = requests.Request(
        "GET",
        API_URL + "/api/export",
        params=filters
    ).prepare().url

    st.link_button(
        "⬇️ Завантажити всі відфільтровані дані (CSV)",
        export_url
    )


EMPLOYMENT_TYPES = {
    "FT": "Повна зайнятість",
    "PT": "Часткова зайнятість",
    "CT": "Контракт",
    "FL": "Фриланс"
}

COMPANY_SIZES = {
    "S": "Мала",
    "M": "Середня",
    "L": "Велика"
}

REMOTE_TYPES = {
    0: "Офіс",
    50: "Гібрид",
    100: "Віддалено"
}


def salary_form(key, record=None):
    """Спільна форма додавання та редагування."""

    record = record or {}

    with st.form(key, clear_on_submit=(key == "create")):

        left, right = st.columns(2)

        with left:
            job_title = st.text_input(
                "Назва професії",
                value=record.get("job_title", ""),
                max_chars=200
            )

            year = st.number_input(
                "Рік",
                min_value=2020,
                max_value=date.today().year,
                value=record.get("work_year", date.today().year)
            )

            experience = st.selectbox(
                "Рівень досвіду",
                list(EXPERIENCE),
                index=list(EXPERIENCE).index(
                    record.get("experience_level", "EN")
                ),
                format_func=lambda x: EXPERIENCE[x]
            )

            employment = st.selectbox(
                "Тип зайнятості",
                list(EMPLOYMENT_TYPES),
                index=list(EMPLOYMENT_TYPES).index(
                    record.get("employment_type", "FT")
                ),
                format_func=lambda x: EMPLOYMENT_TYPES[x]
            )

            salary = st.number_input(
                "Річна зарплата, USD",
                min_value=1,
                max_value=10000000,
                value=record.get("salary_in_usd"),
                step=1000
            )

        with right:
            residence = st.text_input(
                "Код країни проживання",
                value=record.get("employee_residence", "PL"),
                max_chars=2
            )

            country = st.text_input(
                "Код країни роботодавця",
                value=record.get("company_location", "PL"),
                max_chars=2
            )

            remote_ratio = st.selectbox(
                "Формат роботи",
                list(REMOTE_TYPES),
                index=list(REMOTE_TYPES).index(
                    record.get("remote_ratio", 100)
                ),
                format_func=lambda x: REMOTE_TYPES[x]
            )

            company_size = st.selectbox(
                "Розмір компанії",
                list(COMPANY_SIZES),
                index=list(COMPANY_SIZES).index(
                    record.get("company_size", "M")
                ),
                format_func=lambda x: COMPANY_SIZES[x]
            )

        submitted = st.form_submit_button("💾 Зберегти запис")

    if not submitted:
        return None

    if len(job_title.strip()) < 2:
        st.error("Введіть назву професії.")
        log.warning("Некоректна назва професії")
        return None

    if salary is None:
        st.error("Введіть річну зарплату.")
        log.warning("Не введено зарплату")
        return None

    return {
        "work_year": year,
        "experience_level": experience,
        "employment_type": employment,
        "job_title": job_title.strip(),
        "salary_in_usd": salary,
        "employee_residence": residence.upper(),
        "company_location": country.upper(),
        "remote_ratio": remote_ratio,
        "company_size": company_size
    }


def render_manage():

    st.subheader("⚙️ Керування записами")

    st.info(
        "Ви можете додавати, редагувати та видаляти "
        "власні записи. Оригінальні дані Kaggle захищено."
    )

    action = st.radio(
        "Оберіть дію",
        ["Додати", "Редагувати", "Видалити"],
        horizontal=True
    )

    if action == "Додати":

        payload = salary_form("create")

        if payload is not None:
            result = api_request(
                "/api/records",
                method="POST",
                payload=payload
            )

            if result is not None:
                st.session_state["notice"] = (
                    f'Запис ID {result["id"]} успішно додано!'
                )
                st.rerun()

        return

    result = api_request(
        "/api/records",
        params={"source": "user", "limit": 1000}
    )

    if result is None:
        return

    records = result["items"]

    if not records:
        st.info("Ви ще не додали власних записів.")
        return

    if result["total"] > len(records):
        st.caption("Показано перші 1000 власних записів.")

    selected = st.selectbox(
        "Оберіть запис",
        records,
        format_func=lambda x: (
            f'ID {x["id"]} — {x["job_title"]} — '
            f'{money(x["salary_in_usd"])}'
        )
    )

    record_id = selected["id"]

    if action == "Редагувати":

        payload = salary_form(
            f"edit_{record_id}",
            selected
        )

        if payload is not None:
            response = api_request(
                f"/api/records/{record_id}",
                method="PUT",
                payload=payload
            )

            if response is not None:
                st.session_state["notice"] = (
                    f"Запис ID {record_id} успішно оновлено!"
                )
                st.rerun()

    else:
        st.warning(
            f'Ви збираєтеся видалити запис '
            f'{selected["job_title"]}.'
        )

        confirmed = st.checkbox("Підтверджую видалення")

        if st.button("🗑️ Видалити запис", disabled=not confirmed):

            response = api_request(
                f"/api/records/{record_id}",
                method="DELETE"
            )

            if response is not None:
                st.session_state["notice"] = (
                    f"Запис ID {record_id} успішно видалено!"
                )
                st.rerun()

def render_predictor():

    st.subheader("🤖 Salary Predictor")

    st.write(
        "Оцінка річної зарплати на основі історичних даних "
        "про професії AI, ML та Data Science."
    )

    info = api_request("/api/model")

    if info is None:
        return

    metrics = info["metrics"]
    options = info["options"]

    # Показники якості моделі
    col1, col2, col3 = st.columns(3)

    col1.metric("MAE моделі", money(metrics["mae"]))
    col2.metric("MAE базової моделі", money(metrics["baseline_mae"]))
    col3.metric("R²", f'{metrics["r2"]:.4f}')

    st.caption(
        f'Модель: {metrics["model"]}. '
        f'Навчальна вибірка: {metrics["train_records"]:,}. '
        f'Тестова вибірка: {metrics["test_records"]:,}.'
    )

    st.divider()

    with st.form("prediction_form"):

        left, right = st.columns(2)

        with left:
            job_title = st.selectbox(
                "Професія",
                options["job_title"],
                index=options["job_title"].index("Data Analyst")
            )

            experience = st.selectbox(
                "Рівень досвіду",
                options["experience_level"],
                format_func=lambda x: EXPERIENCE[x]
            )

            employment = st.selectbox(
                "Тип зайнятості",
                options["employment_type"],
                format_func=lambda x: EMPLOYMENT_TYPES[x]
            )

            year = st.selectbox(
                "Рік",
                sorted(options["work_year"], reverse=True)
            )

        with right:
            residence = st.selectbox(
                "Країна проживання",
                options["employee_residence"],
                index=options["employee_residence"].index("PL")
            )

            country = st.selectbox(
                "Країна роботодавця",
                options["company_location"],
                index=options["company_location"].index("PL")
            )

            company_size = st.selectbox(
                "Розмір компанії",
                options["company_size"],
                format_func=lambda x: COMPANY_SIZES[x]
            )

            remote_ratio = st.selectbox(
                "Формат роботи",
                options["remote_ratio"],
                format_func=lambda x: REMOTE_TYPES[x]
            )

        submitted = st.form_submit_button(
            "🚀 Спрогнозувати зарплату"
        )

    if submitted:

        payload = {
            "job_title": job_title,
            "experience_level": experience,
            "employment_type": employment,
            "employee_residence": residence,
            "company_location": country,
            "company_size": company_size,
            "remote_ratio": remote_ratio,
            "work_year": year
        }

        result = api_request(
            "/api/predict",
            method="POST",
            payload=payload
        )

        if result is not None:

            with st.container(border=True):
                st.success("Прогноз успішно розраховано!")

                annual, monthly = st.columns(2)

                annual.metric(
                    "Річна зарплата, USD",
                    money(result["annual_salary_usd"])
                )

                monthly.metric(
                    "Місячна зарплата, USD",
                    money(result["monthly_salary_usd"])
                )

                st.caption(
                    f'Середня абсолютна помилка моделі: '
                    f'{money(metrics["mae"])} на рік.'
                )

    st.warning(
        "Модель є навчальною та має значну похибку. "
        "Результат не гарантує реальну зарплату. "
        "Дані охоплюють 2020–2025 роки "
        "та нерівномірно представляють різні країни."
    )

# Головна сторінка
st.title("🚀 AI Career Navigator")
st.caption("Global AI, Machine Learning & Data Science Salary Analytics")

options = api_request("/api/options")

if options is None:
    st.stop()

filters = filter_sidebar(options)

st.caption(
    "Історичні зарплатні спостереження Kaggle за 2020–2025 роки "
    "та записи користувача. Це не перелік актуальних вакансій."
)

data = api_request("/api/analytics", params=filters)

if data is None:
    st.stop()

if "notice" in st.session_state:
    st.success(st.session_state.pop("notice"))

tab_dashboard, tab_records, tab_manage, tab_predict = st.tabs([
    "📊 Аналітика",
    "📋 База даних",
    "⚙️ Керування записами",
    "🤖 Salary Predictor"
])

with tab_dashboard:
    render_dashboard(data)

with tab_records:
    render_records(
        filters,
        data["summary"]["records"]
    )

with tab_manage:
    render_manage()

with tab_predict:
    render_predictor()