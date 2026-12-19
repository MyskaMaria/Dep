from pathlib import Path

# Коренева папка проєкту
BASE_DIR = Path(__file__).resolve().parent.parent

# Папка з даними
DATA_DIR = BASE_DIR / "data"

# Файл із даними про поїздки
DATA_FILE = DATA_DIR / "trips.csv"