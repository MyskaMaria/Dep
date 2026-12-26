from math import ceil

import pandas as pd
import requests
import streamlit as st

from datetime import date

from app.services import calculate_statistics, calculate_trip_cost


API_URL = "http://127.0.0.1:8000"


st.set_page_config(
    page_title="Аналіз витрат на пальне",
    page_icon="🚗",
    layout="wide"
)

st.title("🚗 Аналіз витрат на пальне")

st.caption(
    "Облік автомобільних поїздок та аналіз витрат "
    "на пальне за допомогою FastAPI і SQLite."
)


def api_request(method, path, **kwargs):
    """Надсилає HTTP-запит до FastAPI."""
    response = requests.request(
        method,
        API_URL + path,
        timeout=10,
        **kwargs
    )
    response.raise_for_status()

    if response.status_code == 204:
        return None

    return response.json()


# ---------- Отримання даних з API ----------

try:
    trips = api_request("GET", "/api/trips")
    available_routes = api_request("GET", "/api/routes")

except requests.RequestException as error:
    st.error(f"Не вдалося отримати дані з API: {error}")
    st.info("Перевірте, чи запущено сервер FastAPI.")
    st.stop()

# ---------- Створення поїздки ----------

st.subheader("🚘 Керування поїздками")

if "success_message" in st.session_state:
    st.success(st.session_state.pop("success_message"))

route_options = {
    route["id"]: route["name"]
    for route in available_routes
}

if route_options:
    with st.expander("➕ Додати нову поїздку"):

        with st.form("create_trip_form"):
            trip_date = st.date_input(
                "Дата поїздки", value=date.today()
            )

            route_id = st.selectbox(
                "Маршрут",
                options=list(route_options),
                format_func=lambda value: route_options[value]
            )

            fuel = st.number_input(
                "Кількість пального (л)",
                min_value=0.01,
                value=10.0,
                step=0.1
            )

            price = st.number_input(
                "Ціна за літр (zł)",
                min_value=0.01,
                value=6.50,
                step=0.01
            )

            submitted = st.form_submit_button(
                "Додати поїздку",
                type="primary"
            )

            if submitted:
                try:
                    api_request("POST", "/api/trips", json={
                        "date": trip_date.isoformat(),
                        "route_id": route_id,
                        "fuel_liters": fuel,
                        "price_per_liter": price
                    })

                    st.session_state["success_message"] = (
                        "Поїздку успішно додано!"
                    )
                    st.rerun()

                except requests.RequestException as error:
                    st.error(f"Помилка створення: {error}")

if not trips:
    st.warning("У базі поки що немає поїздок.")
    st.stop()

# ---------- Редагування поїздки ----------

trip_options = {
    trip["id"]: f'{trip["id"]} — {trip["date"]} — {trip["route"]}'
    for trip in trips
}

with st.expander("✏️ Редагувати поїздку"):

    selected_id = st.selectbox(
        "Оберіть поїздку",
        options=list(trip_options),
        format_func=lambda value: trip_options[value],
        key="edit_trip"
    )

    selected_trip = next(
        trip for trip in trips
        if trip["id"] == selected_id
    )

    with st.form(f"edit_form_{selected_id}"):

        edit_date = st.date_input(
            "Дата поїздки",
            value=date.fromisoformat(selected_trip["date"]),
            key=f"edit_date_{selected_id}"
        )

        edit_route = st.selectbox(
            "Маршрут",
            options=list(route_options),
            index=list(route_options).index(
                selected_trip["route_id"]
            ),
            format_func=lambda value: route_options[value],
            key=f"edit_route_{selected_id}"
        )

        edit_fuel = st.number_input(
            "Кількість пального (л)",
            min_value=0.01,
            value=float(selected_trip["fuel_liters"]),
            step=0.1,
            key=f"edit_fuel_{selected_id}"
        )

        edit_price = st.number_input(
            "Ціна за літр (zł)",
            min_value=0.01,
            value=float(selected_trip["price_per_liter"]),
            step=0.01,
            key=f"edit_price_{selected_id}"
        )

        if st.form_submit_button("Зберегти зміни"):

            try:
                api_request(
                    "PUT",
                    f"/api/trips/{selected_id}",
                    json={
                        "date": edit_date.isoformat(),
                        "route_id": edit_route,
                        "fuel_liters": edit_fuel,
                        "price_per_liter": edit_price
                    }
                )

                st.session_state["success_message"] = (
                    "Поїздку успішно оновлено!"
                )
                st.rerun()

            except requests.RequestException as error:
                st.error(f"Помилка оновлення: {error}")

# ---------- Видалення поїздки ----------

