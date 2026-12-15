# Zero Trust Microservice Environment & Assurance Evidence on Kubernetes

Implements a NIST SP 800-207 aligned Zero Trust microservice architecture on a local `kind` + Calico Kubernetes cluster with Kyverno admission guardrails, default-deny NetworkPolicies, Linkerd mTLS and SPIFFE-style workload identity authorisation, Vault Kubernetes auth with short-lived least-privilege tokens, Keycloak + `oauth2-proxy` OIDC group-scoped access, and automated assurance reporting.

## Objectives

- Build a multi-node `kind` cluster (`zt`) with Calico `v3.27.3` enforcing default-deny `NetworkPolicy` micro-segmentation and explicit DNS, Linkerd control-plane, and Vault egress rules.
- Enforce admission-time security guardrails in `zt-shop` with Kyverno (blocking privileged pods, privilege escalation, unpinned/`:latest` images, `default` ServiceAccounts, and missing `app` labels).
- Provide cryptographic workload identities and automatic mTLS via Linkerd, replacing label-only trust with `Server`, `MeshTLSAuthentication`, and `AuthorizationPolicy` rules.
- Issue short-lived, least-privilege Vault tokens via Kubernetes ServiceAccount authentication and enforce OIDC bearer/group (`shop-admins`) authorization via Keycloak and `oauth2-proxy`.
- Produce reproducible security evidence from `kube-bench`, `kubescape`, Trivy, Lynis, and 12 live control probes, compiled into `evidence/zt-assurance-report.md` by `zt_report.py`.

## Tools Used

- **Cluster & Networking:** `kind` (`v0.23.0`), `kubectl` (`v1.29.4`), Helm (`v3.14.4`), Calico (`v3.27.3`), Linkerd (`stable-2.14.10`)
- **Policy, Secrets & Identity:** Kyverno (`3.1.4`), HashiCorp Vault (`0.28.0`), Keycloak (`24.0.4`), `oauth2-proxy` (`v7.6.0`), Docker
- **Assurance & Automation:** `kube-bench` (`v0.7.3`), `kubescape`, Trivy (`v0.69.3`), Lynis, Bash, `jq`, Python 3

## Key Skills Demonstrated

- **Defense in Depth Across Layers:** Combining admission policies (Kyverno), L3/L4 network segmentation (Calico `NetworkPolicy`), and L7 identity-based authorization (Linkerd) so no single control or spoofed label bypasses security.
- **Identity-Bound Secrets & OIDC Access:** Exchanging workload ServiceAccount tokens for scoped, expiring Vault tokens and enforcing audience + group claims on an administrative API.
- **Verifiable Assurance Reporting:** Pairing static posture/CVE scans with live behavioral probes and automated verdict generation (`ASSURED` vs. `NOT ASSURED`).

## Troubleshooting Log

- **Default-deny egress side effects:** Opening a `zt-shop` default-deny egress policy initially blocked CoreDNS (`UDP/TCP 53`), Linkerd identity/control-plane traffic, and Vault access; resolved with targeted `NetworkPolicy` manifests (`10-allow-dns.yaml`, `15-allow-linkerd-control-plane.yaml`, `40-worker-to-vault.yaml`).
- **Label spoofing vs. workload identity:** A `rogue` pod carrying `app: frontend` bypassed label-based network policies until Linkerd `Server` and `MeshTLSAuthentication` policies restricted access by ServiceAccount identity (`403`).
- **OIDC token claims & lab command cleanup:** Ensured Keycloak emitted `aud` (`shop-admin-api`) and `groups` (`shop-admins`) claims over `http://keycloak:8080`, and corrected extracted lab YAML/command typos (YAML document separators `---`, missing `--` flags, `$` formatting artifacts, and `jq` filters).
