#!/usr/bin/env bash
set -uo pipefail

PORT="${ACME_WEB_PORT:-8090}"
LOG_DIR="$(cd "$(dirname "$0")/.." && pwd)/logs"
mkdir -p "$LOG_DIR"

for attempt in $(seq 1 30); do
  if body=$(curl -fsS --max-time 3 "http://127.0.0.1:${PORT}/api/hits"); then
    echo "$(date -Is) SMOKE TEST PASSED (attempt ${attempt}) ${body}" | tee -a "$LOG_DIR/smoke.log"
    exit 0
  fi
  sleep 2
done

echo "$(date -Is) SMOKE TEST FAILED after 30 attempts" | tee -a "$LOG_DIR/smoke.log"
exit 1
