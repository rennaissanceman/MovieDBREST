import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Iterable

# używane tylko w geocode – obecnie wyłączone
# import requests
from fastapi import FastAPI, HTTPException, status

app = FastAPI()

# Ścieżka do aktualnej bazy danych (rozszerzony model)
DB_PATH = Path(__file__).with_name("movies-extended.db")


# =====================================================
# Pomocnicze funkcje dostępu do bazy danych (refaktoryzacja)
# =====================================================
@contextmanager
def db_conn() -> Iterable[sqlite3.Connection]:
    if not DB_PATH.exists():
        raise HTTPException(
            status_code=500,
            detail=f"Database file not found at {DB_PATH}",
        )
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
    finally:
        conn.close()


def db_query_all(sql: str, params: tuple = ()) -> list[dict[str, Any]]:
    with db_conn() as conn:
        cur = conn.cursor()
        cur.execute(sql, params)
        return [dict(row) for row in cur.fetchall()]


def db_query_one(sql: str, params: tuple = ()) -> dict[str, Any] | None:
    with db_conn() as conn:
        cur = conn.cursor()
        cur.execute(sql, params)
        row = cur.fetchone()
        return dict(row) if row else None


def db_execute(sql: str, params: tuple = ()) -> tuple[int, int | None]:
    with db_conn() as conn:
        cur = conn.cursor()
        cur.execute(sql, params)
        conn.commit()
        return cur.rowcount, cur.lastrowid


# =====================================================
# Endpoint główny
# =====================================================
@app.get("/")
def read_root():
    return {"message": "MovieDB REST API"}


# =====================================================
# KALKULATOR – WYŁĄCZONY (nie jest używany w aktualnym etapie)
# =====================================================

# @app.get("/sum")
# def sum_xy(x: int = 0, y: int = 10):
#     return x + y
#
#
# @app.get("/subtract")
# def subtract_xy(x: int = 0, y: int = 10):
#     return x - y
#
#
# @app.get("/multiply")
# def multiply_xy(x: int = 0, y: int = 10):
#     return x * y


# =====================================================
# GEOCODE (Nominatim) – WYŁĄCZONY
# =====================================================

# @app.get("/geocode")
# def reverse_geocode(lat: float, lon: float):
#     url = "https://nominatim.openstreetmap.org/reverse"
#     params = {
#         "format": "json",
#         "lat": lat,
#         "lon": lon,
#         "zoom": 18,
#         "addressdetails": 1,
#     }
#
#     headers = {"User-Agent": "Mozilla/5.0"}
#
#     response = requests.get(url, params=params, headers=headers)
#     return response.json()


# =====================================================
# GET (pobieranie danych)
# =====================================================

# --- Movies (GET) ---
@app.get("/movies")
def get_movies():
    return db_query_all(
        "SELECT id, title, director, year, description FROM movie ORDER BY id"
    )


@app.get("/movies/{movie_id}")
def get_movie(movie_id: int):
    movie = db_query_one(
        "SELECT id, title, director, year, description FROM movie WHERE id = ?",
        (movie_id,),
    )
    if movie is None:
        raise HTTPException(status_code=404, detail="Movie not found")
    return movie


# --- Actors (GET) ---
@app.get("/actors")
def get_actors():
    return db_query_all("SELECT id, name, surname FROM actor ORDER BY surname")


@app.get("/actors/{actor_id}")
def get_actor(actor_id: int):
    actor = db_query_one(
        "SELECT id, name, surname FROM actor WHERE id = ?",
        (actor_id,),
    )
    if actor is None:
        raise HTTPException(status_code=404, detail="Actor not found")
    return actor


# --- Relations (GET) ---
@app.get("/movies/{movie_id}/actors")
def get_actors_for_movie(movie_id: int):
    movie = db_query_one("SELECT id FROM movie WHERE id = ?", (movie_id,))
    if movie is None:
        raise HTTPException(status_code=404, detail="Movie not found")

    return db_query_all(
        """
        SELECT a.id, a.name, a.surname
        FROM actor a
        JOIN movie_actor_through m ON m.actor_id = a.id
        WHERE m.movie_id = ?
        """,
        (movie_id,),
    )


