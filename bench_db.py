import argparse
import os
import random
import sqlite3
from datetime import date, timedelta

# test etc


def get_db_connection(path):
    conn = sqlite3.connect(path)
    conn.execute("PRAGMA journal_mode = OFF;")
    conn.execute("PRAGMA synchronous = OFF;")
    conn.execute("PRAGMA temp_store = MEMORY;")
    conn.execute("PRAGMA cache_size = 100000;")
    return conn


def create_bench_table(conn):
    conn.execute("DROP TABLE IF EXISTS stats_bench;")
    conn.execute(
        """
        CREATE TABLE stats_bench (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            player_name TEXT NOT NULL,
            day_date TEXT NOT NULL,
            wins INTEGER DEFAULT 0,
            losses INTEGER DEFAULT 0,
            draws INTEGER DEFAULT 0
        )
        """
    )
    conn.commit()


def random_name(index):
    return f"user_{index:06d}_{random.randint(1000,9999)}"


def random_daily_stats():
    return (
        random.randint(0, 10),
        random.randint(0, 10),
        random.randint(0, 10),
    )


def build_user_names(num_users):
    return [random_name(i) for i in range(num_users)]


def insert_rows(conn, names, days_per_user, batch_size):
    cursor = conn.cursor()
    base_date = date.today() - timedelta(days=730)
    rows_inserted = 0
    next_report = batch_size

    for name in names:
        start_offset = random.randint(0, 365)
        batch = []
        for day_index in range(days_per_user):
            day_date = (base_date + timedelta(days=start_offset + day_index)).isoformat()
            wins, losses, draws = random_daily_stats()
            batch.append((name, day_date, wins, losses, draws))

            if len(batch) >= batch_size:
                cursor.executemany(
                    "INSERT INTO stats_bench (player_name, day_date, wins, losses, draws) VALUES (?, ?, ?, ?, ?)",
                    batch,
                )
                conn.commit()
                rows_inserted += len(batch)
                batch.clear()

                if rows_inserted >= next_report:
                    print(f"Inserted {rows_inserted:,} rows...")
                    next_report += batch_size * 10

        if batch:
            cursor.executemany(
                "INSERT INTO stats_bench (player_name, day_date, wins, losses, draws) VALUES (?, ?, ?, ?, ?)",
                batch,
            )
            conn.commit()
            rows_inserted += len(batch)
            batch.clear()

            if rows_inserted >= next_report:
                print(f"Inserted {rows_inserted:,} rows...")
                next_report += batch_size * 10

    print(f"Insertion complete: {rows_inserted:,} rows inserted.")


def main():
    parser = argparse.ArgumentParser(description="Populate a benchmark table in SQLite with daily user stats.")
    parser.add_argument("--db", default="player_stats.db", help="SQLite database file")
    parser.add_argument("--users", type=int, default=100000, help="Number of distinct random users")
    parser.add_argument("--days", type=int, default=365, help="Number of days of history per user")
    parser.add_argument("--batch", type=int, default=10000, help="Insert batch size")
    args = parser.parse_args()

    random.seed(42)
    db_path = os.path.join(os.path.dirname(__file__), args.db)
    conn = get_db_connection(db_path)
    create_bench_table(conn)
    names = build_user_names(args.users)
    total_rows = args.users * args.days
    print(f"Created stats_bench table in {db_path}.")
    print(f"Generating {total_rows:,} rows for {args.users:,} users and {args.days:,} days each...")

    insert_rows(conn, names, args.days, args.batch)
    conn.close()

    print("Sample player names:")
    for sample_name in names[:10]:
        print(sample_name)


if __name__ == "__main__":
    main()
