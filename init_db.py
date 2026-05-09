"""
init_db.py
----------
Initializes the SQLite database schema for the IoT edge pipeline.
Run once on startup (also called from app.py at boot time).
"""

import sqlite3
import os

DB_PATH = os.environ.get("DB_PATH", "data/sensor_data.db")


def get_db_connection():
    """Return a connection to the SQLite database."""
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    """Create the sensor_readings table if it does not exist."""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS sensor_readings (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            temperature REAL    NOT NULL,
            humidity    REAL    NOT NULL,
            soil_moisture REAL  NOT NULL,
            timestamp   TEXT    NOT NULL DEFAULT (datetime('now'))
        )
    """)
    conn.commit()
    conn.close()
    print(f"[init_db] Database ready at {DB_PATH}")


if __name__ == "__main__":
    init_db()