# =====================================================
# POST (dodawanie danych)
# =====================================================

# --- Movies (POST) ---
@app.post("/movies", status_code=status.HTTP_201_CREATED)
def add_movie(params: dict[str, Any]):
    required = ("title", "director", "year", "description")
    missing = [k for k in required if not params.get(k)]
    if missing:
        raise HTTPException(
            status_code=422, detail=f"Missing fields: {', '.join(missing)}"
        )

    _, new_id = db_execute(
        "INSERT INTO movie(title, director, year, description) VALUES (?, ?, ?, ?)",
        (params["title"], params["director"], params["year"], params["description"]),
    )
    return {"message": "Movie added", "id": new_id}


# --- Actors (POST) ---
@app.post("/actors", status_code=status.HTTP_201_CREATED)
def add_actor(params: dict[str, Any]):
    required = ("name", "surname")
    missing = [k for k in required if not params.get(k)]
    if missing:
        raise HTTPException(
            status_code=422, detail=f"Missing fields: {', '.join(missing)}"
        )

    _, new_id = db_execute(
        "INSERT INTO actor(name, surname) VALUES (?, ?)",
        (params["name"], params["surname"]),
    )
    return {"message": "Actor added", "id": new_id}


# --- SEED (POST) ---
@app.post("/seed")
def seed_test_data():
    """
    Ładuje powtarzalne dane testowe (deterministycznie), aby można było używać
    stałych ID w requests.http (np. movie_id=1..3, actor_id=1..3).
    """
    # 1) Czyszczenie danych (najpierw relacje)
    db_execute("DELETE FROM movie_actor_through")
    db_execute("DELETE FROM actor")
    db_execute("DELETE FROM movie")

    # 2) Reset sekwencji ID (jeśli tabele używają AUTOINCREMENT)
    # Jeśli w bazie sqlite_sequence nie istnieje lub nie jest używana,
    # to ten blok zostanie pominięty i nadal wszystko zadziała, tylko ID mogą nie startować od 1.
    try:
        db_execute(
            "DELETE FROM sqlite_sequence WHERE name IN ('movie', 'actor', 'movie_actor_through')"
        )
    except sqlite3.OperationalError:
        pass

    # 3) Wstawianie filmów (założenie ID: 1..3)
    movies = [
        ("Incepcja", "Christopher Nolan", 2010, "Thriller science-fiction"),
        ("Matrix", "Wachowski", 1999, "Cyberpunk sci-fi"),
        ("Interstellar", "Christopher Nolan", 2014, "Kosmiczna podróż"),
    ]
    for m in movies:
        db_execute(
            "INSERT INTO movie(title, director, year, description) VALUES (?, ?, ?, ?)",
            m,
        )

    # 4) Wstawianie aktorów (założenie ID: 1..3)
    actors = [
        ("Leonardo", "DiCaprio"),
        ("Keanu", "Reeves"),
        ("Matthew", "McConaughey"),
    ]
    for a in actors:
        db_execute(
            "INSERT INTO actor(name, surname) VALUES (?, ?)",
            a,
        )

    # 5) Relacje (many-to-many) na stałych ID
    relations = [
        (1, 1),  # Incepcja - DiCaprio
        (2, 2),  # Matrix - Reeves
        (3, 3),  # Interstellar - McConaughey
    ]
    for r in relations:
        db_execute(
            "INSERT INTO movie_actor_through(movie_id, actor_id) VALUES (?, ?)",
            r,
        )

    return {
        "message": "Seed done",
        "movies_seeded": 3,
        "actors_seeded": 3,
        "relations_seeded": 3,
        "expected_ids": {
            "movies": [1, 2, 3],
            "actors": [1, 2, 3],
        },
    }


