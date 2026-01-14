import os
import uuid
import requests
from datetime import datetime, timezone
from flask import Flask, request, jsonify

app = Flask(__name__)
VECTOR_URL = os.getenv("VECTOR_URL", "http://localhost:8081")


def emit(event: dict) -> None:
    try:
        requests.post(VECTOR_URL, json=event, timeout=1.5)
    except Exception:
        pass


def base_event(level: str, event_type: str, message: str) -> dict:
    return {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "service": "demo-app",
        "level": level,
        "event_type": event_type,
        "event_message": message,
        "request_id": str(uuid.uuid4()),
        "client_ip": request.headers.get("X-Forwarded-For", request.remote_addr),
        "path": request.path,
        "method": request.method,
        "user_agent": request.headers.get("User-Agent"),
    }


@app.get("/ok")
def ok():
    ev = base_event("INFO", "healthcheck", "OK endpoint hit")
    emit(ev)
    return jsonify({"status": "ok", "request_id": ev["request_id"]})


@app.get("/error")
def error():
    ev = base_event("ERROR", "demo_error", "Synthetic error for testing")
    ev["error_code"] = "DEMO_500"
    emit(ev)
    return jsonify({"status": "error", "request_id": ev["request_id"]}), 500


@app.post("/login")
def login():
    data = request.get_json(silent=True) or {}
    username = data.get("username", "unknown")

    if data.get("password") == "password":
        ev = base_event("WARN", "login_failed", f"Login failed for user={username}")
        ev["username"] = username
        emit(ev)
        return jsonify({"status": "denied"}), 401

    ev = base_event("INFO", "login_success", f"Login success for user={username}")
    ev["username"] = username
    emit(ev)
    return jsonify({"status": "ok"})


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8080)
