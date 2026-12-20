#!/usr/bin/env python3
"""Generate a deterministic combined-format access log with 3 corrupted lines."""
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

IPS = ["10.0.0.5"] * 4 + ["10.0.0.7"] * 3 + ["192.168.1.20"] * 2 + ["203.0.113.9"]
STATUSES = [200] * 6 + [301, 404, 500, 503]
PATHS = ["/", "/login", "/api/orders", "/api/users", "/static/app.js", "/health", "/admin"]
METHODS = ["GET", "GET", "POST"]

def main(out: str) -> None:
    base = datetime(2024, 5, 1, 8, 0, 0, tzinfo=timezone.utc)
    lines = []
    for i in range(1000):
        if i in (100, 500, 900):
            lines.append("### corrupted line written during log rotation ###")
        ts = (base + timedelta(seconds=i)).strftime("%d/%b/%Y:%H:%M:%S %z")
        lines.append(
            f'{IPS[i % 10]} - - [{ts}] "{METHODS[i % 3]} {PATHS[i % 7]} HTTP/1.1" '
            f'{STATUSES[i % 10]} {100 + i % 900} "-" "opstool-sim/1.0"'
        )
    path = Path(out)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"wrote {len(lines)} lines to {path}")

if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "data/access.log")
