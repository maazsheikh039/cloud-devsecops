import os
from flask import Flask, jsonify

app = Flask(__name__)

def secret_loaded() -> bool:
    path = os.environ.get("DB_PASSWORD_FILE", "/run/secrets/db/password")
    try:
        with open(path, encoding="utf-8") as fh:
            return len(fh.read().strip()) > 0
    except OSError:
        return False

@app.get("/health")
def health():
    return jsonify(status="ok")

@app.get("/")
def index():
    return jsonify(service="shop-api", version="1.0", db_secret_loaded=secret_loaded(), uid=os.getuid())
