#!/usr/bin/env bash
set -u
cd "$HOME/cssr" || exit 1
# shellcheck disable=SC1091
source .venv/bin/activate

PASS=0
FAIL=0

check() {
  local desc="$1"
  shift
  if "$@" > /dev/null 2>&1; then
    echo "[PASS] $desc"
    PASS=$((PASS + 1))
  else
    echo "[FAIL] $desc"
    FAIL=$((FAIL + 1))
  fi
}

tools_ok() {
  for t in docker trivy kind kubectl lynis jq checkov; do
    command -v "$t" || return 1
  done
}

t1_register() {
  python3 tools/validate_register.py register/controls.csv --check-evidence
}

t2_sshd() {
  local c
  c="$(sudo sshd -T)"
  grep -qx 'x11forwarding no' <<< "$c" && grep -qx 'maxauthtries 3' <<< "$c" && grep -qx 'permitrootlogin no' <<< "$c"
}

t2_sysctl() {
  [ "$(sysctl -n kernel.kptr_restrict)" = 2 ] && [ "$(sysctl -n net.ipv4.conf.all.send_redirects)" = 0 ]
}

t2_lynis() {
  local b a
  b="$(grep -oP '^hardening_index=\K\d+' evidence/lynis-before.dat)"
  a="$(grep -oP '^hardening_index=\K\d+' evidence/lynis-after.dat)"
  [ "$a" -gt "$b" ]
}

t3_daemon() {
  [ "$(docker info --format '{{.LiveRestoreEnabled}}')" = true ] && \
    [ "$(docker network inspect bridge --format '{{index .Options "com.docker.network.bridge.enable_icc"}}')" = false ]
}

t3_containers() {
  ! docker inspect legacy-app > /dev/null 2>&1 && \
    [ "$(docker inspect payments-api --format '{{.HostConfig.Privileged}} {{.HostConfig.ReadonlyRootfs}}')" = "false true" ]
}

t3_score() {
  jq -s -e '.[1].score > .[0].score' evidence/docker-bench-before.log.json evidence/docker-bench-after.log.json
}

t4_dockerfile() {
  trivy config --quiet --exit-code 1 app/hardened
}

t4_image() {
  [ "$(docker inspect nimbus/payments-web:1.0 --format '{{.Config.User}}')" = 10001 ]
}

t4_sbom() {
  [ "$(jq '.components | length' evidence/sbom-payments-web.cdx.json)" -gt 0 ]
}

t4_secrets() {
  [ "$(jq '[.Results[]?.Secrets[]?] | length' evidence/trivy-secrets.json)" = 0 ]
}

t5_checkov() {
  jq -e '.summary.failed > 0' evidence/checkov-before.json && jq -e '.summary.failed == 0' evidence/checkov-after.json
}

t5_live() {
  checkov -d iac/remediated --framework terraform --check "$(cat iac/cis-aws-checks.txt)" --quiet --compact
}

t6_kubebench() {
  jq -e '[.Controls[].tests[].results[] | select(.test_desc|test("profiling")) | .status] | length > 0 and all(. == "PASS")' evidence/kube-bench-after.json
}

t6_psa() {
  [ "$(kubectl get ns payments -o jsonpath='{.metadata.labels.pod-security\.kubernetes\.io/enforce}')" = restricted ] && \
    grep -q 'violates PodSecurity' evidence/psa-rejection.txt
}

t6_pod() {
  [ "$(kubectl -n payments get pod payments-api -o jsonpath='{.status.phase}')" = Running ]
}

t7_report() {
  python3 tools/build_report.py && [ -s evidence/review-report.md ]
}

check "Setup: all tools installed" tools_ok
check "Task 1: register valid and all evidence present" t1_register
check "Task 2: sshd hardening effective" t2_sshd
check "Task 2: kernel sysctl hardening applied" t2_sysctl
check "Task 2: Lynis hardening index improved" t2_lynis
check "Task 3: Docker daemon live-restore and icc=false" t3_daemon
check "Task 3: legacy removed, payments-api hardened" t3_containers
check "Task 3: docker-bench score improved" t3_score
check "Task 4: hardened Dockerfile has no misconfig" t4_dockerfile
check "Task 4: image runs as uid 10001" t4_image
check "Task 4: SBOM generated" t4_sbom
check "Task 4: no secrets in hardened context" t4_secrets
check "Task 5: Checkov before > 0 and after = 0 failures" t5_checkov
check "Task 5: remediated IaC passes live re-scan" t5_live
check "Task 6: kube-bench profiling checks PASS" t6_kubebench
check "Task 6: namespace enforces restricted PSS" t6_psa
check "Task 6: compliant payments-api pod Running" t6_pod
check "Task 7: report builds with no gaps" t7_report

echo "----------------------------------------"
echo "PASSED: $PASS FAILED: $FAIL"
[ "$FAIL" -eq 0 ]
