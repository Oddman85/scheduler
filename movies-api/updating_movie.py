import sqlite3

conn = sqlite3.connect("movies.db")
cur = conn.cursor()

movie_id = 9
new_rating = 5.0

update_sql = "UPDATE movies SET rating = ? WHERE id = ?"
cur.execute(update_sql, (new_rating, movie_id))

conn.commit()

select_sql = "SELECT id, title, year, rating, director_id FROM movies WHERE id = ?"
rows = cur.execute(select_sql, (movie_id,)).fetchall()

print("Rows returned:", len(rows))
for row in rows:
    print(row)

conn.close()