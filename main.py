import sqlite3
from pathlib import Path
from typing import Any

import requests
from fastapi import FastAPI, HTTPException, status

app = FastAPI()

DB_PATH = Path(__file__).with_name("movies.db")


def get_db_connection() -> sqlite3.Connection:
    if not DB_PATH.exists():
        raise HTTPException(
            status_code=500,
            detail=f"Database file not found at {DB_PATH}. Put movies.db next to main.py",
        )
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


@app.get("/")
def read_root():
    return {"message": "Hello World"}


# --- calculator ---
@app.get("/sum")
def sum_xy(x: int = 0, y: int = 10):
    return x + y


@app.get("/subtract")
def subtract_xy(x: int = 0, y: int = 10):
    return x - y


@app.get("/multiply")
def multiply_xy(x: int = 0, y: int = 10):
    return x * y


# --- reverse geocode ---
@app.get("/geocode")
def reverse_geocode(lat: float, lon: float):
    url = "https://nominatim.openstreetmap.org/reverse"
    params = {"format": "json", "lat": lat, "lon": lon, "zoom": 18, "addressdetails": 1}
    headers = {"User-Agent": "MovieDBREST/1.0 (local-dev)"}

    try:
        r = requests.get(url, params=params, headers=headers, timeout=10)
        r.raise_for_status()
    except requests.RequestException as e:
        raise HTTPException(status_code=502, detail=f"Nominatim request failed: {e}")

    return r.json()


# --- movies ---
@app.get("/movies")
def get_movies():
    conn = get_db_connection()
    cur = conn.cursor()
    try:
        cur.execute("SELECT id, title, year, actors FROM movies")
        rows = cur.fetchall()
    finally:
        conn.close()

    return [dict(row) for row in rows]


@app.get("/movies/{movie_id}")
def get_single_movie(movie_id: int):
    conn = get_db_connection()
    cur = conn.cursor()
    try:
        cur.execute("SELECT id, title, year, actors FROM movies WHERE id = ?", (movie_id,))
        row = cur.fetchone()
    finally:
        conn.close()

    if row is None:
        raise HTTPException(status_code=404, detail=f"Movie id={movie_id} not found")

    return dict(row)


@app.post("/movies", status_code=status.HTTP_201_CREATED)
def add_movie(params: dict[str, Any]):
    missing = [k for k in ("title", "year", "actors") if not params.get(k)]
    if missing:
        raise HTTPException(status_code=422, detail=f"Missing fields: {', '.join(missing)}")

    conn = get_db_connection()
    cur = conn.cursor()
    try:
        cur.execute(
            "INSERT INTO movies(title, year, actors) VALUES (?, ?, ?)",
            (str(params["title"]), str(params["year"]), str(params["actors"])),
        )
        conn.commit()
        new_id = cur.lastrowid
    finally:
        conn.close()

    return {"message": "Movie added successfully", "id": new_id}


# --- point 7: other endpoints ---
@app.delete("/movies/{movie_id}")
def delete_movie(movie_id: int):
    conn = get_db_connection()
    cur = conn.cursor()
    try:
        cur.execute("DELETE FROM movies WHERE id = ?", (movie_id,))
        conn.commit()
        affected = cur.rowcount
    finally:
        conn.close()

    if affected == 0:
        raise HTTPException(status_code=404, detail=f"Movie id={movie_id} not found")

    return {"message": "Movie deleted successfully", "id": movie_id}


@app.put("/movies/{movie_id}")
def update_movie(movie_id: int, params: dict[str, Any]):
    missing = [k for k in ("title", "year", "actors") if not params.get(k)]
    if missing:
        raise HTTPException(status_code=422, detail=f"Missing fields: {', '.join(missing)}")

    conn = get_db_connection()
    cur = conn.cursor()
    try:
        cur.execute(
            "UPDATE movies SET title = ?, year = ?, actors = ? WHERE id = ?",
            (str(params["title"]), str(params["year"]), str(params["actors"]), movie_id),
        )
        conn.commit()
        affected = cur.rowcount
    finally:
        conn.close()

    if affected == 0:
        raise HTTPException(status_code=404, detail=f"Movie id={movie_id} not found")

    return {"message": "Movie updated successfully", "id": movie_id}


@app.delete("/movies")
def delete_all_movies():
    conn = get_db_connection()
    cur = conn.cursor()
    try:
        cur.execute("DELETE FROM movies")
        conn.commit()
        affected = cur.rowcount
    finally:
        conn.close()

    return {"message": "All movies deleted successfully", "deleted": affected}
