#!/bin/sh
set -e
# Create tables if needed (idempotent), then hand PID 1 to the main process
flask --app wsgi init-db
exec "$@"
