"""LAN entry point for the MoonDark family command center."""

import http.client
import json
import os
import time
from threading import Lock, Thread
from urllib.parse import urlsplit

import psycopg
from flask import Flask, jsonify, render_template
from waitress import serve

app = Flask(__name__)


def postgres_status():
    dsn = os.getenv("DATABASE_URL")
    if not dsn:
        return "Set DATABASE_URL to the existing MoonDark database."
    try:
        with psycopg.connect(dsn, connect_timeout=3, autocommit=True,
                             options="-c statement_timeout=3000") as conn:
            conn.execute("SELECT 1").fetchone()
    except (psycopg.Error, ValueError):
        return "Check the database address, credentials, and server availability."
    return "Ready"


def hermes_status():
    base = os.getenv("HERMES_BASE_URL")
    if not base:
        return "Set HERMES_BASE_URL to the moondark profile API."
    try:
        url = urlsplit(base)
        if (url.scheme not in ("http", "https") or not url.hostname
                or url.username is not None or url.query or url.fragment):
            return "Check HERMES_BASE_URL. Use an HTTP(S) API base ending in /v1."
        client = (http.client.HTTPSConnection if url.scheme == "https"
                  else http.client.HTTPConnection)
        conn = client(url.hostname, url.port, timeout=3)
        headers = {}
        if key := os.getenv("HERMES_API_KEY"):
            headers["Authorization"] = f"Bearer {key}"
        try:
            conn.request("GET", url.path.rstrip("/") + "/models", headers=headers)
            response = conn.getresponse()
            if response.status in (401, 403):
                return "Access denied. Check HERMES_API_KEY."
            if response.status != 200:
                return "Check the Hermes profile API address and server status."
            data = json.loads(response.read(65537))
            if not isinstance(data, dict) or not isinstance(data.get("data"), list):
                return "Hermes returned an unexpected model list."
        finally:
            conn.close()
    except (http.client.HTTPException, OSError, ValueError, RecursionError):
        return "Check the Hermes API address, TLS settings, and server availability."
    return "Ready"


checks = {"PostgreSQL": postgres_status, "Hermes": hermes_status}
results = dict.fromkeys(checks, "Checking…")
lock = Lock()


def monitor(name, check):
    while True:
        try:
            message = check()
        except Exception:
            # Keep the monitor alive and keep credentials out of the status page.
            message = "Check the service configuration."
        with lock:
            results[name] = message
        time.sleep(10)


def snapshot():
    with lock:
        services = results.copy()
    ready = all(value == "Ready" for value in services.values())
    return {"status": "ready" if ready else "degraded", "services": services}


@app.get("/")
def index():
    return render_template("index.html", **snapshot())


@app.get("/health/live")
def live():
    return jsonify(status="alive")


@app.get("/health/ready")
def ready():
    report = snapshot()
    return jsonify(report), 200 if report["status"] == "ready" else 503


if __name__ == "__main__":
    host = os.environ.get("MOONDARK_HOST", "0.0.0.0")
    try:
        port = int(os.environ.get("MOONDARK_PORT", "8787"))
        if not 1 <= port <= 65535:
            raise ValueError
    except ValueError:
        raise SystemExit("MOONDARK_PORT must be between 1 and 65535.")
    for name, check in checks.items():
        Thread(target=monitor, args=(name, check), daemon=True).start()
    try:
        serve(app, host=host, port=port)
    except OSError:
        raise SystemExit("Could not listen. Check MOONDARK_HOST and MOONDARK_PORT.")
