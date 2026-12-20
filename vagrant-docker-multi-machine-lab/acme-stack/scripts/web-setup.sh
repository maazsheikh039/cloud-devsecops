#!/usr/bin/env bash
set -euo pipefail
export DEBIAN_FRONTEND=noninteractive
command -v nginx >/dev/null || apt-get install -y -qq nginx >/dev/null
cat > /etc/nginx/sites-available/acme-proxy <<'NGINX'
upstream acme_api {
    server api:5000;
}
server {
    listen 80 default_server;
    server_name _;
    root /vagrant/web;
    index index.html;
    location = /health {
        default_type text/plain;
        return 200 "web ok\n";
    }
    location /api/ {
        proxy_pass http://acme_api/;
        proxy_set_header Host $host;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_connect_timeout 2s;
    }
}
NGINX
ln -sf /etc/nginx/sites-available/acme-proxy /etc/nginx/sites-enabled/acme-proxy
rm -f /etc/nginx/sites-enabled/default
nginx -t 2>&1 | sed 's/^/web-setup: /'