with st.expander("🗑️ Видалити поїздку"):

    delete_id = st.selectbox(
        "Оберіть поїздку для видалення",
        options=list(trip_options),
        format_func=lambda value: trip_options[value],
        key="delete_trip"
    )

    st.warning("Видалення поїздки неможливо скасувати.")

    with st.form(f"delete_form_{delete_id}"):

        confirm_delete = st.checkbox(
            "Підтверджую видалення поїздки"
        )

        delete_submitted = st.form_submit_button(
            "Видалити поїздку"
        )

        if delete_submitted:
            if not confirm_delete:
                st.warning("Спочатку підтвердьте видалення.")

            else:
                try:
                    api_request(
                        "DELETE",
                        f"/api/trips/{delete_id}"
                    )

                    st.session_state["success_message"] = (
                        "Поїздку успішно видалено!"
                    )
                    st.rerun()

                except requests.RequestException as error:
                    st.error(f"Помилка видалення: {error}")

# Перетворення даних у таблицю
df = pd.DataFrame(trips)

st.success(f"Успішно завантажено поїздок: {len(df)}")

# Бічна панель із фільтрами
st.sidebar.header("🔍 Фільтри")

# Фільтр за маршрутом
routes = sorted(df["route"].unique())

selected_routes = st.sidebar.multiselect(
    "Оберіть маршрути",
    options=routes,
    default=routes
)

# Фільтр за відстанню
max_distance = ceil(df["distance_km"].max())

distance_range = st.sidebar.slider(
    "Відстань поїздки (км)",
    min_value=0,
    max_value=max_distance,
    value=(0, max_distance)
)

# Застосування фільтрів
filtered_df = df[
    (df["route"].isin(selected_routes)) &
    (df["distance_km"].between(
        distance_range[0], distance_range[1]
    ))
]

# Перевірка порожнього результату
if filtered_df.empty:
    st.warning(
        "За вибраними фільтрами поїздок не знайдено. "
        "Спробуйте змінити параметри."
    )
    st.stop()

# Розрахунок статистики
try:
    filtered_trips = filtered_df.to_dict("records")
    statistics = calculate_statistics(filtered_trips)

except (ValueError, ZeroDivisionError) as error:
    st.error(f"Помилка розрахунків: {error}")
    st.stop()

# Основні показники
st.subheader("📊 Основні показники")

col1, col2, col3 = st.columns(3)

col1.metric(
    "🚗 Кількість поїздок",
    statistics["trip_count"],
    border=True
)

col2.metric(
    "🛣️ Загальна відстань",
    f'{statistics["total_distance"]:.2f} км',
    border=True
)

col3.metric(
    "⛽ Витрачено пального",
    f'{statistics["total_fuel"]:.2f} л',
    border=True
)

col4, col5, col6 = st.columns(3)

col4.metric(
    "💰 Загальні витрати",
    f'{statistics["total_cost"]:.2f} zł',
    border=True
)

col5.metric(
    "📉 Середня витрата",
    f'{statistics["average_consumption"]:.2f} л/100 км',
    border=True
)

col6.metric(
    "🪙 Вартість 1 км",
    f'{statistics["cost_per_km"]:.2f} zł',
    border=True
)

# Підготовка даних для відображення
result_df = filtered_df[[
    "id",
    "date",
    "route",
    "distance_km",
    "fuel_liters",
    "price_per_liter"
]].copy()

result_df["trip_cost"] = [
    calculate_trip_cost(trip)
    for trip in filtered_trips
]

# Перейменування стовпців
result_df = result_df.rename(columns={
    "id": "ID поїздки",
    "date": "Дата",
    "route": "Маршрут",
    "distance_km": "Відстань (км)",
    "fuel_liters": "Пальне (л)",
    "price_per_liter": "Ціна за літр (zł)",
    "trip_cost": "Вартість (zł)"
})

# Створення вкладок
st.subheader("📈 Детальний аналіз поїздок")

tab1, tab2 = st.tabs([
    "📋 Таблиця поїздок",
    "📊 Графік витрат"
])

# Таблиця
with tab1:
    st.dataframe(
        result_df.round(2),
        width="stretch",
        hide_index=True
    )

# Графік
with tab2:
    st.write("Загальні витрати на пальне за маршрутами")

    chart_data = result_df.groupby(
        "Маршрут"
    )["Вартість (zł)"].sum()

    st.bar_chart(
        chart_data,
        x_label="Маршрут",
        y_label="Вартість (zł)",
        color="#16A085"
    )

# Завантаження результатів у CSV
csv_data = result_df.round(2).to_csv(
    index=False
).encode("utf-8-sig")

st.download_button(
    label="📥 Завантажити результати у CSV",
    data=csv_data,
    file_name="fuel_analysis.csv",
    mime="text/csv",
    type="primary"
)