from turtle import title

from flask import Flask, request, send_file, jsonify

app = Flask(__name__)

@app.route("/")
def home():
    return send_file("index.html")

@app.route("/movies", methods=["GET", "POST"])
def movies_collection():
    if request.method == "GET":
        director = request.args.get("director")
        if director:
            matching = [m for m in movies if m["director"] == director]
            return jsonify(matching)
        else:
            return jsonify(movies)
    if request.method == "POST":
        data = request.get_json()
        new_movie = {
            "id": len(movies) + 1,
            "title": data["title"],
            "director": data["director"],
            "year": data["year"],
            "watched": data.get("watched", False),
        }

        movies.append(new_movie)

        return jsonify(new_movie), 201
    

movies = [
        {
            "title": "The Matrix",
            "director": "The Wachowskis",
            "year": 1999,
        },
        {
            "title": "The Matrix Reloaded",
            "director": "The Wachowskis",
            "year": 2003,
        },
        {
            "title": "Samurai",
            "director": "Yoshihiro Nishimura",
            "year": 2003,
        }
    ]

@app.route("/dynamic-movie")
def dynamic_movie():
    base_title = "The Matrix"
    version = 2
    movie = {
        "title": f"{base_title} v{version}",
        "year": 1999 + version,
        "genre": "Sci-Fi",
    }
    return jsonify(movie)

@app.route("/about")
def about():
    print("About route was called")
    return "<h1>About the Movies API</h1>"

@app.route("/movies/<int:id>")
def get_movie(id):
    movie = next((m for m in movies if m["id"] == id), None)
    if movie:
        return jsonify(movie)
    else:
        return jsonify({"message": "Movie not found"}), 404

if __name__ == "__main__":
    app.run(port=5001, debug=True)