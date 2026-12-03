import sqlite3

conn = sqlite3.connect("movies.db")
cur = conn.cursor()

title = "Top Gun"
year = 1986
rating = 6.9
director_id = 3

insert_sql = "INSERT INTO movies (title, year, rating, director_id) VALUES (?, ?, ?, ?)"
cur.execute(insert_sql, (title, year, rating, director_id))
conn.commit()

select_sql = "SELECT id, title, year, rating, director_id FROM movies WHERE title = ?"
rows = cur.execute(select_sql, (title,)).fetchall()

print("Rows returned:", len(rows))
for row in rows:
    print(row)

conn.close()