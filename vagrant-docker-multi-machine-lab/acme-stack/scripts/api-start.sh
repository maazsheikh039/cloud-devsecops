#!/usr/bin/env bash
set -euo pipefail
if curl -fsS --max-time 2 http://127.0.0.1:5000/health >/dev/null 2>&1; then
  echo "api-start: already running"; exit 0
fi
REDIS_HOST=cache setsid nohup python3 -u /opt/acme/api.py \
  >>/var/log/acme-api.log 2>&1 </dev/null &
for _ in $(seq 1 15); do
  if curl -fsS --max-time 2 http://127.0.0.1:5000/health >/dev/null 2>&1; then
    echo "api-start: started on ${1:-?}:5000"; exit 0
  fi
  sleep 1
done
echo "api-start: failed, last log lines:" >&2; tail -5 /var/log/acme-api.log >&2; exit 1
