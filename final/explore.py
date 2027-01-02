# %%
from pathlib import Path
import pandas as pd

CSV_PATH = Path(__file__).resolve().parent / "salaries.csv"

df = pd.read_csv(CSV_PATH)

# %%
print("Розмір датасету:", df.shape)
print(df.head())

# %%
print("\nІнформація про колонки:")
df.info()

# %%
print("\nПропущені значення:")
print(df.isna().sum())

# %%
print("\nКількість однакових рядків:")
print(df.duplicated().sum())

# %%
print("\nОписова статистика:")
print(df.describe())

# %%
print("\nКількість унікальних значень:")
print(df.nunique())

# %%
print("\nКількість записів за роками:")
print(df["work_year"].value_counts().sort_index())

# %%
print("\nФормати роботи:")
print(df["remote_ratio"].value_counts())
# %%


# %%
df_unique = df.drop_duplicates()

comparison = pd.DataFrame({
    "Початкові дані": [
        len(df),
        df["salary_in_usd"].mean(),
        df["salary_in_usd"].median()
    ],
    "Без однакових рядків": [
        len(df_unique),
        df_unique["salary_in_usd"].mean(),
        df_unique["salary_in_usd"].median()
    ]
}, index=[
    "Кількість записів",
    "Середня зарплата, USD",
    "Медіанна зарплата, USD"
])

print(comparison.round(2))

# %%
print("\nОднакові рядки за роками:")
print(df[df.duplicated()].groupby("work_year").size())

# %%
print("\nТоп-10 країн роботодавців:")
print(df["company_location"].value_counts().head(10))

# %%
print("\nРівні досвіду:")
print(df["experience_level"].value_counts())

# %%
print("\nТипи працевлаштування:")
print(df["employment_type"].value_counts())