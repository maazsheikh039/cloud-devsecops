#!/usr/bin/env bash
set -euo pipefail
nginx -t >/dev/null 2>&1
if pgrep -x nginx >/dev/null; then
  nginx -s reload && echo "web-start: nginx reloaded"
else
  nginx && echo "web-start: nginx started"
fi
