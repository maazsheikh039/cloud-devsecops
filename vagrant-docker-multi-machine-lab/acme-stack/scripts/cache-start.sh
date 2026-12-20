#!/usr/bin/env bash
set -euo pipefail
IP="${1:?own ip required}"
if redis-cli -h "$IP" ping 2>/dev/null | grep -q PONG; then
  echo "cache-start: redis already answering on ${IP}:6379"; exit 0
fi
redis-cli shutdown nosave >/dev/null 2>&1 || true
redis-server /etc/redis/redis.conf --daemonize yes
for _ in $(seq 1 15); do
  if redis-cli -h "$IP" ping 2>/dev/null | grep -q PONG; then
    echo "cache-start: redis started on ${IP}:6379"; exit 0
  fi
  sleep 1
done
echo "cache-start: redis failed to start" >&2; exit 1