# --- Relations (POST) ---
@app.post("/movies/{movie_id}/actors/{actor_id}", status_code=status.HTTP_201_CREATED)
def add_actor_to_movie(movie_id: int, actor_id: int):
    # 1) Czy film istnieje?
    movie = db_query_one("SELECT id FROM movie WHERE id = ?", (movie_id,))
    if movie is None:
        raise HTTPException(status_code=404, detail="Movie not found")

    # 2) Czy aktor istnieje?
    actor = db_query_one("SELECT id FROM actor WHERE id = ?", (actor_id,))
    if actor is None:
        raise HTTPException(status_code=404, detail="Actor not found")

    # 3) Czy relacja już istnieje? (ochrona przed duplikatami)
    existing = db_query_one(
        "SELECT id FROM movie_actor_through WHERE movie_id = ? AND actor_id = ?",
        (movie_id, actor_id),
    )
    if existing is not None:
        raise HTTPException(status_code=409, detail="Actor already assigned to this movie")

    # 4) Dodać relację
    _, new_id = db_execute(
        "INSERT INTO movie_actor_through(movie_id, actor_id) VALUES (?, ?)",
        (movie_id, actor_id),
    )

    return {
        "message": "Actor assigned to movie",
        "relation_id": new_id,
        "movie_id": movie_id,
        "actor_id": actor_id,
    }


# =====================================================
# PUT (aktualizacja danych)
# =====================================================

# --- Movies (PUT) ---
@app.put("/movies/{movie_id}")
def update_movie(movie_id: int, params: dict[str, Any]):
    required = ("title", "director", "year", "description")
    missing = [k for k in required if not params.get(k)]
    if missing:
        raise HTTPException(
            status_code=422, detail=f"Missing fields: {', '.join(missing)}"
        )

    rowcount, _ = db_execute(
        "UPDATE movie SET title = ?, director = ?, year = ?, description = ? WHERE id = ?",
        (params["title"], params["director"], params["year"], params["description"], movie_id),
    )
    if rowcount == 0:
        raise HTTPException(status_code=404, detail="Movie not found")

    return {"message": "Movie updated", "id": movie_id}


# --- Actors (PUT) ---
@app.put("/actors/{actor_id}")
def update_actor(actor_id: int, params: dict[str, Any]):
    required = ("name", "surname")
    missing = [k for k in required if not params.get(k)]
    if missing:
        raise HTTPException(
            status_code=422, detail=f"Missing fields: {', '.join(missing)}"
        )

    rowcount, _ = db_execute(
        "UPDATE actor SET name = ?, surname = ? WHERE id = ?",
        (params["name"], params["surname"], actor_id),
    )
    if rowcount == 0:
        raise HTTPException(status_code=404, detail="Actor not found")

    return {"message": "Actor updated", "id": actor_id}


# =====================================================
# DELETE (usuwanie danych)
# =====================================================

# --- Movies (DELETE one) ---
@app.delete("/movies/{movie_id}")
def delete_movie(movie_id: int):
    rowcount, _ = db_execute("DELETE FROM movie WHERE id = ?", (movie_id,))
    if rowcount == 0:
        raise HTTPException(status_code=404, detail="Movie not found")
    return {"message": "Movie deleted", "id": movie_id}


# --- Movies (DELETE all) ---
@app.delete("/movies")
def delete_all_movies():
    # Czyszczenie relacji, żeby nie zostawiać osieroconych rekordów w tabeli pośredniej
    db_execute("DELETE FROM movie_actor_through")
    rowcount, _ = db_execute("DELETE FROM movie")
    return {"message": "All movies deleted", "deleted_count": rowcount}


# --- Actors (DELETE one) ---
@app.delete("/actors/{actor_id}")
def delete_actor(actor_id: int):
    rowcount, _ = db_execute("DELETE FROM actor WHERE id = ?", (actor_id,))
    if rowcount == 0:
        raise HTTPException(status_code=404, detail="Actor not found")
    return {"message": "Actor deleted", "id": actor_id}


# --- Actors (DELETE all) ---
@app.delete("/actors")
def delete_all_actors():
    # Czyszczenie relacji, żeby nie zostawiać osieroconych rekordów w tabeli pośredniej
    db_execute("DELETE FROM movie_actor_through")
    rowcount, _ = db_execute("DELETE FROM actor")
    return {"message": "All actors deleted", "deleted_count": rowcount}
