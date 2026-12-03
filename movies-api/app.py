import sqlite3

from flask import Flask, jsonify, g, request

DATABASE = "movies.db"

app = Flask(__name__)

@app.get("/")
def hello():
    return jsonify({"message": "Movies API"})

@app.get("/movies")
def get_movies():
    db = get_db()
    rows = db.execute("SELECT * FROM movies;").fetchall()
    movies = [dict(row) for row in rows]
    return jsonify(movies)

@app.route("/movies", methods=["POST"])
def create_movie():
    db = get_db()
    data = request.get_json()
    if not data or "title" not in data or "director_id" not in data:
        return jsonify({"error": "Missing required fields"}), 400

    try:
        cursor = db.execute(
            """INSERT INTO movies (title, year, rating, director_id)
               VALUES (?, ?, ?, ?)""",
            (data["title"], data.get("year"), data.get("rating"), data["director_id"])
        )
        db.commit()
    except sqlite3.IntegrityError:
        return (
            jsonify({"error": "Movie violates a database constraint"}),
            409,
        )

    new_id = cursor.lastrowid
    created = {
        "id": new_id,
        "title": data["title"],
        "year": data.get("year"),
        "rating": data.get("rating"),
        "director_id": data["director_id"],
    }
    return jsonify(created), 201

@app.get("/movies/<int:id>")
def get_movie(id):
    db = get_db()
    row = db.execute("SELECT * FROM movies WHERE id = ?;", (id,)).fetchone()
    if row is None:
        return jsonify({"error": "Movie not found"}), 404
    return jsonify(dict(row))

@app.route("/movies/<int:id>", methods=["DELETE"])
def delete_movie(id):
    db = get_db()
    cursor = db.execute(
        "DELETE FROM movies WHERE id = ?;",
        (id,)
    )

    if cursor.rowcount == 0:
        return jsonify({"error": "Movie not found"}), 404

    db.commit()
    return "", 204

@app.route("/movies/<int:id>", methods=["PATCH"])
def update_movie(id):
    db = get_db()
    data = request.get_json() or {}

    allowed_fields = ["title", "year", "rating", "director_id"]
    set_clauses = []
    values = []

    for field in allowed_fields:
        if field in data:
            set_clauses.append(f"{field} = ?")
            values.append(data[field])

    if not set_clauses:
        return jsonify({"error": "No valid fields to update"}), 400

    values.append(id)
    sql = f"UPDATE movies SET {', '.join(set_clauses)} WHERE id = ?;"

    try:
        cursor = db.execute(sql, values)
    except sqlite3.IntegrityError:
        return jsonify({"error": "Movie violates a database constraint"}), 409

    if cursor.rowcount == 0:
        return jsonify({"error": "Movie not found"}), 404

    db.commit()

    row = db.execute(
        "SELECT * FROM movies WHERE id = ?;",
        (id,)
    ).fetchone()

    return jsonify(dict(row)), 200

@app.get("/movies_full/<int:id>")
def get_movie_full(id):
    db = get_db()
    row = db.execute("SELECT m.id, m.title, m.year, m.director_id, d.name AS director_name, d.country AS director_country FROM movies AS m INNER JOIN directors AS d ON m.director_id = d.id WHERE m.id = ?;", (id,)).fetchone()
    if row is None:
        return jsonify({"error": "Movie not found"}), 404
    return jsonify(dict(row))

@app.get("/directors/<int:id>/movies")
def get_director_movies(id):
    db = get_db()

    directors_row = db.execute(
        "SELECT * FROM directors WHERE id = ?;",
        (id,)
    ).fetchone()

    if directors_row is None:
        return jsonify({"error": "Director not found"}), 404

    movies_rows = db.execute(
        "SELECT id, title, year, rating FROM movies WHERE director_id = ?;",
        (id,)
    ).fetchall()

    movies = [dict(row) for row in movies_rows]

    response_body = {
        "id": directors_row["id"],
        "name": directors_row["name"],
        "country": directors_row["country"],
        "movies": [
            {
                "id": movie["id"],
                "title": movie["title"],
                "year": movie["year"],
                "rating": movie["rating"]
            }
            for movie in movies
        ]
    }

    return jsonify(response_body), 200
def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(DATABASE)
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON;")
    return g.db

@app.teardown_appcontext
def close_db(exception):
    db = g.pop("db", None)
    if db is not None:
        db.close()

if __name__ == "__main__":
    app.run(port=5500, debug=True)