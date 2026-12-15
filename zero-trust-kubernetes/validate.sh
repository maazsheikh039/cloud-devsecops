#!/usr/bin/env bash
set -u
pass=0
fail=0

chk() {
  if eval "$2" >/dev/null 2>&1; then
    echo "[PASS] $1"
    pass=$((pass + 1))
  else
    echo "[FAIL] $1"
    fail=$((fail + 1))
  fi
}

chk "T1 nodes Ready" "! kubectl get nodes --no-headers | grep -v ' Ready '"
chk "T1 Calico running" "kubectl -n kube-system rollout status ds/calico-node --timeout=10s"
chk "T2 four Kyverno policies Ready" "[ \$(kubectl get clusterpolicy --no-headers | awk '\$5==\"True\"' | wc -l) -ge 4 ]"
chk "T2 custom SA policy present" "kubectl get clusterpolicy zt-dedicated-serviceaccount"
chk "T3 default-deny present" "kubectl -n zt-shop get netpol default-deny-all"
chk "T3 worker->payments policies present" "kubectl -n zt-shop get netpol payments-ingress-from-orders-worker orders-worker-egress-to-payments"
chk "T4 Linkerd healthy" "linkerd check --wait=10s"
chk "T4 all zt-shop pods meshed (2/2)" "! kubectl -n zt-shop get pods --no-headers | awk '{print \$2}' | grep -v '^2/2$'"
chk "T5 two Linkerd Servers" "[ \$(kubectl -n zt-shop get server --no-headers | wc -l) -eq 2 ]"
chk "T6 Vault role orders exists" "kubectl -n vault exec vault-0 -- env VAULT_TOKEN=root vault read auth/kubernetes/role/orders"
chk "T7 Keycloak realm zt reachable" "curl -sf http://keycloak:8080/realms/zt/.well-known/openid-configuration"
chk "T7 oauth2-proxy running" "docker ps --format '{{.Names}}' | grep -qx oauth2-proxy"
~/zt-lab/zt-probes.sh >/tmp/probes.out 2>&1
chk "T3-T7 all live probes pass" "[ \$(jq '[.[]|select(.pass|not)]|length' ~/zt-lab/evidence/probes.json) -eq 0 ]"
chk "T8 evidence files present" "ls ~/zt-lab/evidence/{kube-bench.txt,kubescape-nsa.json,lynis-index.txt,probes.json}"
chk "T8 report generated with verdict" "python3 ~/zt-lab/zt_report.py >/dev/null && grep -q '^## Verdict: ' ~/zt-lab/evidence/zt-assurance-report.md"

echo "PASSED: $pass FAILED: $fail"
[ "$fail" -eq 0 ]
