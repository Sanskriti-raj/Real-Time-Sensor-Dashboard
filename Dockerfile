# ─────────────────────────────────────────────────────────────────────────────
# Stage 1 – base image
# Use a slim Python 3.12 image to keep the final layer size small.
# ─────────────────────────────────────────────────────────────────────────────
FROM python:3.12-slim AS base

# Prevent Python from writing .pyc files and enable unbuffered stdout/stderr
# so container logs appear immediately in `docker-compose logs`.
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

# ─────────────────────────────────────────────────────────────────────────────
# Stage 2 – install dependencies
# ─────────────────────────────────────────────────────────────────────────────
WORKDIR /app

# Copy only the requirements file first so Docker can cache the pip layer;
# the layer is only invalidated when requirements.txt changes.
COPY requirements.txt .

RUN pip install --no-cache-dir --upgrade pip \
 && pip install --no-cache-dir -r requirements.txt

# ─────────────────────────────────────────────────────────────────────────────
# Stage 3 – copy application code
# ─────────────────────────────────────────────────────────────────────────────
COPY . .

# Create the data directory that SQLite will use for its database file.
RUN mkdir -p /app/data

# ─────────────────────────────────────────────────────────────────────────────
# Runtime configuration
# ─────────────────────────────────────────────────────────────────────────────

# Expose the port Flask / Gunicorn will listen on inside the container.
EXPOSE 5000

# Use an environment variable so the DB path is configurable at runtime.
ENV DB_PATH=/app/data/sensor_data.db

# Healthcheck: hit /health every 30 s; fail after 3 consecutive misses.
HEALTHCHECK --interval=30s --timeout=5s --retries=3 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:5000/health')"

# Start the Flask app using Gunicorn (production-grade WSGI server).
# 2 worker processes, bind to all interfaces on port 5000.
CMD ["gunicorn", "--workers", "2", "--bind", "0.0.0.0:5000", "app:app"]
