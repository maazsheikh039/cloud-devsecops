#!/usr/bin/env bash
set -euo pipefail
source ~/seclab/helpers.sh

sg docker -c 'k3d cluster create seclab --image rancher/k3s:v1.35.8-k3s1 --servers 1 --agents 0 --k3s-arg "--disable=traefik@server:0" --k3s-arg "--secrets-encryption@server:0" --wait'

cat <<'YAML' > ~/seclab/k8s/rbac/deployer.yaml
apiVersion: v1
kind: ServiceAccount
metadata:
  name: shop-deployer
  namespace: shop
---
apiVersion: rbac.authorization.k8s.io/v1
kind: Role
metadata:
  name: shop-deployer
  namespace: shop
rules:
  - apiGroups: ["apps"]
    resources: ["deployments"]
    verbs: ["get", "list", "watch", "patch", "update"]
  - apiGroups: [""]
    resources: ["pods", "pods/log"]
    verbs: ["get", "list", "watch"]
---
apiVersion: rbac.authorization.k8s.io/v1
kind: RoleBinding
metadata:
  name: shop-deployer
  namespace: shop
subjects:
  - kind: ServiceAccount
    name: shop-deployer
    namespace: shop
roleRef:
  apiGroup: rbac.authorization.k8s.io
  kind: Role
  name: shop-deployer
YAML

cat <<'YAML' > ~/seclab/k8s/app/networkpolicy.yaml
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: default-deny-ingress
  namespace: shop
spec:
  podSelector: {}
  policyTypes:
    - Ingress
---
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: allow-frontend-to-api
  namespace: shop
spec:
  podSelector:
    matchLabels:
      app: shop-api
  policyTypes:
    - Ingress
  ingress:
    - from:
        - podSelector:
            matchLabels:
              role: frontend
      ports:
        - protocol: TCP
          port: 8080
YAML

sg docker -c 'k3d image import shop-api:1.0 -c seclab'
DBPASS=$(bao kv get -field=password secret/shop/db)
kubectl apply -f ~/seclab/k8s/app/namespace.yaml
kubectl -n shop create secret generic shop-db --from-literal=password="$DBPASS" --dry-run=client -o yaml | kubectl apply -f -
kubectl apply -f ~/seclab/k8s/app/ -f ~/seclab/k8s/rbac/deployer.yaml
kubectl -n shop rollout status deploy/shop-api --timeout=90s

cat <<'GATE' > ~/seclab/security-gate.sh
#!/usr/bin/env bash
set -uo pipefail
LAB="${LAB:-$HOME/seclab}"
IAC_DIR="${IAC_DIR:-$LAB/iac/fixed}"
K8S_DIR="${K8S_DIR:-$LAB/k8s/app}"
APP_DIR="${APP_DIR:-$LAB/app}"
IMAGE="${IMAGE:-shop-api:1.0}"
S3_URL="${S3_URL:-http://127.0.0.1:9000}"
FAILS=0

pass() { printf 'PASS %s\n' "$1"; }
fail() { printf 'FAIL %s\n' "$1"; FAILS=$((FAILS + 1)); }
check() { local name="$1"; shift; if "$@" >/dev/null 2>&1; then pass "$name"; else fail "$name"; fi; }

anon_blocked() {
  [ "$(curl -s -o /dev/null -w '%{http_code}' "$S3_URL/finance-reports/q1-report.csv")" = "403" ]
}
psa_restricted() {
  [ "$(kubectl get ns shop -o jsonpath='{.metadata.labels.pod-security\.kubernetes\.io/enforce}')" = "restricted" ]
}
no_secret_env() {
  ! docker inspect "$IMAGE" --format '{{json .Config.Env}}' | grep -Eiq 'password|secret|token'
}

check "IaC has no HIGH/CRITICAL misconfigurations" trivy config -q --severity HIGH,CRITICAL --exit-code 1 "$IAC_DIR"
check "Kubernetes manifests have no HIGH/CRITICAL misconfigurations" trivy config -q --severity HIGH,CRITICAL --exit-code 1 "$K8S_DIR"
check "Dockerfile has no HIGH/CRITICAL misconfigurations" trivy config -q --severity HIGH,CRITICAL --exit-code 1 "$APP_DIR"
check "Image has no fixable HIGH/CRITICAL vulnerabilities" trivy image -q --severity HIGH,CRITICAL --ignore-unfixed --exit-code 1 "$IMAGE"
check "Object storage blocks anonymous reads" anon_blocked
check "Namespace enforces restricted PSS" psa_restricted
check "NetworkPolicy default-deny-ingress present" kubectl -n shop get networkpolicy default-deny-ingress
check "Image has no secrets in ENV" no_secret_env

[ "$FAILS" -eq 0 ] && { echo "GATE RESULT: PASSED"; exit 0; }
echo "GATE RESULT: FAILED ($FAILS check(s))"; exit 1
GATE
chmod +x ~/seclab/security-gate.sh
~/seclab/security-gate.sh
