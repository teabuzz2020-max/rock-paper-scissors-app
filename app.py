from flask import Flask, jsonify, request, send_from_directory, Response
import base64
import os
import random
import sqlite3
from datetime import date

app = Flask(__name__, static_folder="static", static_url_path="")
DB_PATH = os.path.join(os.path.dirname(__file__), "player_stats.db")

CHOICES = ["rock", "paper", "scissors"]
WINNING_PAIRS = {
    ("rock", "scissors"),
    ("scissors", "paper"),
    ("paper", "rock"),
}


def get_db_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_db_connection()
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS stats (
            player_name TEXT PRIMARY KEY,
            total_wins INTEGER DEFAULT 0,
            total_losses INTEGER DEFAULT 0,
            total_draws INTEGER DEFAULT 0,
            today_wins INTEGER DEFAULT 0,
            today_losses INTEGER DEFAULT 0,
            today_draws INTEGER DEFAULT 0,
            today_date TEXT
        )
        """
    )
    conn.commit()
    conn.close()


def get_player_row(player_name):
    conn = get_db_connection()
    row = conn.execute(
        "SELECT * FROM stats WHERE player_name = ?", (player_name,) 
    ).fetchone()
    conn.close()
    return row


def create_player(player_name):
    today = date.today().isoformat()
    conn = get_db_connection()
    conn.execute(
        "INSERT OR IGNORE INTO stats (player_name, today_date) VALUES (?, ?)" ,
        (player_name, today),
    )
    conn.commit()
    conn.close()


def normalize_player(player_name):
    return player_name.strip()


def refresh_daily_stats(row):
    today = date.today().isoformat()
    if row["today_date"] != today:
        conn = get_db_connection()
        conn.execute(
            "UPDATE stats SET today_wins = 0, today_losses = 0, today_draws = 0, today_date = ? WHERE player_name = ?",
            (today, row["player_name"]),
        )
        conn.commit()
        conn.close()
        row = get_player_row(row["player_name"])
    return row


def row_to_stats(row):
    return {
        "player_name": row["player_name"],
        "total_wins": row["total_wins"],
        "total_losses": row["total_losses"],
        "total_draws": row["total_draws"],
        "today_wins": row["today_wins"],
        "today_losses": row["today_losses"],
        "today_draws": row["today_draws"],
        "today_date": row["today_date"],
    }


@app.route("/")
def index():
    return send_from_directory(app.static_folder, "index.html")


@app.route("/api/player", methods=["POST"])
def player():
    data = request.get_json() or {}
    player_name = normalize_player(data.get("name", ""))
    if not player_name:
        return jsonify({"error": "Player name is required."}), 400

    create_player(player_name)
    row = get_player_row(player_name)
    row = refresh_daily_stats(row)
    return jsonify(row_to_stats(row))


@app.route("/api/play", methods=["POST"])
def play():
    data = request.get_json() or {}
    player_name = normalize_player(data.get("name", ""))
    player_choice = data.get("choice")

    if not player_name:
        return jsonify({"error": "Player name is required."}), 400
    if player_choice not in CHOICES:
        return jsonify({"error": "Invalid choice."}), 400

    create_player(player_name)
    row = get_player_row(player_name)
    row = refresh_daily_stats(row)

    computer_choice = random.choice(CHOICES)
    if player_choice == computer_choice:
        result = "draw"
    elif (player_choice, computer_choice) in WINNING_PAIRS:
        result = "win"
    else:
        result = "lose"

    totals = {
        "total_wins": row["total_wins"],
        "total_losses": row["total_losses"],
        "total_draws": row["total_draws"],
        "today_wins": row["today_wins"],
        "today_losses": row["today_losses"],
        "today_draws": row["today_draws"],
    }

    if result == "win":
        totals["total_wins"] += 1
        totals["today_wins"] += 1
    elif result == "lose":
        totals["total_losses"] += 1
        totals["today_losses"] += 1
    else:
        totals["total_draws"] += 1
        totals["today_draws"] += 1

    conn = get_db_connection()
    conn.execute(
        "UPDATE stats SET total_wins = ?, total_losses = ?, total_draws = ?, today_wins = ?, today_losses = ?, today_draws = ? WHERE player_name = ?",
        (
            totals["total_wins"],
            totals["total_losses"],
            totals["total_draws"],
            totals["today_wins"],
            totals["today_losses"],
            totals["today_draws"],
            player_name,
        ),
    )
    conn.commit()
    conn.close()

    return jsonify({
        "player": player_choice,
        "computer": computer_choice,
        "result": result,
        "stats": {
            "player_name": player_name,
            "total_wins": totals["total_wins"],
            "total_losses": totals["total_losses"],
            "total_draws": totals["total_draws"],
            "today_wins": totals["today_wins"],
            "today_losses": totals["today_losses"],
            "today_draws": totals["today_draws"],
            "today_date": row["today_date"],
        },
    })


@app.route('/favicon.ico')
def favicon():
    favicon_bytes = base64.b64decode(
        'AAABAAEAEBAAAAEAIABoBAAAFgAAACgAAAAQAAAAIAAAAAEAGAAAAAAAQAAAAAAAAAAAAAAA' \
        'AAAAAAD///8A////AP///wD///8A////AP///wD///8A////AP///wD///8A////AP///wD/' \
        '//8A////AP///wD///8A////AP///wD///8A////AP///wD///8A////AP///wD///8A////' \
        'AP///wD///8A////AP///wD///8A////AP///wD///8A////AP///wD///8A////AP///wD/' \
        '//8A////AP///wD///8A////AP///wD///8A////AP///wAAAP///wAA')
    return Response(favicon_bytes, mimetype='image/x-icon')


if __name__ == "__main__":
    init_db()
    app.run(host="0.0.0.0", port=5000, debug=True)
