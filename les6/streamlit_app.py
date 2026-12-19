from math import ceil

import streamlit as st

import csv
from io import StringIO

import pandas as pd

from app.config import DATA_FILE
from app.data_loader import load_trips, parse_row
from app.services import calculate_statistics, calculate_trip_cost
from app.exceptions import InvalidTripError

st.set_page_config(
    page_title="Аналіз витрат на пальне",
    page_icon="🚗",
    layout="wide"
)

st.title("🚗 Аналіз витрат на пальне")

st.caption(
    "Оберіть маршрут і діапазон відстані в бічній панелі, "
    "щоб дізнатися вартість поїздок, середню витрату "
    "пального та вартість одного кілометра."
)

# Завантаження власного CSV-файлу
st.sidebar.header("📂 Джерело даних")

uploaded_file = st.sidebar.file_uploader(
    "Завантажте власний CSV-файл",
    type="csv"
)

st.sidebar.caption(
    "Якщо файл не вибрано, використовуються навчальні дані."
)

# Завантаження та перевірка даних
try:
    if uploaded_file is None:
        trips, warnings = load_trips(DATA_FILE)

    else:
        content = uploaded_file.getvalue().decode("utf-8-sig")
        reader = csv.DictReader(StringIO(content))

        required_columns = [
            "date",
            "route",
            "distance_km",
            "fuel_liters",
            "price_per_liter"
        ]

        missing_columns = [
            column for column in required_columns
            if column not in (reader.fieldnames or [])
        ]

        if missing_columns:
            raise InvalidTripError(
                "У CSV-файлі відсутні обов'язкові стовпці: "
                + ", ".join(missing_columns)
            )

        trips = []
        warnings = []

        for line_number, row in enumerate(reader, start=2):
            try:
                trips.append(parse_row(row))

            except InvalidTripError as error:
                warnings.append(
                    f"Рядок {line_number}: {error}. Пропущено."
                )

except UnicodeDecodeError:
    st.error("Файл повинен мати кодування UTF-8.")
    st.stop()

except (OSError, InvalidTripError, ValueError, csv.Error) as error:
    st.error(f"Помилка завантаження даних: {error}")
    st.stop()

# Перевірка наявності коректних записів
if not trips:
    st.error("Немає коректних даних для аналізу.")
    st.stop()

# Відображення попереджень
if warnings:
    with st.expander(f"⚠️ Пропущено записів: {len(warnings)}"):
        for warning in warnings:
            st.warning(warning)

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
result_df = filtered_df.copy()

result_df["trip_cost"] = [
    calculate_trip_cost(trip)
    for trip in filtered_trips
]

# Перейменування стовпців
result_df = result_df.rename(columns={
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