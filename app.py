"""
app.py
------
Flask application for the IoT Edge Pipeline.

Endpoints:
  GET  /             → Serve the live dashboard (templates/index.html)
  POST /ingest       → Receive sensor readings from the ESP32 simulator
  GET  /api/data     → Return the latest N sensor readings as JSON
"""

import os
from flask import Flask, request, jsonify, render_template, abort
from init_db import init_db, get_db_connection

# ── App setup ──────────────────────────────────────────────────────────────────
app = Flask(__name__)

# Number of records returned by /api/data (configurable via env)
MAX_RECORDS = int(os.environ.get("MAX_RECORDS", 50))


# ── Bootstrap DB on first import ───────────────────────────────────────────────
with app.app_context():
    init_db()


# ── Routes ─────────────────────────────────────────────────────────────────────

@app.route("/")
def dashboard():
    """Serve the main HTML dashboard."""
    return render_template("index.html")


@app.route("/ingest", methods=["POST"])
def ingest():
    """
    Accept a JSON payload from the simulator / real ESP32 device.

    Expected body:
        {
            "temperature":    float,
            "humidity":       float,
            "soil_moisture":  float
        }
    """
    payload = request.get_json(silent=True)
    if not payload:
        abort(400, description="Request body must be valid JSON.")

    required_fields = ("temperature", "humidity", "soil_moisture")
    missing = [f for f in required_fields if f not in payload]
    if missing:
        abort(400, description=f"Missing fields: {missing}")

    try:
        temperature = float(payload["temperature"])
        humidity = float(payload["humidity"])
        soil_moisture = float(payload["soil_moisture"])
    except (TypeError, ValueError) as exc:
        abort(400, description=f"Invalid numeric value: {exc}")

    conn = get_db_connection()
    conn.execute(
        """
        INSERT INTO sensor_readings (temperature, humidity, soil_moisture)
        VALUES (?, ?, ?)
        """,
        (temperature, humidity, soil_moisture),
    )
    conn.commit()
    conn.close()

    return jsonify({"status": "ok", "message": "Reading stored."}), 201


@app.route("/api/data", methods=["GET"])
def api_data():
    """
    Return the latest MAX_RECORDS sensor readings ordered ascending by time
    so that charts render left-to-right chronologically.
    """
    conn = get_db_connection()
    rows = conn.execute(
        """
        SELECT id, temperature, humidity, soil_moisture, timestamp
        FROM sensor_readings
        ORDER BY id DESC
        LIMIT ?
        """,
        (MAX_RECORDS,),
    ).fetchall()
    conn.close()

    # Reverse so data flows oldest → newest for the chart
    records = [dict(row) for row in reversed(rows)]
    return jsonify(records)


# ── Health-check (useful for Docker / k8s probes) ──────────────────────────────

@app.route("/health", methods=["GET"])
def health():
    return jsonify({"status": "healthy"}), 200


# ── Entry-point ────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=False)
