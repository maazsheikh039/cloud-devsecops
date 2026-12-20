#!/usr/bin/env bash
# Unattended opstool health run: HTML report, container self-heal, API check.
set -euo pipefail

PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$PROJECT_DIR"

OPSTOOL="$PROJECT_DIR/.venv/bin/opstool"
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"

echo "[$STAMP] run started (user=$(id -un))"
"$OPSTOOL" logs report --output "reports/report-$STAMP.html"
"$OPSTOOL" docker restart-unhealthy
"$OPSTOOL" api check --path /get || echo "[$STAMP] api check failed (non-fatal)"
echo "[$STAMP] run finished"
