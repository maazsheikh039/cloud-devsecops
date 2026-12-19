import os
import socket
import redis
from flask import Flask, jsonify

app = Flask(__name__)
REDIS_HOST = os.environ.get("REDIS_HOST", "redis")
REDIS_PORT = int(os.environ.get("REDIS_PORT", "6379"))
APP_VERSION = os.environ.get("APP_VERSION", "dev")

cache = redis.Redis(
    host=REDIS_HOST,
    port=REDIS_PORT,
    socket_connect_timeout=2,
    socket_timeout=2,
)

@app.get("/health")
def health():
    """Liveness probe: only proves the web process answers."""
    return jsonify(status="ok")

@app.get("/")
def index():
    try:
        hits = cache.incr("hits")
    except redis.exceptions.RedisError as exc:
        return jsonify(
            error="redis unavailable",
            detail=type(exc).__name__,
            host=socket.gethostname(),
        ), 503
    return jsonify(
        message="Hello from Northwind",
        hits=hits,
        host=socket.gethostname(),
        uid=os.getuid(),
        version=APP_VERSION,
    )
