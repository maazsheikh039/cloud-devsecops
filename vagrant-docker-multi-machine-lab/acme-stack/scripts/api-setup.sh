#!/usr/bin/env bash
set -euo pipefail
export DEBIAN_FRONTEND=noninteractive
command -v python3 >/dev/null || apt-get install -y -qq python3 >/dev/null
install -D -m 0755 /vagrant/app/api.py /opt/acme/api.py
echo "api-setup: deployed $(sha256sum /opt/acme/api.py | cut -c1-12) to /opt/acme/api.py"
