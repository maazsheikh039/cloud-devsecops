#!/usr/bin/env python3
"""Acme hit-counter API. Talks RESP to Redis directly (stdlib only)."""
import json
import os
import socket
from http.server import BaseHTTPRequestHandler, HTTPServer

REDIS_HOST = os.environ.get("REDIS_HOST", "cache")
REDIS_PORT = int(os.environ.get("REDIS_PORT", "6379"))
HOSTNAME = socket.gethostname()

def redis_incr(key):
    with socket.create_connection((REDIS_HOST, REDIS_PORT), timeout=2) as s:
        cmd = f"*2\r\n$4\r\nINCR\r\n${len(key)}\r\n{key}\r\n".encode()
        s.sendall(cmd)
        reply = s.recv(64).decode().strip()
        if not reply.startswith(":"):
            raise RuntimeError(f"unexpected redis reply {reply!r}")
        return int(reply[1:])

class Handler(BaseHTTPRequestHandler):
    def _send(self, code, payload):
        body = (json.dumps(payload) + "\n").encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path == "/health":
            self._send(200, {"status": "ok", "version": "1.1", "host": HOSTNAME})
        elif self.path == "/hits":
            try:
                self._send(200, {"hits": redis_incr("acme:hits"), "served_by": HOSTNAME})
            except Exception as exc:  # noqa: BLE001
                self.log_error("redis error: %s", exc)
                self._send(503, {"error": f"cache unavailable: {exc}"})
        else:
            self._send(404, {"error": "not found"})

if __name__ == "__main__":
    print(f"acme-api listening on 0.0.0.0:5000, redis={REDIS_HOST}:{REDIS_PORT}", flush=True)
    HTTPServer(("0.0.0.0", 5000), Handler).serve_forever()
