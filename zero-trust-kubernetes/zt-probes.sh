#!/usr/bin/env bash
# Live Zero Trust control probes -> evidence/probes.json
set -u

EV="$HOME/zt-lab/evidence"
TMP="$(mktemp)"

http() {
  local ns="$1" target="$2" c="$3" url="$4"
  kubectl -n "$ns" exec "$target" -c "$c" -- curl -s -o /dev/null -w '%{http_code}' --max-time 4 "$url" 2>/dev/null || true
}

probe() {
  local id="$1" control="$2" expected="$3" actual="$4" pass=false
  [[ "$actual" == "$expected" ]] && pass=true
  jq -nc --arg id "$id" --arg t "$control" --argjson p "$pass" --arg e "$expected" --arg a "$actual" \
    '{id:$id,control:$t,expected:$e,actual:$a,pass:$p}' >> "$TMP"
  printf '%-4s %-52s exp=%-8s got=%-8s %s\n' \
    "$id" "$control" "$expected" "$actual" "$([[ "$pass" == "true" ]] && echo PASS || echo FAIL)"
}

token() {
  curl -s \
    -d grant_type=password \
    -d client_id=shop-admin-api \
    -d client_secret=shop-admin-secret \
    -d username="$1" \
    -d password="$2" \
    -d scope=openid \
    http://keycloak:8080/realms/zt/protocol/openid-connect/token | jq -r '.access_token'
}

o2p() {
  curl -s -o /dev/null -w '%{http_code}' -H 'Accept: application/json' "$@" http://localhost:4180/
}

probe P01 "Allowed flow frontend->orders" "200" \
  "$(http zt-shop deploy/frontend frontend http://orders.zt-shop.svc)"

probe P02 "Segmentation frontend->payments blocked" "000" \
  "$(http zt-shop deploy/frontend frontend http://payments.zt-shop.svc)"

probe P03 "Segmentation untrusted ns blocked" "000" \
  "$(http untrusted attacker attacker http://orders.zt-shop.svc)"

probe P04 "Allowed flow orders-worker->payments" "200" \
  "$(http zt-shop deploy/orders-worker worker http://payments.zt-shop.svc)"

probe P05 "Identity authz rejects spoofed label" "403" \
  "$(http zt-shop rogue rogue http://orders.zt-shop.svc)"

M="$(linkerd diagnostics proxy-metrics -n zt-shop deploy/orders 2>/dev/null \
  | grep '^request_total' | grep 'tls="true"' \
  | grep -c 'client_id="frontend.zt-shop.serviceaccount.identity.linkerd.cluster.local"' || true)"
probe P06 "mTLS with workload identity observed" "yes" \
  "$([[ "${M:-0}" -gt 0 ]] && echo yes || echo no)"

K="$(kubectl -n zt-shop run kv-probe --image=nginx:latest --dry-run=server 2>&1 \
  | grep -q 'blocked' && echo blocked || echo admitted)"
probe P07 "Admission blocks non-compliant pod" "blocked" "$K"

V="$(kubectl -n zt-shop exec deploy/orders-worker -c worker -- sh -c \
  'JWT=$(cat /var/run/secrets/kubernetes.io/serviceaccount/token);
   curl -s -X POST -d "{\"role\":\"orders\",\"jwt\":\"$JWT\"}" http://vault.vault.svc:8200/v1/auth/kubernetes/login' 2>/dev/null \
  | jq -r 'if .auth.client_token then "token" else "denied" end' 2>/dev/null || true)"
probe P08 "Vault login with orders identity" "token" "${V:-error}"

FJWT="$(kubectl -n zt-shop create token frontend --duration=10m)"
V2="$(kubectl -n zt-shop exec deploy/orders-worker -c worker -- \
  curl -s -X POST -d "{\"role\":\"orders\",\"jwt\":\"$FJWT\"}" http://vault.vault.svc:8200/v1/auth/kubernetes/login 2>/dev/null \
  | grep -q 'not authorized' && echo denied || echo token)"
probe P09 "Vault rejects foreign identity" "denied" "$V2"

probe P10 "OIDC: no token rejected" "401" "$(o2p)"
probe P11 "OIDC: admin group member allowed" "200" \
  "$(o2p -H "Authorization: Bearer $(token alice 'Alice#2024')")"
probe P12 "OIDC: non-member denied" "403" \
  "$(o2p -H "Authorization: Bearer $(token bob 'Bob#2024')")"

jq -s '.' "$TMP" > "$EV/probes.json"
rm -f "$TMP"
echo "Probes passed: $(jq '[.[]|select(.pass)]|length' "$EV/probes.json")/$(jq length "$EV/probes.json")"
