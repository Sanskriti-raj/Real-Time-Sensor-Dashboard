"""
simulator.py
------------
Mimics an ESP32 IoT sensor board.

Generates realistic randomised readings for:
  • Temperature    (°C)  – range 18 – 38, slow drift
  • Humidity       (%)   – range 30 – 90, moderate variance
  • Soil Moisture  (%)   – range 10 – 80, slow drift

POSTs each reading to the Flask /ingest endpoint every INTERVAL seconds.

Environment variables:
  API_URL   – full URL of the ingest endpoint (default: http://localhost:5000/ingest)
  INTERVAL  – seconds between readings          (default: 3)
"""

import os
import time
import random
import requests

API_URL = os.environ.get("API_URL", "http://localhost:5000/ingest")
INTERVAL = float(os.environ.get("INTERVAL", 3))

# ── Seed starting values ───────────────────────────────────────────────────────
_temp = random.uniform(22.0, 28.0)
_humidity = random.uniform(45.0, 65.0)
_soil = random.uniform(30.0, 60.0)


def _clamp(value, lo, hi):
    """Keep a value within [lo, hi]."""
    return max(lo, min(hi, value))


def next_reading():
    """
    Produce the next sensor reading by applying a small random walk to the
    previous values.  This makes the time-series chart look natural rather
    than entirely random.
    """
    global _temp, _humidity, _soil

    _temp += random.uniform(-0.5, 0.5)
    _temp = _clamp(_temp, 18.0, 38.0)

    _humidity += random.uniform(-1.5, 1.5)
    _humidity = _clamp(_humidity, 30.0, 90.0)

    _soil += random.uniform(-1.0, 1.0)
    _soil = _clamp(_soil, 10.0, 80.0)

    return {
        "temperature": round(_temp, 2),
        "humidity": round(_humidity, 2),
        "soil_moisture": round(_soil, 2),
    }


def main():
    print(f"[simulator] Starting — posting to {API_URL} every {INTERVAL}s")
    consecutive_errors = 0

    while True:
        reading = next_reading()
        try:
            response = requests.post(API_URL, json=reading, timeout=5)
            response.raise_for_status()
            print(
                f"[simulator] ✓ sent → "
                f"temp={reading['temperature']}°C  "
                f"humidity={reading['humidity']}%  "
                f"soil={reading['soil_moisture']}%"
            )
            consecutive_errors = 0
        except requests.exceptions.ConnectionError:
            consecutive_errors += 1
            print(
                f"[simulator] ✗ connection refused "
                f"(attempt {consecutive_errors}) — retrying in {INTERVAL}s …"
            )
        except requests.exceptions.RequestException as exc:
            consecutive_errors += 1
            print(f"[simulator] ✗ request error: {exc}")

        time.sleep(INTERVAL)


if __name__ == "__main__":
    main()
