#!/usr/bin/env bash
pass=0; fail=0
check() {
  local desc="$1"; shift
  if bash -c "$*" >/dev/null 2>&1; then
    printf 'PASS  %s\n' "$desc"; pass=$((pass+1))
  else
    printf 'FAIL  %s\n' "$desc"; fail=$((fail+1))
  fi
}
echo "== Task 1: engine =="
check "Docker server is 27.5.1"       '[ "$(docker version --format "{{.Server.Version}}")" = "27.5.1" ]'
check "User is in docker group"       'id -nG | grep -qw docker'
check "Live restore enabled"          '[ "$(docker info --format "{{.LiveRestoreEnabled}}")" = "true" ]'
check "Default log max-size is 10m"   '[ "$(jq -r ".\"log-opts\".\"max-size\"" /etc/docker/daemon.json)" = "10m" ]'
echo "== Task 2: images =="
check "layer-demo shares alpine base layer" '[ "$(docker image inspect layer-demo:1 -f "{{index .RootFS.Layers 0}}")" = "$(docker image inspect alpine:3.20 -f "{{index .RootFS.Layers 0}}")" ]'
check "Saved image archive exists"    'test -s ~/docker-lab/layers/layer-demo.tar'
echo "== Task 3: isolation and limits =="
check "limited has 256m memory limit" '[ "$(docker inspect -f "{{.HostConfig.Memory}}" limited)" = "268435456" ]'
check "limited has pids limit 50"     '[ "$(docker inspect -f "{{.HostConfig.PidsLimit}}" limited)" = "50" ]'
check "oom-test was OOM killed"       '[ "$(docker inspect -f "{{.State.OOMKilled}}" oom-test)" = "true" ]'
echo "== Task 4: image build =="
check "Image runs as non-root user"   'u=$(docker image inspect -f "{{.Config.User}}" northwind/api:1.0.0); [ "$u" = "app" ] || [ "$u" = "10001" ]'
check "Image has a healthcheck"       'docker image inspect -f "{{.Config.Healthcheck.Test}}" northwind/api:1.0.0 | grep -q CMD'
check "Image smaller than 250 MB"     '[ "$(docker image inspect -f "{{.Size}}" northwind/api:1.0.0)" -lt 250000000 ]'
check "No .env baked into image"      '! docker run --rm northwind/api:1.0.0 test -e /app/.env'
check ".dockerignore excludes .env"   'grep -qx ".env" ~/docker-lab/app/.dockerignore'
echo "== Task 5: registry =="
check "Registry catalog has northwind/api" 'curl -s http://localhost:5000/v2/_catalog | jq -e ".repositories | index(\"northwind/api\")"'
check "Registry has tags 1.0.0 and 1.1.0" '[ "$(curl -s http://localhost:5000/v2/northwind/api/tags/list | jq -r ".tags | sort | join(\",\")")" = "1.0.0,1.1.0" ]'
echo "== Task 6: networking =="
check "northwind-net subnet 172.30.0.0/24" '[ "$(docker network inspect northwind-net -f "{{(index .IPAM.Config 0).Subnet}}")" = "172.30.0.0/24" ]'
check "Alias api resolves to 2 replicas" '[ "$(docker run --rm --network northwind-net alpine:3.20 nslookup api | grep -c "^Address: 172.30")" -ge 2 ]'
check "toolbox attached to two networks" '[ "$(docker inspect -f "{{len .NetworkSettings.Networks}}" toolbox)" = "2" ]'
echo "== Task 7: storage and hardening =="
for c in registry redis api1 api2 proxy; do
  check "Container $c is running" "[ \"\$(docker inspect -f '{{.State.Running}}' $c)\" = true ]"
done
check "redis uses named volume redis-data" 'docker inspect -f "{{range .Mounts}}{{.Name}} {{end}}" redis | grep -qw redis-data'
check "api1 read-only root fs"        '[ "$(docker inspect -f "{{.HostConfig.ReadonlyRootfs}}" api1)" = "true" ]'
check "api1 drops ALL capabilities"   '[ "$(docker inspect -f "{{.HostConfig.CapDrop}}" api1)" = "[ALL]" ]'
check "api1 is healthy"               '[ "$(docker inspect -f "{{.State.Health.Status}}" api1)" = "healthy" ]'
check "Proxy serves counter via Redis" 'curl -s http://127.0.0.1:8080/ | jq -e ".hits >= 1"'
check "Proxy adds X-Served-By header" 'curl -sI http://127.0.0.1:8080/ | grep -qi "x-served-by: northwind-proxy"'
check "Proxy config is mounted read-only" 'docker inspect -f "{{range .Mounts}}{{.Destination}}:{{.RW}} {{end}}" proxy | grep -q "/etc/nginx/conf.d:false"'
check "Redis backup archive exists"   'test -s ~/docker-lab/backup/redis-data.tgz'
echo "== Task 8: operations =="
check "crashy restarted exactly 3 times" '[ "$(docker inspect -f "{{.RestartCount}}" crashy)" = "3" ]'
check "nw-batch fixed (exit 0, no OOM)" '[ "$(docker inspect -f "{{.State.ExitCode}}{{.State.OOMKilled}}" nw-batch)" = "0false" ]'
check "nw-report reaches Redis"       '~/docker-lab/bin/nw-hit nw-report | jq -e ".hits >= 1"'
check "nw-admin published on 8082"    'curl -sf http://127.0.0.1:8082/health'
check "nw-worker healthy"             '[ "$(docker inspect -f "{{.State.Health.Status}}" nw-worker)" = "healthy" ]'
echo "----------------------------------------"
echo "Result: $pass passed, $fail failed"
[ "$fail" -eq 0 ]
