import sqlite3

conn = sqlite3.connect("movies.db")
cur = conn.cursor()

title = input("Movie title: ")

sql = "SELECT * FROM movies WHERE title = ?"
print("Running SQL:", sql)

rows = cur.execute(sql, (title,)).fetchall()
print("Rows returned:", len(rows))
for row in rows:
    print(row)

conn.close()