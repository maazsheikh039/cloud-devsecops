#!/usr/bin/env python3
"""Bookstore API lab."""
import json
import os
import signal
import socket
import sys
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

VERSION = os.environ.get("APP_VERSION", "dev")
PORT = int(os.environ.get("APP_PORT", "8000"))
GREETING = os.environ.get("GREETING", "Hello")
LOG_LEVEL = os.environ.get("LOG_LEVEL", "info")
STARTUP_DELAY = int(os.environ.get("STARTUP_DELAY", "0"))
SECRET_FILE = os.environ.get("API_KEY_FILE", "/etc/bookstore/secret/api-key")
BOOKS_FILE = os.environ.get("BOOKS_FILE", "/etc/bookstore/config/books.json")
LOG_FILE = os.environ.get("LOG_FILE", "")
NOT_READY_FLAG = "/tmp/not-ready"
START = time.time()

DEFAULT_BOOKS = [
    {"id": 1, "title": "The Phoenix Project"},
    {"id": 2, "title": "Site Reliability Engineering"},
]

def log(msg):
    line = f"{time.strftime('%Y-%m-%dT%H:%M:%S')} level={LOG_LEVEL} version={VERSION} {msg}"
    print(line, flush=True)
    if LOG_FILE:
        try:
            with open(LOG_FILE, "a") as fh:
                fh.write(line + "\n")
        except OSError as exc:
            print(f"cannot write log file: {exc}", file=sys.stderr, flush=True)

def load_books():
    try:
        with open(BOOKS_FILE) as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return DEFAULT_BOOKS

def api_key_length():
    try:
        with open(SECRET_FILE) as fh:
            return len(fh.read().strip())
    except OSError:
        return 0

class Handler(BaseHTTPRequestHandler):
    def _send(self, code, payload):
        body = json.dumps(payload).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, fmt, *args):
        log(f'client={self.client_address[0]} request="{fmt % args}"')

    def do_GET(self):
        if self.path == "/healthz":
            self._send(200, {"status": "ok"})
        elif self.path == "/ready":
            warming = (time.time() - START) < STARTUP_DELAY
            if warming or os.path.exists(NOT_READY_FLAG):
                self._send(503, {"ready": False})
            else:
                self._send(200, {"ready": True})
        elif self.path in ("/", "/api/info"):
            self._send(200, {
                "app": "bookstore-api",
                "version": VERSION,
                "hostname": socket.gethostname(),
                "greeting": GREETING,
                "log_level": LOG_LEVEL,
                "api_key_length": api_key_length(),
            })
        elif self.path == "/api/books":
            self._send(200, load_books())
        else:
            self._send(404, {"error": "not found"})

def shutdown(signum, frame):
    log("received SIGTERM, shutting down")
    sys.exit(0)

if __name__ == "__main__":
    signal.signal(signal.SIGTERM, shutdown)
    log(f"starting on port {PORT}")
    ThreadingHTTPServer(("0.0.0.0", PORT), Handler).serve_forever()
