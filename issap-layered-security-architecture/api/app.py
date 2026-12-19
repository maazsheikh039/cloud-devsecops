import json, os, socket
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import jwt

JWKS_URL = os.environ["JWKS_URL"]
ISS_SUFFIX = "/realms/northwind"
ROUTES = {"/records": "clinician", "/audit": "auditor"}
jwks = jwt.PyJWKClient(JWKS_URL, cache_keys=True)

def db_reachable():
    try:
        socket.create_connection(("db", 5432), timeout=2).close()
        return True
    except OSError:
        return False

class Handler(BaseHTTPRequestHandler):
    def _send(self, code, body):
        data = json.dumps(body).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        path = self.path.split("?")[0]
        if path == "/health":
            return self._send(200, {"status": "ok", "db_reachable": db_reachable()})
        if path not in ROUTES:
            return self._send(404, {"error": "not_found"})
        auth = self.headers.get("Authorization", "")
        if not auth.startswith("Bearer "):
            return self._send(401, {"error": "missing_token"})
        token = auth[7:]
        try:
            key = jwks.get_signing_key_from_jwt(token).key
            claims = jwt.decode(token, key, algorithms=["RS256"], options={"verify_aud": False})
        except jwt.PyJWTError as e:
            return self._send(401, {"error": "invalid_token", "detail": type(e).__name__})
        if not claims.get("iss", "").endswith(ISS_SUFFIX):
            return self._send(401, {"error": "wrong_issuer"})
        roles = claims.get("realm_access", {}).get("roles", [])
        if ROUTES[path] not in roles:
            return self._send(403, {"error": "forbidden", "required_role": ROUTES[path]})
        return self._send(200, {"resource": path, "user": claims.get("preferred_username"), "granted_by_role": ROUTES[path]})

    def log_message(self, fmt, *args):
        print("api: " + fmt % args, flush=True)

if __name__ == "__main__":
    ThreadingHTTPServer(("0.0.0.0", 8000), Handler).serve_forever()
