#!/usr/bin/env bash
# Final validation for the Vagrant I lab
set -u

LAB="$HOME/vagrant-lab"
PASS=0
FAIL=0

check() {
  local desc="$1"
  shift
  if "$@" >/dev/null 2>&1; then
    echo "[PASS] $desc"
    PASS=$((PASS + 1))
  else
    echo "[FAIL] $desc"
    FAIL=$((FAIL + 1))
  fi
}

state_of() {
  local dir="$1" machine="$2"
  [ -d "$dir" ] || { echo "missing"; return 0; }
  (cd "$dir" && vagrant status --machine-readable 2>/dev/null | awk -F, -v m="$machine" '$2==m && $3=="state" {print $4; exit}')
}

# Task 1
check "docker usable without sudo" docker info
check "vagrant 2.4.x installed and held" bash -c 'vagrant --version | grep -q "Vagrant 2.4" && apt-mark showhold | grep -qx vagrant'

# Task 2
check "base image acme/ubuntu-ssh:1.0.0" docker image inspect acme/ubuntu-ssh:1.0.0
check "hello environment destroyed" bash -c 'test "$(state_of "'"$LAB/hello"'" default)" = "not_created"'

# Task 3
check "box acme/ubuntu-ssh v1.0.0 installed" bash -c 'vagrant box list | grep -q "^acme/ubuntu-ssh (docker, 1\.0\.0"'
check "catalog checksum matches box" bash -c '
  expected=$(jq -r '\''.versions[] | select(.version=="1.0.0") | .providers[0].checksum'\'' "'"$LAB/boxes/catalog.json"'")
  test -n "$expected" && echo "$expected  '"$LAB/boxes/acme-ubuntu-ssh-1.0.0.box"'" | sha256sum -c -
'

# Tasks 4-5
check "web-single running" bash -c 'test "$(state_of "'"$LAB/web-single"'" default)" = "running"'
check "web-single serves on 8081 (staging)" bash -c 'curl -sI http://127.0.0.1:8081/ | grep -qi "X-Acme-Env: staging"'
check "web-single synced content live" bash -c 'curl -s http://127.0.0.1:8081/ | grep -q "Release 2025.1"'
check "settings validation rejects bad file" bash -c 'cd "'"$LAB/web-single"'" && ! ACME_SETTINGS=bad-settings.yaml vagrant validate'

# Task 6
for m in cache api web; do
  check "acme-stack $m running" bash -c 'test "$(state_of "'"$LAB/acme-stack"'" "'"$m"'")" = "running"'
done
check "api resolves cache by name" bash -c 'cd "'"$LAB/acme-stack"'" && vagrant ssh api -c "getent hosts cache" | grep -q 172.28.10.12'
check "hit counter increments via web" bash -c '
  a=$(curl -sf http://127.0.0.1:8090/api/hits | jq -r .hits)
  b=$(curl -sf http://127.0.0.1:8090/api/hits | jq -r .hits)
  test "$b" -gt "$a"
'

# Task 7
check "smoke-test trigger has logged a pass" grep -q 'SMOKE TEST PASSED' "$LAB/acme-stack/logs/smoke.log"
check "redis snapshot exists" bash -c 'cd "'"$LAB/acme-stack"'" && vagrant ssh cache -c "test -s /var/lib/redis/dump.rdb"'
check "api v1.1 deployed" bash -c 'curl -sf http://127.0.0.1:8090/api/health | jq -e ".version==\"1.1\""'

# Task 8
check "acme-stack Vagrantfile validates" bash -c 'cd "'"$LAB/acme-stack"'" && vagrant validate'
check "port 8090 not bound by python" bash -c '! ss -ltn "sport = :8090" | grep -q python3'

echo "----------------------------------------"
echo "PASSED: $PASS FAILED: $FAIL"
[ "$FAIL" -eq 0 ]
