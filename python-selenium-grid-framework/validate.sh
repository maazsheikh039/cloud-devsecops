#!/usr/bin/env bash
set -uo pipefail

cd ~/selenium-lab || exit 1
VENV_PY="$PWD/.venv/bin/python"
VENV_PYTEST="$PWD/.venv/bin/pytest"

PASS=0
FAIL=0

check() {
  local desc="$1"
  shift
  if bash -c "$*" >/dev/null 2>&1; then
    echo "[PASS] $desc"
    PASS=$((PASS + 1))
  else
    echo "[FAIL] $desc"
    FAIL=$((FAIL + 1))
  fi
}

check "selenium 4.21.0 in venv" "$VENV_PY -c 'import selenium, sys; sys.exit(selenium.__version__ != \"4.21.0\")'"
check "grid reports ready" "curl -sf http://localhost:4444/status | jq -e '.value.ready'"
check "browser can reach app:5000" "docker exec selenium-chrome curl -sf http://app:5000/health"
check "first_session.py" "cd ~/selenium-lab/scripts && $VENV_PY first_session.py | grep -q 'Sign in - OpsInventory'"
check "inventory_report.py" "cd ~/selenium-lab/scripts && $VENV_PY inventory_report.py | grep -q 'Critical items: 3'"
check "add_item.py" "cd ~/selenium-lab/scripts && $VENV_PY add_item.py | grep -q 'added as HW-101'"
check "reports_wait.py" "cd ~/selenium-lab/scripts && $VENV_PY reports_wait.py | grep -q 'Export queued: 38 units'"
check "advanced.py" "cd ~/selenium-lab/scripts && $VENV_PY advanced.py | grep -q 'Windows open: 1'"
check "pytest: 11 passed" "cd ~/selenium-lab/framework && $VENV_PYTEST -q -p no:cacheprovider --junitxml=artifacts/junit.xml | grep -qE '11 passed'"
check "no leaked grid sessions" "test \$(curl -sf http://localhost:4444/status | jq '[.value.nodes[].slots[] | select(.session != null)] | length') -eq 0"

echo "Result: $PASS passed, $FAIL failed"
[ "$FAIL" -eq 0 ]
