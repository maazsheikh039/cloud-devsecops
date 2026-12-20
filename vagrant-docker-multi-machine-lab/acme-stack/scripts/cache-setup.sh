#!/usr/bin/env bash
set -euo pipefail
export DEBIAN_FRONTEND=noninteractive
command -v redis-server >/dev/null || apt-get install -y -qq redis-server >/dev/null
sed -i -e 's/^bind .*/bind 0.0.0.0/' \
       -e 's/^protected-mode .*/protected-mode no/' /etc/redis/redis.conf
grep -E '^(bind|protected-mode)' /etc/redis/redis.conf | sed 's/^/cache-setup: /'
