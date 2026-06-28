from flask import Flask, jsonify, request, send_from_directory, Response
import base64
import logging
import os
import random
import sqlite3
import time
from datetime import date

app = Flask(__name__, static_folder="static", static_url_path="")
DB_PATH = os.path.join(os.path.dirname(__file__), "player_stats.db")
TABLE_NAME = os.environ.get("STATS_TABLE", "stats")
ADD_INDEX_IF_MISSING = os.environ.get("STATS_ADD_INDEX_IF_MISSING", "false").lower() in ("1", "true", "yes", "on")
LOG_PATH = os.path.join(os.path.dirname(__file__), "app.log")

logger = logging.getLogger("rock_paper_scissors")
logger.setLevel(logging.INFO)
if not logger.handlers:
    handler = logging.FileHandler(LOG_PATH)
    handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
    logger.addHandler(handler)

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
        f"""
        CREATE TABLE IF NOT EXISTS {TABLE_NAME} (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            player_name TEXT NOT NULL,
            day_date TEXT NOT NULL,
            wins INTEGER DEFAULT 0,
            losses INTEGER DEFAULT 0,
            draws INTEGER DEFAULT 0
        )
        """
    )
    if ADD_INDEX_IF_MISSING:
        conn.execute(
            f"CREATE INDEX IF NOT EXISTS idx_{TABLE_NAME}_player_name ON {TABLE_NAME}(player_name)"
        )
    conn.commit()
    conn.close()


def get_player_day_row(player_name, day_date):
    conn = get_db_connection()
    row = conn.execute(
        f"SELECT * FROM {TABLE_NAME} WHERE player_name = ? AND day_date = ?",
        (player_name, day_date),
    ).fetchone()
    conn.close()
    return row


def ensure_player_day_row(player_name, day_date):
    conn = get_db_connection()
    conn.execute(
        f"INSERT OR IGNORE INTO {TABLE_NAME} (player_name, day_date) VALUES (?, ?)",
        (player_name, day_date),
    )
    conn.commit()
    conn.close()


def update_player_day_stats(player_name, day_date, wins=0, losses=0, draws=0):
    conn = get_db_connection()
    conn.execute(
        f"UPDATE {TABLE_NAME} SET wins = wins + ?, losses = losses + ?, draws = draws + ? WHERE player_name = ? AND day_date = ?",
        (wins, losses, draws, player_name, day_date),
    )
    conn.commit()
    conn.close()


def get_or_create_player_day_row(player_name, day_date):
    ensure_player_day_row(player_name, day_date)
    return get_player_day_row(player_name, day_date)


def get_all_time_totals(player_name):
    conn = get_db_connection()
    totals = conn.execute(
        f"SELECT SUM(wins) AS total_wins, SUM(losses) AS total_losses, SUM(draws) AS total_draws FROM {TABLE_NAME} WHERE player_name = ?",
        (player_name,),
    ).fetchone()
    conn.close()

    return {
        "total_wins": totals["total_wins"] or 0,
        "total_losses": totals["total_losses"] or 0,
        "total_draws": totals["total_draws"] or 0,
    }


def log_db_load(player_name, elapsed_ms):
    logger.info(f"player={player_name} table={TABLE_NAME} db_load_ms={elapsed_ms:.2f}")


def normalize_player(player_name):
    return player_name.strip()


def row_to_stats(day_row, totals):
    return {
        "player_name": day_row["player_name"],
        "total_wins": totals["total_wins"],
        "total_losses": totals["total_losses"],
        "total_draws": totals["total_draws"],
        "today_wins": day_row["wins"],
        "today_losses": day_row["losses"],
        "today_draws": day_row["draws"],
        "today_date": day_row["day_date"],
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

    today = date.today().isoformat()
    ensure_player_day_row(player_name, today)

    start = time.perf_counter()
    day_row = get_player_day_row(player_name, today)
    totals = get_all_time_totals(player_name)
    elapsed_ms = (time.perf_counter() - start) * 1000
    log_db_load(player_name, elapsed_ms)
    return jsonify(row_to_stats(day_row, totals))


@app.route("/api/play", methods=["POST"])
def play():
    data = request.get_json() or {}
    player_name = normalize_player(data.get("name", ""))
    player_choice = data.get("choice")

    if not player_name:
        return jsonify({"error": "Player name is required."}), 400
    if player_choice not in CHOICES:
        return jsonify({"error": "Invalid choice."}), 400

    today = date.today().isoformat()
    ensure_player_day_row(player_name, today)

    if player_choice == "rock":
        pass

    computer_choice = random.choice(CHOICES)
    if player_choice == computer_choice:
        result = "draw"
        update_player_day_stats(player_name, today, draws=1)
    elif (player_choice, computer_choice) in WINNING_PAIRS:
        result = "win"
        update_player_day_stats(player_name, today, wins=1)
    else:
        result = "lose"
        update_player_day_stats(player_name, today, losses=1)

    start = time.perf_counter()
    day_row = get_player_day_row(player_name, today)
    totals = get_all_time_totals(player_name)
    elapsed_ms = (time.perf_counter() - start) * 1000
    log_db_load(player_name, elapsed_ms)

    return jsonify({
        "player": player_choice,
        "computer": computer_choice,
        "result": result,
        "stats": row_to_stats(day_row, totals),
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
