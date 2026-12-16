"""
Simple Flask app for practicing Docker concepts.

Covers:
  - Port mapping        -> PORT env var, host 0.0.0.0
  - Environment vars    -> APP_ENV, APP_MESSAGE
  - Volumes             -> /visits persists a counter in DATA_DIR
  - Health checks       -> /health
  - Container identity  -> /info (hostname changes per container)
  - Logs                -> every request is logged to stdout (docker logs)
"""

import logging
import os
import socket
import sys
from datetime import datetime, timezone

from flask import Flask, jsonify, request

app = Flask(__name__)

# ---- Configuration from environment variables ----
PORT = int(os.getenv("PORT", "5000"))
APP_ENV = os.getenv("APP_ENV", "development")
APP_MESSAGE = os.getenv("APP_MESSAGE", "Hello from Docker!")
DATA_DIR = os.getenv("DATA_DIR", "./data")
VISITS_FILE = os.path.join(DATA_DIR, "visits.txt")

# ---- Logging to stdout so `docker logs` shows it ----
logging.basicConfig(
    stream=sys.stdout,
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)

# In-memory store (lost when the container stops: good for showing why volumes matter)
items = []


@app.before_request
def log_request():
    app.logger.info("%s %s from %s", request.method, request.path, request.remote_addr)


@app.route("/")
def home():
    return jsonify(
        message=APP_MESSAGE,
        environment=APP_ENV,
        endpoints=["/", "/health", "/info", "/visits", "/items"],
    )


@app.route("/health")
def health():
    """Use this for Docker HEALTHCHECK or Kubernetes liveness/readiness probes."""
    return jsonify(status="healthy"), 200


@app.route("/info")
def info():
    """Shows which container is answering (hostname = container ID by default)."""
    return jsonify(
        hostname=socket.gethostname(),
        environment=APP_ENV,
        python_version=sys.version.split()[0],
        time_utc=datetime.now(timezone.utc).isoformat(),
        port=PORT,
    )


@app.route("/visits")
def visits():
    """Counter stored on disk. Mount a volume at DATA_DIR to keep it after the container is removed."""
    os.makedirs(DATA_DIR, exist_ok=True)
    count = 0
    if os.path.exists(VISITS_FILE):
        with open(VISITS_FILE) as f:
            count = int(f.read().strip() or 0)
    count += 1
    with open(VISITS_FILE, "w") as f:
        f.write(str(count))
    return jsonify(visits=count, stored_in=VISITS_FILE)


@app.route("/items", methods=["GET", "POST"])
def manage_items():
    """In-memory list. Data disappears when the container restarts."""
    if request.method == "POST":
        data = request.get_json(silent=True) or {}
        name = data.get("name")
        if not name:
            return jsonify(error="JSON body with 'name' is required"), 400
        item = {"id": len(items) + 1, "name": name}
        items.append(item)
        return jsonify(item), 201
    return jsonify(items)


if __name__ == "__main__":
    # host="0.0.0.0" is required, otherwise the app is unreachable from outside the container
    app.run(host="0.0.0.0", port=PORT)
