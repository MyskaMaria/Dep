import sqlite3
import logging
from pathlib import Path

from fastapi import Depends, FastAPI, HTTPException, Request

from datetime import date
from pydantic import BaseModel, Field

BASE_DIR = Path(__file__).resolve().parent
DB_FILE = BASE_DIR / "my_app.db"

# ---------- Логування ----------

LOG_FILE = BASE_DIR / "api.log"

log = logging.getLogger("fuel_api")
log.setLevel(logging.INFO)
log.propagate = False

if not log.handlers:
    file_handler = logging.FileHandler(
        LOG_FILE, encoding="utf-8"
    )
    file_handler.setFormatter(logging.Formatter(
        "%(asctime)s | %(levelname)s | %(message)s"
    ))
    log.addHandler(file_handler)

# ---------- Моделі Pydantic ----------

class TripIn(BaseModel):
    date: date
    route_id: int = Field(gt=0)
    fuel_liters: float = Field(gt=0, allow_inf_nan=False)
    price_per_liter: float = Field(gt=0, allow_inf_nan=False)


class Trip(TripIn):
    id: int
    route: str
    distance_km: float

class Route(BaseModel):
    id: int
    name: str
    distance_km: float


def get_db():
    """Відкриває з'єднання з базою на час запиту."""
    db = sqlite3.connect(DB_FILE, check_same_thread=False)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys = ON")

    try:
        yield db
    finally:
        db.close()


app = FastAPI(
    title="Аналіз витрат на пальне — API",
    version="1.0.0",
    description="API для обліку та аналізу автомобільних поїздок."
)

@app.middleware("http")
async def log_requests(request: Request, call_next):
    """Записує HTTP-запити та результати у журнал."""
    try:
        response = await call_next(request)
    except Exception:
        log.exception(
            "%s %s — внутрішня помилка",
            request.method,
            request.url.path
        )
        raise

    if response.status_code >= 400:
        log.warning(
            "%s %s — %s",
            request.method,
            request.url.path,
            response.status_code
        )
    else:
        log.info(
            "%s %s — %s",
            request.method,
            request.url.path,
            response.status_code
        )

    return response


@app.get("/api/trips")
def list_trips(
    db: sqlite3.Connection = Depends(get_db)
) -> list[Trip]:
    """Повертає список усіх поїздок."""
    rows = db.execute("""
        SELECT t.id, t.date, t.route_id,
               r.name AS route, r.distance_km,
               t.fuel_liters, t.price_per_liter
        FROM trips AS t
        INNER JOIN routes AS r ON t.route_id = r.id
        ORDER BY t.id
    """).fetchall()

    return [Trip(**dict(row)) for row in rows]


@app.get(
    "/api/trips/{trip_id}",
    responses={404: {"description": "Поїздку не знайдено"}}
)
def get_trip(
    trip_id: int,
    db: sqlite3.Connection = Depends(get_db)
) -> Trip:
    """Повертає одну поїздку за її ID."""
    row = db.execute("""
        SELECT t.id, t.date, t.route_id,
               r.name AS route, r.distance_km,
               t.fuel_liters, t.price_per_liter
        FROM trips AS t
        INNER JOIN routes AS r ON t.route_id = r.id
        WHERE t.id = ?
    """, (trip_id,)).fetchone()

    if row is None:
        raise HTTPException(
            status_code=404,
            detail="Поїздку не знайдено"
        )

    return Trip(**dict(row))


@app.post(
    "/api/trips",
    status_code=201,
    responses={404: {"description": "Маршрут не знайдено"}}
)
def create_trip(
    trip: TripIn,
    db: sqlite3.Connection = Depends(get_db)
) -> Trip:
    """Додає нову поїздку до бази даних."""

    route = db.execute(
        "SELECT id FROM routes WHERE id = ?",
        (trip.route_id,)
    ).fetchone()

    if route is None:
        log.warning("Маршрут %s не знайдено", trip.route_id)
        raise HTTPException(
            status_code=404,
            detail="Маршрут не знайдено"
        )

    cursor = db.execute("""
        INSERT INTO trips
            (date, route_id, fuel_liters, price_per_liter)
        VALUES (?, ?, ?, ?)
    """, (
        trip.date.isoformat(),
        trip.route_id,
        trip.fuel_liters,
        trip.price_per_liter
    ))

    db.commit()

    log.info("Створено поїздку ID=%s", cursor.lastrowid)

    return get_trip(cursor.lastrowid, db)

@app.put(
    "/api/trips/{trip_id}",
    responses={404: {"description": "Поїздку або маршрут не знайдено"}}
)
def update_trip(
    trip_id: int,
    trip: TripIn,
    db: sqlite3.Connection = Depends(get_db)
) -> Trip:
    """Повністю оновлює дані поїздки."""

    get_trip(trip_id, db)

    route = db.execute(
        "SELECT id FROM routes WHERE id = ?",
        (trip.route_id,)
    ).fetchone()

    if route is None:
        log.warning("Маршрут %s не знайдено", trip.route_id)
        raise HTTPException(
            status_code=404,
            detail="Маршрут не знайдено"
        )

    db.execute("""
        UPDATE trips
        SET date = ?, route_id = ?,
            fuel_liters = ?, price_per_liter = ?
        WHERE id = ?
    """, (
        trip.date.isoformat(),
        trip.route_id,
        trip.fuel_liters,
        trip.price_per_liter,
        trip_id
    ))

    db.commit()

    log.info("Оновлено поїздку ID=%s", trip_id)

    return get_trip(trip_id, db)

@app.delete(
    "/api/trips/{trip_id}",
    status_code=204,
    responses={404: {"description": "Поїздку не знайдено"}}
)
def delete_trip(
    trip_id: int,
    db: sqlite3.Connection = Depends(get_db)
) -> None:
    """Видаляє поїздку за її ID."""

    get_trip(trip_id, db)

    db.execute(
        "DELETE FROM trips WHERE id = ?",
        (trip_id,)
    )

    db.commit()

    log.info("Видалено поїздку ID=%s", trip_id)

@app.get("/api/routes")
def list_routes(
    db: sqlite3.Connection = Depends(get_db)
) -> list[Route]:
    """Повертає список доступних маршрутів."""

    rows = db.execute("""
        SELECT id, name, distance_km
        FROM routes
        ORDER BY name
    """).fetchall()

    return [Route(**dict(row)) for row in rows]