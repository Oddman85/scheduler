import sqlite3

db_path = "movies.db"

with sqlite3.connect(db_path) as conn:
    conn.row_factory = sqlite3.Row

    cursor = conn.cursor()

    cursor.execute("""
        SELECT
          movies.id,
          movies.title,
          movies.year,
          directors.name AS director_name
        FROM movies
        JOIN directors
          ON movies.director_id = directors.id;
    """)

    movies = []

    for row in cursor:
        movie_dict = dict(row)

        movies.append(movie_dict)

    print(movies)