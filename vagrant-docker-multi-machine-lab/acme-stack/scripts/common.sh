#!/usr/bin/env bash
set -euo pipefail
export DEBIAN_FRONTEND=noninteractive
if [ ! -f /var/lib/acme/common.done ]; then
  apt-get update -qq
  apt-get install -y -qq netcat-openbsd >/dev/null
  mkdir -p /var/lib/acme && touch /var/lib/acme/common.done
fi
echo "common: $(hostname) ready"
